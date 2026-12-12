"""Rustdoc JSON cross-check of the frozen, source-authored API.

Schema 42 is deliberately pinned to the actual inspection compiler. The compiler-generated auto/blanket traits
are reported separately; the checked signature types are nominal type shapes,
with the original lifetime metadata retained for review. The external
consumer separately compiles typed function and trait probes.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import qualification_support as q
import review_bundle as bundle

PREFIX = "riemann_encabulator"
TRAITS = {
    "core::clone::Clone": "Clone", "core::marker::Copy": "Copy",
    "core::fmt::Debug": "Debug", "core::cmp::Eq": "Eq",
    "core::cmp::PartialEq": "PartialEq", "core::hash::Hash": "Hash",
    "core::cmp::Ord": "Ord", "core::cmp::PartialOrd": "PartialOrd",
    "core::fmt::Display": "core::fmt::Display", "core::error::Error": "core::error::Error",
}
SUPPORTED_FORMAT = 42
MAX_RUSTDOC_BYTES = 4 * 1024 * 1024
MAX_PRODUCTION_RUSTDOC_BYTES = 8 * 1024 * 1024
LOCAL_PATHS = {
    PREFIX + "::" + module + "::" + name: name
    for module, name in (
        ("rational", "Rational"), ("interval", "Interval"),
        ("matrix", "Matrix"), ("matrix", "RationalMatrix"),
        ("gram", "Gram2"), ("gram", "RationalGram2"),
        ("certificate", "Verdict"), ("tree", "Node"), ("error", "Error"),
    )
}
ERROR_DEFINITION = PREFIX + "::error::Error"


def require(ok, message):
    q.require(ok, message)


def validate_spec(spec):
    require(type(spec["rustdoc_format_version"]) is int and
            spec["rustdoc_format_version"] == SUPPORTED_FORMAT, "unsupported authored rustdoc schema")
    require(isinstance(spec["nightly"], str) and re.fullmatch(r"nightly-\d{4}-\d{2}-\d{2}", spec["nightly"]),
            "invalid inspection nightly")
    require(isinstance(spec["compiler_commit"], str) and re.fullmatch(r"[0-9a-f]{40}", spec["compiler_commit"]),
            "invalid inspection compiler commit")
    require(isinstance(spec["compiler_release"], str) and re.fullmatch(r"\d+\.\d+\.\d+-nightly", spec["compiler_release"])
            and isinstance(spec["compiler_commit_date"], str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", spec["compiler_commit_date"]), "invalid inspection compiler release")
    hosts = spec["compiler_hosts"]
    require(isinstance(hosts, list) and hosts and len(hosts) == len(set(hosts))
            and set(hosts) <= {"x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu"}, "unsupported inspection hosts")


def validate_toolchain(version, binary, spec):
    validate_spec(spec)
    require(binary in ("rustc", "rustdoc") and isinstance(version, str), "invalid inspection identity")
    lines = version.splitlines()
    require(bool(lines) and lines[0].startswith(binary + " " + spec["compiler_release"] + " "),
            "wrong inspection version header: " + binary)
    fields = {}
    for line in lines[1:]:
        key, sep, value = line.partition(": ")
        require(sep and key and key not in fields, "malformed or duplicate inspection version field: " + binary)
        fields[key] = value
    expected = {"binary": binary, "commit-hash": spec["compiler_commit"],
                "commit-date": spec["compiler_commit_date"], "release": spec["compiler_release"]}
    for key, value in expected.items():
        require(fields.get(key) == value, f"inspection {binary} {key} mismatch: expected {value!r}; observed {fields.get(key)!r}")
    require(fields.get("host") in spec["compiler_hosts"], "unexpected inspection compiler host")
    return fields["host"]


def inspection_env():
    env = q.local_env()
    # Do not let an inherited wrapper or version-string override select a
    # different inspection compiler. Production toolchain remains unchanged.
    for name in ("RUSTC", "RUSTDOC", "RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER",
                 "RUSTC_OVERRIDE_VERSION_STRING", "RUSTFLAGS", "RUSTDOCFLAGS",
                 "CARGO_ENCODED_RUSTFLAGS", "CARGO_ENCODED_RUSTDOCFLAGS"):
        env.pop(name, None)
    return env


def inspection_identity(spec, env=None):
    validate_spec(spec)
    env = inspection_env() if env is None else env
    versions = {binary: q.command([binary, "+" + spec["nightly"], "-vV"], env=env).stdout
                for binary in ("rustc", "rustdoc")}
    hosts = {validate_toolchain(version, binary, spec) for binary, version in versions.items()}
    require(len(hosts) == 1, "rustc and rustdoc host mismatch")
    return {"toolchain": versions["rustc"], "rustdoc_toolchain": versions["rustdoc"],
            "nightly": spec["nightly"], "compiler_commit": spec["compiler_commit"],
            "compiler_release": spec["compiler_release"], "compiler_commit_date": spec["compiler_commit_date"]}


def validate_evidence_identity(record, spec):
    validate_spec(spec)
    for key in ("nightly", "compiler_commit", "compiler_release", "compiler_commit_date"):
        require(record.get(key) == spec[key], "compiler evidence identity mismatch: " + key)
    hosts = {validate_toolchain(record.get("toolchain"), "rustc", spec),
             validate_toolchain(record.get("rustdoc_toolchain"), "rustdoc", spec)}
    require(len(hosts) == 1, "compiler evidence host mismatch")
    require(type(record.get("format_version")) is int and record["format_version"] == spec["rustdoc_format_version"]
            and record.get("includes_private") is False, "compiler evidence schema/visibility mismatch")
    digest = record.get("rustdoc_sha256")
    require(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest), "missing or invalid Rustdoc digest")


def singleton(obj):
    require(isinstance(obj, dict) and len(obj) == 1, "unsupported rustdoc tagged value")
    return next(iter(obj.items()))


def approved_nominal_paths(inventory):
    """Use only nominal exports already named by the reviewed inventory."""
    paths = dict(LOCAL_PATHS)
    for row in inventory["items"]:
        symbol = row["symbol"]
        if row["kind"] in {"struct", "enum"} and symbol != PREFIX + "::Error":
            require(re.fullmatch(r"riemann_encabulator(?:::[A-Za-z_]\w*){2,}", symbol),
                    "unsupported nominal type identity: " + symbol)
            paths[symbol] = symbol.rsplit("::", 1)[-1]
    require(len(paths) == len(set(paths.values())), "ambiguous approved nominal type names")
    return paths


def observe_exports(doc, spec, *, nominal_paths=LOCAL_PATHS, production=False, include_item_ids=False):
    """Interpret pinned compiler output without admitting an expected API."""
    validate_spec(spec)
    require(type(doc.get("format_version")) is int and doc["format_version"] == spec["rustdoc_format_version"],
            f"unsupported Rustdoc schema: expected {spec['rustdoc_format_version']}; observed {doc.get('format_version')!r}")
    require(doc.get("includes_private") is False,
            f"unexpected Rustdoc private inventory: {doc.get('includes_private')!r}")
    index, paths = doc["index"], doc["paths"]
    found, actual_functions, actual_fields, actual_constants, actual_variants = {}, {}, {}, {}, {}
    compiler_generated = []
    signatures = {}
    declared_conversions, linked_conversions = set(), set()

    def item(ident):
        require(str(ident) in index, "missing rustdoc item: " + str(ident))
        return index[str(ident)]

    def inner(ident):
        return singleton(item(ident)["inner"])

    def path_name(path):
        summary = paths.get(str(path["id"]))
        require(isinstance(summary, dict) and isinstance(summary.get("path"), list) and summary["path"]
                and all(isinstance(part, str) and part for part in summary["path"]),
                "unresolved compiler type or trait path: " + str(path["id"]))
        return "::".join(summary["path"])

    def shape(ty, owner=None):
        kind, data = singleton(ty)
        if kind == "primitive":
            return data
        if kind == "generic":
            require(data == "Self" and owner is not None, "unreviewed generic type")
            return owner.rsplit("::", 1)[-1]
        if kind == "tuple":
            return "(" + ",".join(shape(x, owner) for x in data) + ")"
        if kind == "slice":
            return "[" + shape(data, owner) + "]"
        if production and kind == "array":
            length = data["len"]
            require(isinstance(length, str) and re.fullmatch(r"(?:0|[1-9][0-9]*)", length),
                    "unreviewed array length")
            return "[" + shape(data["type"], owner) + ";" + length + "]"
        if kind == "borrowed_ref":
            return "&" + ("mut" if data["is_mutable"] else "") + shape(data["type"], owner)
        if kind == "resolved_path":
            full = path_name(data)
            require(full in nominal_paths or full in {"core::result::Result", "core::option::Option"},
                    "unreviewed type path: " + full)
            name = nominal_paths.get(full, full.rsplit("::", 1)[-1])
            args = []
            if data["args"] is not None:
                require(isinstance(data["args"], dict) and set(data["args"]) == {"angle_bracketed"},
                        "unsupported generic arguments (including return-type notation): " + repr(data["args"]))
                arg_data = data["args"]["angle_bracketed"]
                require(not arg_data["constraints"], "unsupported generic argument constraints")
                for arg in arg_data["args"]:
                    k, v = singleton(arg)
                    if k == "lifetime":
                        continue
                    require(k == "type", "unsupported generic argument")
                    args.append(shape(v, owner))
            return name + ("<" + ",".join(args) + ">" if args else "")
        raise ValueError("unreviewed signature type: " + kind)

    def add(kind, symbol, ident):
        key = (kind, symbol)
        require(key not in found, "duplicate exported item: " + symbol)
        found[key] = str(ident)

    def public(ident, implicit=False):
        visibility = item(ident)["visibility"]
        return visibility == "public" or (implicit and visibility == "default")

    def function(ident, symbol, kind, owner=None):
        k, f = inner(ident)
        require(k == "function" and public(ident), "not a public function: " + symbol)
        header, sig = f["header"], f["sig"]
        require(header["is_unsafe"] is False and header["is_async"] is False
                and header["abi"] == "Rust" and sig["is_c_variadic"] is False
                and f["has_body"] is True, "unexpected function header: " + symbol)
        require(not f["generics"]["where_predicates"] and
                all(isinstance(p["kind"], dict) and set(p["kind"]) == {"lifetime"}
                    for p in f["generics"]["params"]), "unexpected function generics: " + symbol)
        actual_functions[symbol] = {"inputs": [shape(t, owner) for _, t in sig["inputs"]],
                                    "output": shape(sig["output"], owner) if sig["output"] is not None else "()",
                                    "is_const": header["is_const"]}
        signatures[symbol] = {"sig": sig, "header": header, "generics": f["generics"]}
        add(kind, symbol, ident)

    def field(ident, owner, implicit=False):
        k, data = inner(ident)
        require(k == "struct_field" and public(ident, implicit), "nonpublic field")
        symbol = owner + "::" + item(ident)["name"]
        actual_fields[symbol] = shape(data, owner)
        add("field", symbol, ident)

    def type_item(ident, symbol, definition=None):
        kind, data = inner(ident)
        require(kind in {"struct", "enum"} and public(ident), "unexpected type export: " + symbol)
        require(path_name({"id": ident}) == (definition or symbol), "unexpected type definition: " + symbol)
        add(kind, symbol, ident)
        if kind == "struct":
            k, v = singleton(data["kind"])
            if k == "plain":
                for f in v["fields"]:
                    field(f, symbol)
            else:
                require(production and k == "tuple" and v and all(x is None for x in v),
                        "unreviewed struct shape: " + symbol)
        else:
            require(not data["has_stripped_variants"], "stripped public enum variants")
            for vid in data["variants"]:
                k, variant = inner(vid)
                require(k == "variant" and public(vid, True), "nonpublic variant")
                name = symbol + "::" + item(vid)["name"]
                add("variant", name, vid)
                v = variant["kind"]
                if v == "plain":
                    actual_variants[name] = "unit"
                else:
                    vk, vd = singleton(v)
                    if vk == "tuple":
                        require(all(x is not None for x in vd), "stripped tuple field")
                        payload = []
                        for x in vd:
                            fk, ty = inner(x)
                            require(fk == "struct_field" and public(x, True), "wrong tuple field kind or visibility")
                            payload.append(shape(ty, symbol))
                        actual_variants[name] = payload
                    elif vk == "struct":
                        require(not vd["has_stripped_fields"], "stripped variant field")
                        actual_variants[name] = "named"
                        for f in vd["fields"]:
                            field(f, name, True)
                    else:
                        raise ValueError("unreviewed enum variant kind")
        for iid in data["impls"]:
            k, impl = inner(iid)
            require(k == "impl", "unresolved impl")
            trait = impl["trait"]
            if trait is None:
                for aid in impl["items"]:
                    if not public(aid):
                        continue
                    ak, av = inner(aid)
                    name = symbol + "::" + item(aid)["name"]
                    if ak == "function":
                        function(aid, name, "method", symbol)
                    elif ak == "assoc_const":
                        actual_constants[name] = shape(av["type"], symbol)
                        add("constant", name, aid)
                    else:
                        raise ValueError("unexpected inherent item: " + name)
            else:
                full = path_name(trait)
                if impl["is_synthetic"] or impl["blanket_impl"] is not None or full == "core::marker::StructuralPartialEq":
                    reason = ("synthetic" if impl["is_synthetic"] else
                              "blanket" if impl["blanket_impl"] is not None else "structural-equality-marker")
                    compiler_generated.append({"type": symbol, "trait": full,
                                               "synthetic": impl["is_synthetic"],
                                               "blanket": impl["blanket_impl"] is not None,
                                               "negative": impl["is_negative"], "classification": reason})
                    continue
                require(not impl["is_negative"], "unexpected negative explicit trait: " + full)
                name = TRAITS.get(full)
                if production and full == "core::default::Default":
                    name = "Default"
                if production and full in {"core::convert::From", "core::convert::TryFrom"}:
                    # Rustdoc 42 can attach a conversion to both its owner
                    # and the other nominal type named in its arguments.
                    # Require the owner entry before accepting either link.
                    kind, target = singleton(impl["for"])
                    require(kind == "resolved_path", "unsupported conversion trait owner: " + full)
                    if str(target["id"]) != str(ident):
                        linked_conversions.add(str(iid))
                        continue
                    declared_conversions.add(str(iid))
                    kind, args = singleton(trait["args"])
                    require(kind == "angle_bracketed" and not args["constraints"] and len(args["args"]) == 1,
                            "unsupported conversion trait arguments: " + full)
                    kind, arg = singleton(args["args"][0])
                    require(kind == "type", "unsupported conversion trait argument kind: " + full)
                    name = full.rsplit("::", 1)[-1] + "<" + shape(arg, symbol) + ">"
                require(name is not None, "unexpected explicit trait: " + full)
                add("trait", symbol + " [" + name + "]", iid)

    def module(ident, symbol):
        k, data = inner(ident)
        require(k == "module" and not data["is_stripped"], "unreviewed module")
        for cid in data["items"]:
            kind, value = inner(cid)
            if kind == "module" and value["is_stripped"]:
                continue
            if not public(cid):
                continue
            if kind == "use":
                require(not value["is_glob"] and value["id"] is not None, "unresolved reexport")
                name = symbol + "::" + value["name"]
                # At the pinned schema, a private-module re-export is a
                # public use item whose target retains its defining path.
                require(name == PREFIX + "::Error" and
                        path_name({"id": value["id"]}) == ERROR_DEFINITION,
                        "unexpected reexport target: " + name)
                add("reexport", name, cid)
                type_item(value["id"], name, ERROR_DEFINITION)
                continue
            name = symbol + "::" + item(cid)["name"]
            if kind == "module":
                add(kind, name, cid)
                module(cid, name)
            elif kind in {"struct", "enum"}:
                type_item(cid, name)
            elif kind == "function":
                function(cid, name, "function")
            else:
                raise ValueError("unexpected public item kind: " + kind)

    require(item(doc["root"])["name"] == PREFIX, "wrong crate root")
    module(doc["root"], PREFIX)
    require(linked_conversions <= declared_conversions, "conversion trait link is missing its public owner")
    entries = [{"kind": kind, "symbol": symbol} for kind, symbol in sorted(found)]
    if include_item_ids:
        for row in entries:
            row["rustdoc_id"] = found[row["kind"], row["symbol"]]
    return {"entries": entries,
            "function_shapes": actual_functions, "signature_metadata": signatures,
            "field_types": actual_fields, "constant_types": actual_constants,
            "variant_shapes": actual_variants, "compiler_generated_traits": sorted(compiler_generated,
                key=lambda row: (row["type"], row["trait"], row["synthetic"], row["blanket"], row["negative"])),
            "format_version": doc["format_version"], "includes_private": doc["includes_private"],
            "scope": "Nominal signature shapes and actual exports; lifetime metadata retained, external typed probes complement this inspection."}


def audit(doc, inventory, spec, *, nominal_paths=LOCAL_PATHS, production=False):
    result = observe_exports(doc, spec, nominal_paths=nominal_paths, production=production)
    actual = {(item["kind"], item["symbol"]) for item in result["entries"]}
    expected = {(item["kind"], item["symbol"]) for item in inventory["items"]}
    require(len(expected) == len(inventory["items"]), "duplicate source inventory entry")
    require(actual == expected, "compiler API mismatch; missing=" + repr(sorted(expected - actual)) +
            "; extra=" + repr(sorted(actual - expected)))
    actual_functions = result["function_shapes"]
    require(actual_functions == spec["functions"], "compiler function signature mismatch: " +
            repr(sorted(k for k in set(actual_functions) | set(spec["functions"])
                        if actual_functions.get(k) != spec["functions"].get(k))))
    require(result["field_types"] == spec["fields"] and result["constant_types"] == spec["constants"]
            and result["variant_shapes"] == spec["variants"], "compiler field/constant/variant type mismatch")
    return result


def read_rustdoc(path, *, production=False):
    limit = MAX_PRODUCTION_RUSTDOC_BYTES if production else MAX_RUSTDOC_BYTES
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit, "invalid or oversized Rustdoc JSON")
    return raw


def parse_rustdoc(raw, *, production=False):
    limit = MAX_PRODUCTION_RUSTDOC_BYTES if production else MAX_RUSTDOC_BYTES
    require(isinstance(raw, bytes) and 0 < len(raw) <= limit, "invalid or oversized Rustdoc JSON")
    doc = bundle.parse(raw)
    require(isinstance(doc, dict), "invalid Rustdoc root")
    print(f"RUSTDOC_SCHEMA_OBSERVED: format_version={doc.get('format_version')!r}; includes_private={doc.get('includes_private')!r}; sha256={q.sha256(raw)}")
    return doc


def build_evidence(raw, inventory, spec, identity, *, nominal_paths=LOCAL_PATHS, production=False):
    result = audit(parse_rustdoc(raw, production=production), inventory, spec,
                   nominal_paths=nominal_paths, production=production)
    result.update(identity, rustdoc_sha256=q.sha256(raw), rustdoc_json=raw.decode("utf-8"))
    validate_evidence_identity(result, spec)
    return result


def verify_raw_evidence(record, inventory, spec, *, nominal_paths=LOCAL_PATHS, production=False):
    """Re-audit the exact compiler output carried in the same one-member ZIP."""
    validate_evidence_identity(record, spec)
    raw = record.get("rustdoc_json")
    require(isinstance(raw, str), "missing raw Rustdoc evidence")
    raw = raw.encode("utf-8")
    limit = MAX_PRODUCTION_RUSTDOC_BYTES if production else MAX_RUSTDOC_BYTES
    require(0 < len(raw) <= limit and q.sha256(raw) == record["rustdoc_sha256"],
            "Rustdoc evidence digest mismatch")
    result = audit(bundle.parse(raw), inventory, spec, nominal_paths=nominal_paths, production=production)
    require(all(record.get(key) == value for key, value in result.items()), "raw Rustdoc and reported API differ")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rustdoc", type=Path, required=True)
    args = parser.parse_args()
    co, reg, _, ctx = q.context()
    inventory = bundle.parse((q.ROOT / "verification/api_inventory.json").read_bytes())
    spec = bundle.parse((q.ROOT / "verification/compiler_api_contract.json").read_bytes())
    identity = inspection_identity(spec)
    print("INSPECTION_TOOLCHAIN_OK:", identity["compiler_release"], identity["compiler_commit"])
    print(identity["toolchain"], end="")
    print(identity["rustdoc_toolchain"], end="")
    raw = read_rustdoc(args.rustdoc)
    result = build_evidence(raw, inventory, spec, identity)
    require(len(result["entries"]) == 161 and len(result["function_shapes"]) == 73
            and sum(row["kind"] == "trait" for row in result["entries"]) == 47,
            "candidate API scope changed")
    verify_raw_evidence(result, inventory, spec)
    print("COMPILER_API_OK: schema 42; 161 authored entries; 73 function/method type shapes; 47 authored traits; raw output reconciled")
    q.save(co, ctx, "compiler-api", result)


if __name__ == "__main__":
    main()
