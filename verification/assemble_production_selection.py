"""Assemble an additive production proposal from authored Git objects."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import production_scope as scope


def git(repo, args, index=None, data=None):
    environment = None if index is None else {**os.environ, "GIT_INDEX_FILE": str(index)}
    result = subprocess.run(["git", *args], input=data, capture_output=True, cwd=repo, env=environment)
    if result.returncode:
        raise ValueError(f"Git {args[0]} failed: {result.stderr.decode('utf-8', errors='replace').strip()}")
    return result.stdout.strip()


def put(repo, index, path, raw):
    blob = git(repo, ["hash-object", "-w", "--stdin"], index, raw).decode("ascii")
    scope.require(blob == scope.git_blob(raw), f"Git object digest differs for {path}")
    git(repo, ["update-index", "--add", "--cacheinfo", f"100644,{blob},{path}"], index)


def assemble(repo, base, candidate, out):
    scope.match(base, scope.OID, "predecessor commit")
    scope.match(candidate, scope.OID, "candidate commit")
    tree = git(repo, ["rev-parse", "--verify", f"{candidate}^{{tree}}"]).decode("ascii")
    _, predecessor = scope.open_base(repo, base)
    current = scope.Tree(repo, tree)
    fragment_paths = sorted(path for path in current.files.keys() - predecessor.files.keys()
                            if path.startswith(scope.PREFIX))
    scope.require(all(path.endswith(".json") for path in fragment_paths), "unexpected scope fragment extension")
    selection = scope.prepare(repo, tree, base, [Path(path).stem for path in fragment_paths])
    raw_selection = scope.CANONICAL(selection)
    if scope.SELECTION in current.files:
        scope.require(current.read(scope.SELECTION) == raw_selection, "committed selection differs from the authored fragments")

    with tempfile.TemporaryDirectory(prefix="encab-selection-index-") as temporary:
        index = Path(temporary).resolve() / "index"
        git(repo, ["read-tree", tree], index)
        put(repo, index, scope.SELECTION, raw_selection)
        augmented = git(repo, ["write-tree"], index).decode("ascii")
        generated, _ = scope.materialize(repo, augmented, base)
        for path, contents in generated.items():
            put(repo, index, path, contents)
        materialized_tree = git(repo, ["write-tree"], index).decode("ascii")

    report = scope.proposal(repo, materialized_tree, base)
    if scope.SELECTION in current.files:
        scope.require(materialized_tree == tree, "committed production registries differ from the generated tree")
    files = {scope.SELECTION: raw_selection, **generated}
    out.mkdir()
    for path, raw in files.items():
        file = out / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(raw)
    metadata = {
        "schema_version": 1,
        "status": "PROPOSED",
        "release_authorized": False,
        "predecessor_commit": base,
        "candidate_commit": candidate,
        "candidate_tree": tree,
        "materialized_tree": materialized_tree,
        "scope_epoch": report["scope_epoch"],
        "graph_sha256": report["graph_sha256"],
        "files_sha256": {path: scope.SHA256(raw) for path, raw in files.items()},
    }
    (out / "PROPOSAL.json").write_bytes(scope.CANONICAL(metadata))
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = assemble(args.repo.resolve(), args.base_commit, args.candidate_commit, args.out)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"PRODUCTION_PROPOSAL_REJECTED: {error}\n")
    sys.stdout.buffer.write(scope.CANONICAL(result))


if __name__ == "__main__":
    main()
