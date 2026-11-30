"""Read a pushed candidate back from a fresh GitHub clone and verify exact ZIP bytes."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from package_r2 import (
    BASE_COMMIT, GEMINI_NAME, GEMINI_SHA, MANIFEST, NAME, json_bytes, parse_manifest, verify_zip,
)

REMOTE = "https://github.com/yfei7131-source/-ai-.git"
SCOPE = "research/P05.04-R2"
PACKAGED_SOURCES = ("cad_scad/", "ssot/", "tools/")
PACKAGED_TOP_LEVEL = {"README.md", "BLOCKED.csv", "requirements.txt"}


def git(repo, *args, timeout=180):
    cmd = ["git"]
    if repo is not None:
        cmd += ["-C", str(repo)]
    cmd.extend(args)
    env = os.environ | {"GIT_TERMINAL_PROMPT": "0"}
    result = subprocess.run(cmd, capture_output=True, timeout=timeout, env=env)
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Git {args[0]} exited {result.returncode}: {message[:3000]}")
    return result.stdout


def refs(cand_ref):
    raw = git(None, "ls-remote", "--refs", REMOTE, cand_ref, "refs/heads/main")
    return {ref: oid for oid, ref in (line.split("\t") for line in raw.decode("ascii").splitlines())}


def tree(repo, commit):
    raw = git(repo, "ls-tree", "-rz", "--full-tree", commit, "--", SCOPE)
    paths = {}
    for line in raw.split(b"\0"):
        if not line:
            continue
        header, path = line.split(b"\t", 1)
        mode, kind, oid = header.decode("ascii").split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("The candidate scope should contain regular file blobs only")
        paths[path.decode("utf-8")] = (mode, oid)
    return paths


def git_oid(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def read_blob(fresh, checkout, commit, path, recorded_oid):
    contents = git(fresh, "cat-file", "blob", commit + ":" + path, timeout=300)
    local = git(checkout, "cat-file", "blob", commit + ":" + path)
    if contents != local or git_oid(contents) != recorded_oid:
        raise ValueError(f"Remote and local Git file bytes differ: {path}")
    return contents


def proof_for_zip(fresh, checkout, commit, files, scratch, path, expected=None, count=None):
    oid = files[path][1]
    contents = read_blob(fresh, checkout, commit, path, oid)
    temporary = scratch / Path(path).name
    temporary.write_bytes(contents)
    proof = verify_zip(temporary, expected, count)
    return temporary, proof | {"path": path, "git_blob_sha1": oid}


def verify_packaged_sources(archive, files):
    with ZipFile(archive) as z:
        packaged = {n for n in z.namelist() if n.startswith(PACKAGED_SOURCES) or n in PACKAGED_TOP_LEVEL}
        expected = {
            path.removeprefix(SCOPE + "/")
            for path in files
            if path.removeprefix(SCOPE + "/").startswith(PACKAGED_SOURCES)
            or path.removeprefix(SCOPE + "/") in PACKAGED_TOP_LEVEL
        }
        if packaged != expected:
            raise ValueError("Candidate branch and engineering ZIP include different source file inventories")
        for name in sorted(packaged):
            if git_oid(z.read(name)) != files[f"{SCOPE}/{name}"][1]:
                raise ValueError(f"Published source blob and ZIP member differ: {name}")
        return len(packaged)


def verify(checkout, branch, commit, expected_main):
    for oid in (commit, expected_main):
        if not re.fullmatch(r"[0-9a-f]{40}", oid):
            raise ValueError("Use a complete, lowercase Git commit SHA")
    if not branch.startswith("candidate/"):
        raise ValueError("R2 publication must target an independent candidate branch")
    candidate_ref = f"refs/heads/{branch}"
    git(None, "check-ref-format", candidate_ref)
    expected_refs = {candidate_ref: commit, "refs/heads/main": expected_main}
    if refs(candidate_ref) != expected_refs:
        raise ValueError("GitHub candidate or main ref differs from the requested publication")
    git(checkout, "merge-base", "--is-ancestor", BASE_COMMIT, commit)
    diff = git(checkout, "diff", "--name-only", "-z", BASE_COMMIT, commit, "--")
    changed = {p.decode("utf-8") for p in diff.split(b"\0") if p}
    if not changed or any(not p.startswith(SCOPE + "/") for p in changed):
        raise ValueError("The candidate changes tracked paths outside the R2 scope")
    local_files = tree(checkout, commit)
    package = f"{SCOPE}/{NAME}"
    original = f"{SCOPE}/gemini_original/{GEMINI_NAME}"
    package_hashlist = f"{SCOPE}/{MANIFEST}"
    original_hashlist = f"{SCOPE}/gemini_original/{MANIFEST}"
    state = git(checkout, "cat-file", "blob", BASE_COMMIT + ":STATE.md")
    with TemporaryDirectory(prefix="zyd-halo-r2-remote-") as tmp:
        scratch = Path(tmp)
        fresh = scratch / "candidate.git"
        git(None, "clone", "--bare", "--filter=blob:none", "--depth=1", "--single-branch",
            "--no-tags", "--branch", branch, "--", REMOTE, str(fresh), timeout=300)
        remote_sha = git(fresh, "rev-parse", candidate_ref).decode("ascii").strip()
        if remote_sha != commit:
            raise ValueError("Fresh clone checked out an unexpected candidate commit")
        git(fresh, "fetch", "--no-tags", "--filter=blob:none", "--depth=1", "origin",
            "refs/heads/main:refs/readback/main", timeout=300)
        main_sha = git(fresh, "rev-parse", "refs/readback/main").decode("ascii").strip()
        if main_sha != expected_main:
            raise ValueError("Fresh clone fetched an unexpected main commit")
        for rev in (commit, main_sha):
            if git(fresh, "cat-file", "blob", rev + ":STATE.md") != state:
                raise ValueError("Remote root STATE.md differs from the designated R1 baseline")
        remote_files = tree(fresh, commit)
        if not remote_files or remote_files != local_files:
            raise ValueError("Remote candidate and local scope trees have different file modes or Git blob hashes")
        archive, engineering = proof_for_zip(fresh, checkout, commit, remote_files, scratch, package)
        _, gemini = proof_for_zip(fresh, checkout, commit, remote_files, scratch, original, GEMINI_SHA, 8)
        for sidecar, expected in (
            (package_hashlist, {NAME: engineering["sha256"]}),
            (original_hashlist, {GEMINI_NAME: GEMINI_SHA}),
        ):
            contents = read_blob(fresh, checkout, commit, sidecar, remote_files[sidecar][1])
            if parse_manifest(contents) != expected:
                raise ValueError(f"Published SHA256 sidecar mismatch: {sidecar}")
        source_count = verify_packaged_sources(archive, remote_files)
    if refs(candidate_ref) != expected_refs:
        raise ValueError("GitHub candidate or main ref changed during independent readback")
    return {
        "verification": "FRESH_FILTERED_GITHUB_CLONE_AND_EXACT_ARCHIVE_BYTES",
        "engineering_baseline": BASE_COMMIT, "candidate_ref": candidate_ref,
        "commit_sha": commit, "remote_main_sha_before_and_after": expected_main,
        "root_state_sha256": hashlib.sha256(state).hexdigest(), "scope_blob_count": len(local_files),
        "zip_source_blobs_matched_to_candidate": source_count, "engineering": engineering,
        "gemini_original": gemini, "release_status": "NOT FOR FAB / NOT FROZEN",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--expected-main", default=BASE_COMMIT)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(args.checkout.resolve()):
        parser.error("Save remote readback evidence outside the verified worktree")
    result = json_bytes(verify(args.checkout, args.branch, args.commit, args.expected_main))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(result)
    print(result.decode("utf-8"), end="")


if __name__ == "__main__":
    main()
