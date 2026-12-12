"""Materialize the initial successor scope from the pinned 1.x Git tree."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


BASE_COMMIT = "4f7e077576c80a10bf4c953843782e8098afbf32"
BASE_TREE = "2975d3eb160f1546cc1ef7a83371a2d639477ded"
SELECTION_PATH = "verification/epochs/p16a2-selection.json"
FRAGMENT_PATH = "verification/scope_fragments/p16a2-inherit.json"
TRANSITION_PATH = "verification/epochs/p16a2-transition.json"
PACKAGE_ID = "p16a2-inherit"
EPOCH = "successor-initial"
REGISTRY_PATHS = tuple(f"verification/{name}.json" for name in (
    "acceptance_gates", "api_inventory", "compiler_api_contract", "counterexamples",
    "module_contracts", "receipt_schema", "release_scope", "theorem_map",
))


def canonical(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def parse(raw, path):
    def unique_pairs(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError(f"duplicate JSON key {key!r} in {path}")
            value[key] = item
        return value

    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    canonical(value)  # Reject nonfinite numbers and invalid UTF-8 scalar values.
    return value


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def git(root, *args):
    proc = subprocess.run(["git", "--no-replace-objects", *args], cwd=root,
                          capture_output=True, check=False)
    if proc.returncode:
        raise ValueError(f"git {args[0]} failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout


def batch_blobs(root, objects, *, retain=(), retention_limit=None, env=None, timeout=None):
    """Verify framed Git blobs in bounded chunks and keep only requested contents."""
    objects = sorted(set(objects))
    if any(re.fullmatch(r"[a-f0-9]{40}", oid) is None for oid in objects):
        raise ValueError("full Git blob identities required")
    retain = set(retain)
    results = {}
    retained = 0
    for offset in range(0, len(objects), 512):
        batch = objects[offset:offset + 512]
        requests = ("\n".join(batch) + "\n").encode("ascii")
        with tempfile.TemporaryFile() as frames:
            try:
                result = subprocess.run(
                    ["git", "--no-replace-objects", "cat-file", "--batch"], cwd=root,
                    input=requests, stdout=frames, stderr=subprocess.PIPE, env=env, timeout=timeout,
                )
            except subprocess.TimeoutExpired as exc:
                raise ValueError("pinned Git blob lookup timed out") from exc
            if result.returncode:
                raise ValueError("Git blob lookup failed: " + result.stderr.decode("utf-8", "replace").strip())
            frames.seek(0)
            for oid in batch:
                header = re.fullmatch(rb"([a-f0-9]{40}) blob (0|[1-9][0-9]*)\n", frames.readline(100))
                if header is None or header[1].decode("ascii") != oid:
                    raise ValueError("unexpected Git blob header for " + oid)
                size = int(header[2])
                keep = oid in retain and (retention_limit is None or size <= retention_limit - retained)
                raw = bytearray() if keep else None
                blob = hashlib.sha1(b"blob " + header[2] + b"\0")
                digest = hashlib.sha256()
                remaining = size
                while remaining:
                    chunk = frames.read(min(remaining, 64 * 1024))
                    if not chunk:
                        raise ValueError("truncated Git blob frame for " + oid)
                    remaining -= len(chunk)
                    blob.update(chunk)
                    digest.update(chunk)
                    if keep:
                        raw.extend(chunk)
                if frames.read(1) != b"\n" or blob.hexdigest() != oid:
                    raise ValueError("invalid Git blob frame for " + oid)
                results[oid] = (bytes(raw) if keep else None, digest.hexdigest())
                if keep:
                    retained += size
            if frames.read(1):
                raise ValueError("unexpected trailing Git object data")
    return results


def tree_blobs(raw):
    """Decode regular-file entries from a NUL-delimited literal Git tree query."""
    rows = raw.split(b"\0")
    if rows[-1] != b"":
        raise ValueError("truncated Git tree listing")
    files = {}
    for row in rows[:-1]:
        metadata, name = row.split(b"\t", 1)
        mode, kind, oid = metadata.decode("ascii").split()
        path = name.decode("utf-8")
        if (path in files or mode not in {"100644", "100755"} or kind != "blob"
                or re.fullmatch(r"[a-f0-9]{40}", oid) is None):
            raise ValueError("invalid or ambiguous source blob: " + path)
        files[path] = oid
    return files


def read_tree_blobs(root, *paths):
    names = tree_blobs(git(root, "ls-tree", "-rz", "--full-tree", BASE_COMMIT, "--", *paths))
    verified = batch_blobs(root, names.values(), retain=names.values())
    return {path: verified[oid][0] for path, oid in names.items()}


def read(root, path):
    candidate = root
    for part in path.split("/"):
        candidate /= part
        if candidate.is_symlink():
            raise ValueError(f"scope input uses a symbolic link: {path}")
    return candidate.read_bytes()


def materialize(root):
    """Return the eight generated inherited registries, as exact legacy bytes."""
    tree = git(root, "rev-parse", "--verify", f"{BASE_COMMIT}^{{tree}}").decode("ascii").strip()
    if tree != BASE_TREE:
        raise ValueError("unexpected inherited Git tree")
    registries = read_tree_blobs(root, *REGISTRY_PATHS)
    if registries.keys() != set(REGISTRY_PATHS):
        raise ValueError("missing or unexpected inherited registry path")
    return registries


def recipe_inputs(root):
    return read_tree_blobs(root, "README.md", "docs/guide")


def unique_index(rows, key, label):
    indexed = {}
    for row in rows:
        identity = key(row)
        if identity in indexed:
            raise ValueError(f"duplicate {label}: {identity}")
        indexed[identity] = row
    return [indexed[identity] for identity in sorted(indexed)]


def decode_registries(registries):
    return {Path(path).stem: parse(raw, path) for path, raw in registries.items()}


def members(registries, recipes):
    return decoded_members(decode_registries(registries), recipes)


def decoded_members(by_name, recipes):
    contracts = unique_index(by_name["module_contracts"]["contracts"], lambda row: row["id"], "contract")
    selected_ids = by_name["release_scope"]["selected_contracts"]
    if [row["id"] for row in contracts] != selected_ids:
        raise ValueError("inherited contract selection differs from the module contract registry")

    theorem_map = by_name["theorem_map"]
    source_rows = unique_index(theorem_map["sources"], lambda row: row["id"], "source")
    bindings = unique_index(theorem_map["bindings"], lambda row: row["contract_id"], "source binding")
    compiler = by_name["compiler_api_contract"]
    return {
        "api": unique_index(by_name["api_inventory"]["items"],
                            lambda row: (row["kind"], row["symbol"]), "API item"),
        "bindings": bindings,
        "cases": unique_index(({**case, "contract_id": row["id"]} for row in contracts
                               for case in row["reference_cases"]), lambda row: row["id"], "case"),
        "compiler_shapes": [{"kind": kind, "symbol": symbol, "shape": shape}
                            for kind in ("constants", "fields", "functions", "variants")
                            for symbol, shape in sorted(compiler[kind].items())],
        "contracts": [{"id": row["id"], "module_id": row["module_id"],
                       "release_scope": row["release_scope"], "state": row["state"]} for row in contracts],
        "controls": unique_index(by_name["counterexamples"]["controls"], lambda row: row["id"], "control"),
        "recipes": unique_index(({"id": identity, "path": path} for path, raw in recipes.items()
                                 for identity in re.findall(r"^<!-- recipe: ([a-z][a-z0-9-]*) -->$",
                                                           raw.decode("utf-8"), re.MULTILINE)),
                                lambda row: row["id"], "recipe"),
        "sources": source_rows,
    }


def proposal(registries, recipes, transition_sha256):
    inventory = members(registries, recipes)
    scope_digest = sha256(registries["verification/release_scope.json"])
    fragment = canonical({
        "schema_version": 1,
        "scope_epoch": EPOCH,
        "package_id": PACKAGE_ID,
        "base_scope_digest": scope_digest,
        "registry_sha256": {path: sha256(raw) for path, raw in registries.items()},
        "recipe_files_sha256": {path: sha256(raw) for path, raw in recipes.items()},
        "delta": {kind: [] for kind in (*inventory, "package_paths", "profiles", "protected_paths", "supersessions")},
    })
    selection = canonical({
        "schema_version": 1,
        "scope_epoch": EPOCH,
        "repository": "HMarcusWH/Riemann-Encabulator-2",
        "state": "PROPOSED",
        "approval": None,
        "base": {"repository": "HMarcusWH/Riemann-Encabulator", "commit": BASE_COMMIT,
                 "tree": BASE_TREE, "scope_sha256": scope_digest},
        "fragments": [{"id": PACKAGE_ID, "path": FRAGMENT_PATH, "sha256": sha256(fragment)}],
        "membership": {kind: {"count": len(rows), "sha256": sha256(canonical(rows))}
                       for kind, rows in inventory.items()},
        "transition_sha256": transition_sha256,
    })
    return fragment, selection


def validate(root):
    registries = materialize(root)
    recipes = recipe_inputs(root)
    fragment, selection = proposal(registries, recipes, sha256(read(root, TRANSITION_PATH)))
    for path, expected in ((SELECTION_PATH, selection), (FRAGMENT_PATH, fragment)):
        actual = read(root, path)
        if canonical(parse(actual, path)) != actual:
            raise ValueError(f"noncanonical scope input: {path}")
        if actual != expected:
            raise ValueError(f"scope input differs from the pinned inheritance proposal: {path}")
    for path, expected in (registries | recipes).items():
        if read(root, path) != expected:
            raise ValueError(f"generated scope bytes differ: {path}")
    return sha256(selection)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check",))
    parser.parse_args()
    try:
        digest = validate(Path.cwd())
    except (ValueError, OSError, UnicodeError, RecursionError) as exc:
        print(f"SCOPE_GENERATION_FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"SCOPE_GENERATION_OK: {len(REGISTRY_PATHS)} inherited registries; "
          f"selection SHA-256 {digest}; review pending")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
