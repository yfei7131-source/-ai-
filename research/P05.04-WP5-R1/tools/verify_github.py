"""Verify GitHub commit trees and both ZIP byte streams against the local checkout."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from fpc_material import write_json
from package_wp5 import GEMINI_SHA, verify


def run(*args, cwd=None):
    return subprocess.run(args,cwd=cwd,check=True,capture_output=True).stdout


def api(repo, suffix):
    return json.loads(run("gh","api","--method","GET",f"repos/{repo}/{suffix}"))


def commit_tree(repo, sha):
    commit = api(repo,"git/commits/"+sha)
    if commit["sha"] != sha:
        raise ValueError("Unexpected GitHub commit")
    tree = api(repo,f"git/trees/{commit['tree']['sha']}?recursive=1")
    if tree["truncated"]:
        raise ValueError("GitHub truncated the recursive tree")
    return commit, {row["path"]:row["sha"] for row in tree["tree"] if row["type"] == "blob"}


def local_blobs(checkout, sha, prefix):
    result = {}
    for line in run("git","ls-tree","-rz",sha,"--",prefix,cwd=checkout).split(b"\0"):
        if not line:
            continue
        fields,path = line.split(b"\t")
        _, kind, blob = fields.decode("ascii").split()
        if kind == "blob":
            result[path.decode("utf-8")] = blob
    return result


def resolve_zip(args,sha,path):
    commit, remote = commit_tree(args.repo,sha)
    prefix = path.rsplit("/",1)[0]+"/"
    local = local_blobs(args.checkout,sha,prefix)
    if not local or {name:blob for name,blob in remote.items() if name.startswith(prefix)} != local:
        raise ValueError("Git blob inventory mismatch at "+prefix)
    blob = api(args.repo,"git/blobs/"+remote[path])
    data = base64.b64decode(blob["content"])
    local_data = run("git","show",sha+":"+path,cwd=args.checkout)
    computed_blob = hashlib.sha1(f"blob {len(data)}\0".encode("ascii")+data).hexdigest()
    if data != local_data or computed_blob != remote[path] or blob["size"] != len(data):
        raise ValueError("GitHub ZIP binary readback mismatch")
    with TemporaryDirectory(prefix="zyd-remote-") as folder:
        archive = Path(folder)/Path(path).name
        archive.write_bytes(data)
        detail = verify(archive)
    detail.update({"commit":commit["sha"],"git_tree":commit["tree"]["sha"],
                   "blob_git_sha1":computed_blob,"same_scope_blobs":len(local),"path":path})
    return detail


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="yfei7131-source/-ai-")
    parser.add_argument("--checkout",required=True,type=Path)
    parser.add_argument("--original-commit",required=True)
    parser.add_argument("--original",required=True)
    parser.add_argument("--engineering-commit")
    parser.add_argument("--engineering")
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    original=resolve_zip(args,args.original_commit,args.original)
    if original["sha256"] != GEMINI_SHA:
        raise ValueError("Original Gemini WP6+WP7 file did not match verified source checksum")
    result={"original":original}
    if args.engineering_commit or args.engineering:
        if not (args.engineering_commit and args.engineering):
            parser.error("Supply both engineering commit and path")
        result["integration"]=resolve_zip(args,args.engineering_commit,args.engineering)
        tip=api(args.repo,"git/ref/heads/main")["object"]["sha"]
        result["remote_main_sha"]=tip
        if tip != args.engineering_commit:
            compare=api(args.repo,f"compare/{args.engineering_commit}...{tip}")
            if compare["status"] != "ahead":
                raise ValueError("Verified engineering commit is not in current main history")
    write_json(args.out,result)
    print(result)


if __name__=="__main__":
    main()
