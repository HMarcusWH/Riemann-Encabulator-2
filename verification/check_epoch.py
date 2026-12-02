"""Check the P16a.1 preservation proposal against committed Git trees."""

import argparse
from pathlib import Path
import sys

import check_graph as graph


LEGACY_COMMIT = "4f7e077576c80a10bf4c953843782e8098afbf32"
LEGACY_TREE = "2975d3eb160f1546cc1ef7a83371a2d639477ded"
LEGACY_MANIFEST = "verification/epochs/legacy-1x.json"
SUCCESSOR_MANIFEST = "verification/epochs/successor-initial.json"
SUCCESSOR_REPO = "HMarcusWH/Riemann-Encabulator-2"
RESEARCH_ARCHIVE = {
    "commit": "24895bed922d8a24ed8937c1cac56547260d4ddf",
    "tree": "8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2",
}
REGISTRIES = (
    "acceptance_gates", "api_inventory", "compiler_api_contract", "counterexamples",
    "module_contracts", "receipt_schema", "release_scope", "theorem_map",
)
PROPOSAL_PATHS = {
    "docs/NEXT_EXTRACTION_PLAN.md",
    "docs/RESEARCH_EXTRACTION_MAP.md",
    "verification/check_epoch.py",
    "verification/epochs/README.md",
    LEGACY_MANIFEST,
    SUCCESSOR_MANIFEST,
    "verification/test_epoch.py",
}
DELTA_FIELDS = (
    "api", "cases", "compiler_shapes", "contracts", "controls", "profiles",
    "protected_paths", "recipes", "sources", "supersessions",
)


def git(root, *args, allowed=(0,)):
    return graph.git(root, "--no-replace-objects", *args, allowed=allowed)


def resolve(root, ref, object_type):
    return git(root, "rev-parse", "--verify", "--end-of-options",
               f"{ref}^{{{object_type}}}").stdout.decode("ascii").strip()


def tree_entries(root, commit):
    entries = {}
    for row in git(root, "ls-tree", "-r", "-z", "--full-tree", commit).stdout.split(b"\0"):
        if row:
            metadata, path = row.split(b"\t", 1)
            mode, kind, oid = metadata.decode("ascii").split()
            entries[path.decode("utf-8")] = (mode, kind, oid)
    return entries


def blob(root, oid):
    return git(root, "cat-file", "blob", oid).stdout


def check_manifest(root, entries, path, expected):
    raw = blob(root, entries[path][2])
    actual = graph.parse(raw, path)
    graph.need(raw == graph.canonical(actual), "CANONICAL_JSON", path)
    graph.need(raw == graph.canonical(expected), "MANIFEST_MISMATCH", path)
    return graph.digest(raw)


def legacy_manifest(root, entries):
    registry_blobs = {f"verification/{name}.json": entries[f"verification/{name}.json"][2]
                      for name in REGISTRIES}
    scope_path = "verification/release_scope.json"
    scope = graph.parse(blob(root, registry_blobs[scope_path]), scope_path)
    compiler_path = "verification/compiler_api_contract.json"
    compiler = graph.parse(blob(root, registry_blobs[compiler_path]), compiler_path)
    return {
        "schema_version": 1,
        "epoch": "legacy-1x",
        "repository": graph.REPO,
        "commit": LEGACY_COMMIT,
        "tree": LEGACY_TREE,
        "basis_commit": scope["basis_commit"],
        "basis_tree": scope["basis_tree"],
        "preceding_commit": "4988a726410124a037d005a7b83b5af9e299c7a8",
        "preceding_tree": "45e078f2d6bbd46bf9f0c3e244c8fb9dab673aa7",
        "package": {"name": "riemann-encabulator", "version": scope["candidate_version"],
                    "msrv": "1.85", "publish": False},
        "toolchain": {"stable": "1.85.1", "inspection_nightly": compiler["nightly"],
                      "inspection_commit": compiler["compiler_commit"],
                      "rustdoc_schema": compiler["rustdoc_format_version"]},
        "source": {"repository": graph.UPSTREAM, "commit": graph.PIN},
        "registry_blobs": registry_blobs,
        "provider_run": {"workflow": ".github/workflows/ci.yml", "id": 46586608279,
                         "attempt": 1, "final_job_id": 142435007316},
    }


def successor_manifest(legacy_digest):
    return {
        "schema_version": 1,
        "epoch": "successor-initial",
        "repository": SUCCESSOR_REPO,
        "state": "PROPOSED",
        "legacy_manifest_sha256": legacy_digest,
        "research_archive": {"repository": graph.UPSTREAM, **RESEARCH_ARCHIVE},
        "approval": None,
        "delta": {field: [] for field in DELTA_FIELDS},
    }


def validate(root, legacy_ref, candidate_ref):
    legacy = resolve(root, legacy_ref, "commit")
    graph.need(legacy == LEGACY_COMMIT, "LEGACY_COMMIT", legacy)
    graph.need(resolve(root, legacy, "tree") == LEGACY_TREE, "LEGACY_TREE", legacy)
    candidate = resolve(root, candidate_ref, "commit")
    ancestor = git(root, "merge-base", "--is-ancestor", legacy, candidate, allowed=(0, 1))
    graph.need(ancestor.returncode == 0, "LEGACY_ANCESTRY", candidate)

    original = tree_entries(root, legacy)
    proposed = tree_entries(root, candidate)
    changed = sorted(path for path, entry in original.items() if proposed.get(path) != entry)
    graph.need(not changed, "LEGACY_PATH_CHANGED", ", ".join(changed))
    added = proposed.keys() - original.keys()
    graph.need(added == PROPOSAL_PATHS, "PROPOSAL_PATHS",
               f"unexpected {sorted(added - PROPOSAL_PATHS)}, missing {sorted(PROPOSAL_PATHS - added)}")
    for path in sorted(added):
        graph.need(proposed[path][:2] == ("100644", "blob"), "PROPOSAL_FILE_MODE", path)

    legacy_digest = check_manifest(root, proposed, LEGACY_MANIFEST, legacy_manifest(root, original))
    successor_digest = check_manifest(root, proposed, SUCCESSOR_MANIFEST,
                                      successor_manifest(legacy_digest))
    return candidate, len(original), successor_digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy", help="Pinned imported 1.x commit")
    parser.add_argument("candidate", help="Committed P16a.1 proposal")
    args = parser.parse_args()
    try:
        candidate, paths, digest = validate(Path.cwd(), args.legacy, args.candidate)
    except (graph.Invalid, graph.EnvironmentErrorREKG, OSError, UnicodeError, RecursionError) as exc:
        print(f"EPOCH_PRESERVATION_FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"EPOCH_PRESERVATION_OK: {candidate}; {paths} imported paths; "
          f"proposal SHA-256 {digest}; review pending")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
