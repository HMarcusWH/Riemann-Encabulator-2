"""Check historical profile source identities independently of the worktree."""

import hashlib
import re
import subprocess


def check_profile_snapshot(root, snapshot, paths):
    commit = snapshot["commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Profile snapshot requires a full commit object ID")
    entries = snapshot["sources"]
    declared = {entry["path"]: entry for entry in entries}
    if len(declared) != len(entries) or set(declared) != set(paths):
        raise ValueError("Profile snapshot source list differs from the implementation")

    command = ["git", "--no-replace-objects", "-C", str(root), "cat-file"]

    def read_object(*arguments):
        try:
            return subprocess.check_output([*command, *arguments], stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as error:
            raise ValueError(f"Pinned profile source unavailable: {arguments[-1]}") from error

    if read_object("-t", commit) != b"commit\n":
        raise ValueError(f"Profile snapshot object is not a commit: {commit}")
    for path in paths:
        source = read_object("blob", f"{commit}:{path}")
        framed = f"blob {len(source)}\0".encode("ascii") + source
        identity = {
            "path": path,
            "sha256": hashlib.sha256(source).hexdigest(),
            "blob_sha1": hashlib.sha1(framed, usedforsecurity=False).hexdigest(),
        }
        if declared[path] != identity:
            raise ValueError(f"Profile source identity differs from the proposed snapshot: {path}")
