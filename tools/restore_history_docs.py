#!/usr/bin/env python3
"""Restore three historical DOCX files losslessly from verified binary parts.
Run from a clone of this repository: python tools/restore_history_docs.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "research/ARCHIVE_INTEGRITY.json").read_text(encoding="utf-8"))
for doc in manifest["segmented_documents"]:
    out = ROOT / doc["path"]
    chunks = []
    for part in doc["parts"]:
        b = (ROOT / part["path"]).read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
        if len(b) != part["size"] or blob != part["sha"]:
            raise RuntimeError("Part verification failed: " + part["path"])
        chunks.append(b)
    data = b"".join(chunks)
    if len(data) != doc["size"] or hashlib.sha256(data).hexdigest() != doc["sha256"]:
        raise RuntimeError("Document verification failed: " + doc["path"])
    if out.exists() and out.read_bytes() != data:
        raise RuntimeError("Refusing to overwrite a different file: " + str(out))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print("PASS", doc["path"], doc["sha256"])
