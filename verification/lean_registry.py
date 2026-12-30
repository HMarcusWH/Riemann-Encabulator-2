"""Index pinned Lean source receipts alongside Encabulator's contract bindings."""

import argparse
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_scope as inherited
from production_scope import SELECTION, fields, match, path, require, sequence, text, unique, version


BASE_MAP = "verification/theorem_map.json"
FRAGMENTS = "verification/scope_fragments"
AUDIT_MANIFEST = "verification/lean_source_receipts.json"
OID = r"[0-9a-f]{40}"
DIGEST = r"[0-9a-f]{64}"
AXIOM_LINE = re.compile(
    r"^'([^\n]+?)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)",
    re.MULTILINE | re.DOTALL,
)


def load(root, relative):
    return inherited.parse(inherited.read(root, relative), relative)


def theorem_maps(root):
    yield BASE_MAP, load(root, BASE_MAP)
    selected = {}
    if (root / SELECTION).is_file():
        proposal = load(root, SELECTION)
        version(proposal, SELECTION)
        for item in sequence(proposal["fragments"], "selected fragments"):
            fields(item, "id path sha256", "selected fragment")
            name = match(item["id"], r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", "selected fragment ID")
            relative = f"{FRAGMENTS}/{name}.json"
            require(item["path"] == relative and relative not in selected, "invalid selected fragment path")
            selected[relative] = match(item["sha256"], DIGEST, "selected fragment digest")
    for fragment in sorted((root / FRAGMENTS).glob("*.json")):
        relative = fragment.relative_to(root).as_posix()
        raw = inherited.read(root, relative)
        if relative in selected:
            require(inherited.sha256(raw) == selected.pop(relative), f"selected fragment digest changed: {relative}")
        registries = inherited.parse(raw, relative).get("registries", {})
        if "theorem_map" in registries:
            yield relative, registries["theorem_map"]
    require(not selected, "selected theorem source fragments are missing")


def source_identity(source, name):
    return (source["repo"], source["path"], source["blob_sha1"], name)


def audit_artifact(root, relative, digest, label):
    path(relative)
    require(relative.startswith("verification/"), f"{label} must be a verification artifact")
    match(digest, DIGEST, label + " SHA-256")
    raw = inherited.read(root, relative)
    require(inherited.sha256(raw) == digest, f"{label} bytes differ: {relative}")
    return raw


def validate_source(source):
    match(source["repo"], r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", "source repository")
    match(source["commit"], OID, "source commit")
    match(source["blob_sha1"], OID, "source Git blob")
    path(source["path"])
    require(source["path"].endswith(".lean"), "expected a Lean source path")


def source_audits(root):
    manifest = load(root, AUDIT_MANIFEST)
    fields(manifest, "schema_version receipts", AUDIT_MANIFEST)
    version(manifest, AUDIT_MANIFEST)
    audits = {}
    seen_receipts = set()
    for receipt in sequence(manifest["receipts"], "Lean source receipts"):
        fields(receipt, "id receipt_path receipt_sha256 audit_path audit_sha256 documentation_path "
               "lean_version lean_commit mathlib_commit trust_modes declarations", "Lean source receipt")
        identity = match(receipt["id"], r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", "Lean source receipt ID")
        require(identity not in audits, f"duplicate Lean source receipt: {identity}")
        for key in ("lean_commit", "mathlib_commit"):
            match(receipt[key], OID, key)
        text(receipt["lean_version"], "Lean version")
        modes = sequence(receipt["trust_modes"], "Lean trust modes")
        require(modes and sorted(set(modes)) == modes
                and all(mode in {"default", "trust-zero"} for mode in modes),
                f"invalid trust modes for {identity}")
        raw = audit_artifact(root, receipt["receipt_path"], receipt["receipt_sha256"], "Lean receipt")
        require(receipt["receipt_path"] not in seen_receipts, "duplicate Lean receipt path")
        seen_receipts.add(receipt["receipt_path"])
        audit_artifact(root, receipt["audit_path"], receipt["audit_sha256"], "Lean audit wrapper")
        doc = path(receipt["documentation_path"])
        require(doc.startswith("verification/"), "expected a verification guide")
        inherited.read(root, doc)

        recorded = {}
        for name, axioms in AXIOM_LINE.findall(raw.decode("utf-8")):
            require(name not in recorded, f"duplicate axiom entry: {name}")
            recorded[name] = sorted(x.strip() for x in axioms.split(",") if x.strip())
        entries = unique(sequence(receipt["declarations"], "audited declarations"),
                         lambda row: row["name"], "audited declaration")
        require(entries and set(entries) == set(recorded),
                f"audited declarations differ from the axiom receipt: {identity}")
        for name, entry in entries.items():
            text(name, "Lean declaration name")
            fields(entry, "kind name source axioms", "audited declaration")
            require(entry["kind"] in {"definition", "theorem"}, f"invalid declaration kind: {name}")
            fields(entry["source"], "repo commit path blob_sha1", "audited source")
            validate_source(entry["source"])
            axioms = sequence(entry["axioms"], "recorded axioms")
            require(len(axioms) == len(set(axioms)) and sorted(axioms) == recorded[name],
                    f"recorded axioms differ for {name}")
        audits[identity] = receipt
    return audits


def build_registry(root):
    sources = {}
    bindings = {}
    inputs = []
    materialized = (root / SELECTION).is_file()
    for relative, registry in theorem_maps(root):
        inputs.append(relative)
        for source in registry["sources"]:
            identity = source["id"]
            if materialized and relative != BASE_MAP:
                require(sources.get(identity) == source, f"materialized Lean source differs from its fragment: {identity}")
            require(identity not in sources or sources[identity] == source,
                    f"conflicting source identity: {identity}")
            sources[identity] = source
        for binding in registry["bindings"]:
            identity = binding["contract_id"]
            if materialized and relative != BASE_MAP:
                require(bindings.get(identity) == (BASE_MAP, binding),
                        f"materialized Lean binding differs from its fragment or has multiple owners: {identity}")
            else:
                require(identity not in bindings, f"duplicate Lean registry contract: {identity}")
            bindings[identity] = (relative, binding)

    audits = source_audits(root)
    audit_lookup = {}
    for audit_id, receipt in sorted(audits.items()):
        for entry in receipt["declarations"]:
            source = entry["source"]
            key = source_identity(source, entry["name"])
            audit_lookup.setdefault(key, []).append((audit_id, source["commit"]))

    lean_sources = {}
    for source_id, source in sorted(sources.items()):
        if source["kind"] != "lean_declaration":
            continue
        validate_source(source)
        name = text(source["declaration"], "Lean declaration name")
        checks = [
            {"receipt_id": audit_id,
             "match": "exact-pin" if checked_commit == source["commit"] else "same-file-blob"}
            for audit_id, checked_commit in audit_lookup.get(source_identity(source, name), [])
        ]
        lean_sources[source_id] = {**source, "source_audits": checks}

    contracts = {}
    for contract_id, (relative, binding) in sorted(bindings.items()):
        anchors = []
        for anchor in binding["anchors"]:
            identity = anchor["source_id"]
            require(identity in sources, f"unknown source {identity} in {contract_id}")
            if identity in lean_sources:
                anchors.append(anchor)
        primary = sorted({a["source_id"] for a in anchors if a["role"] == "primary"})
        missing = [key for key in primary
                   if not any(row["match"] == "exact-pin" for row in lean_sources[key]["source_audits"])]
        contracts[contract_id] = {
            "primary_sources": primary,
            "primary_missing_exact": missing,
            "binding_path": relative,
            "relation": binding["relation"],
            "lean_anchors": anchors,
        }

    return {
        "schema_version": 1,
        "inputs": inputs + ([SELECTION] if materialized else []) + [AUDIT_MANIFEST],
        "contracts": contracts,
        "lean_sources": lean_sources,
        "source_audits": audits,
    }


def summarize(registry):
    sources = registry["lean_sources"]
    contracts = registry["contracts"]
    return {
        "contract_bindings": len(contracts),
        "lean_anchored_contracts": sum(bool(r["lean_anchors"]) for r in contracts.values()),
        "primary_lean_contracts": sum(any(a["role"] == "primary" for a in r["lean_anchors"])
                                      for r in contracts.values()),
        "contracts_with_all_primary_exact": sum(bool(r["primary_sources"]) and not r["primary_missing_exact"]
                                                for r in contracts.values()),
        "contracts_with_any_primary_exact": sum(len(r["primary_sources"]) > len(r["primary_missing_exact"])
                                                for r in contracts.values()),
        "lean_source_rows": len(sources),
        "source_rows_with_audit": sum(bool(r["source_audits"]) for r in sources.values()),
        "source_rows_with_exact_pin_audit": sum(any(a["match"] == "exact-pin" for a in r["source_audits"])
                                               for r in sources.values()),
        "contracts_with_audited_lean_anchor": sum(
            any(sources[a["source_id"]]["source_audits"] for a in r["lean_anchors"])
            for r in contracts.values()
        ),
        "source_audit_receipts": len(registry["source_audits"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write the checked registry as canonical JSON")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        registry = build_registry(root)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_bytes(inherited.canonical(registry))
        print(inherited.canonical(summarize(registry)).decode(), end="")
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Lean registry: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
