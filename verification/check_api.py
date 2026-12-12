"""Conservative public source census plus exact reviewed-byte binding.

This intentionally recognizes the current conventional declaration layout, not
all Rust grammar or compiler-generated blanket/auto trait implementations.
Changing any core source byte requires review of the inventory. It is not a
formal compiler-level API proof or an independent release approval.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "riemann_encabulator"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def key(kind, symbol):
    return kind + "|" + symbol


def is_private_production_module(path, read_source):
    """Recognize the bounded scalar implementation behind the private module declaration."""
    if path != "src/arithmetic/rational128.rs":
        return False
    parent = read_source("src/wide.rs").splitlines()
    declaration = [b'#[path = "arithmetic/rational128.rs"]', b"mod rational128;"]
    require(any(parent[index:index + 2] == declaration for index in range(len(parent))),
            "private arithmetic module binding changed")
    return True


def scan(path, raw, *, production=False):
    """Extract source-authored declarations, explicit derives and trait impls.

    The whole-file blob binding covers signatures and bodies beyond the
    declaration names. Unknown visibility/layout forms are rejected.
    """
    stem = Path(path).stem
    prefix = PREFIX if stem in {"lib", "error"} else PREFIX + "::" + stem
    found = set()
    context = None
    owner = None
    variant = None
    pending = []
    private_traits = set()
    lifetimes = r"(?:<'[A-Za-z_]\w*(?:, '[A-Za-z_]\w*)*>)?" if production else ""

    def add(kind, name):
        k = key(kind, name)
        require(k not in found, f"duplicate declaration {path}: {k}")
        found.add(k)

    for line in raw.decode("utf-8").splitlines():
        if line == "}":
            context = owner = variant = None
        match = re.fullmatch(r"#\[derive\(([^)]+)\)\]", line)
        if match:
            require(not pending, "unexpected adjacent derives: " + path)
            pending = [v.strip() for v in match[1].split(",")]
            continue
        if production:
            match = re.match(r"^trait ([A-Za-z_]\w*)\b", line)
            if match:
                private_traits.add(match[1])
                pending = []
                continue
            if re.match(r"^(?:pub\((?:crate|super|self)\) )?(?:struct|enum) \w+", line):
                pending = []
                continue
            match = re.fullmatch(r"pub struct (\w+)\(([\w:]+)\);", line)
            if match:
                opaque = prefix + "::" + match[1]
                add("struct", opaque)
                for trait in pending:
                    add("trait", opaque + " [" + trait + "]")
                pending = []
                continue
            match = re.fullmatch(r"impl ([\w:]+(?:<[A-Za-z_]\w*>)?) for (\w+) (?:\{|\{\})", line)
            if match:
                if match[1] not in private_traits:
                    trait = {"fmt::Display": "core::fmt::Display"}.get(match[1], match[1])
                    add("trait", prefix + "::" + match[2] + " [" + trait + "]")
                context, owner = "trait", None
                continue
            if re.match(r"^\s*pub\((?:crate|super|self)\) ", line):
                continue
        match = re.match(r"^pub (struct|enum) (\w+)(?:<[^>]+>)? \{", line)
        if match:
            context = match[1]
            owner = prefix + "::" + match[2]
            add(context, owner)
            for trait in pending:
                add("trait", owner + " [" + trait + "]")
            pending = []
            continue
        match = re.match(r"^impl(?:<[^>]+>)? ([A-Za-z_]\w*)(?:<[^>]+>)? \{", line)
        if match:
            context, owner = "inherent", prefix + "::" + match[1]
            continue
        match = re.match(r"^impl ([\w:]+) for (\w+) \{", line)
        if match:
            add("trait", prefix + "::" + match[2] + " [" + match[1] + "]")
            context, owner = "trait", None
            continue
        if context == "enum":
            if production:
                match = re.fullmatch(r"    ([A-Z]\w*) \{ (.+) \},?", line)
                if match:
                    variant = owner + "::" + match[1]
                    add("variant", variant)
                    for field in match[2].split(", "):
                        name = re.fullmatch(r"(\w+): .+", field)
                        require(name is not None, "unsupported inline enum field: " + path)
                        add("field", variant + "::" + name[1])
                    continue
            match = re.match(r"^    ([A-Z]\w*)(?:\([^)]*\)| \{)?,?$", line)
            if match:
                variant = owner + "::" + match[1]
                add("variant", variant)
                continue
            match = re.match(r"^        (\w+): .+,$", line)
            if match:
                require(variant is not None, "unowned enum field")
                add("field", variant + "::" + match[1])
                continue
        match = re.match(r"^    pub (\w+):", line)
        if match:
            require(context == "struct", "unowned public field")
            add("field", owner + "::" + match[1])
            continue
        match = re.match(r"^    pub (?:const )?fn (\w+)" + lifetimes + r"\(", line)
        if match:
            require(context == "inherent", "unowned public method")
            add("method", owner + "::" + match[1])
            continue
        match = re.match(r"^    pub const (\w+):", line)
        if match:
            require(context == "inherent", "unowned associated constant")
            add("constant", owner + "::" + match[1])
            continue
        match = re.match(r"^pub (?:const )?fn (\w+)" + lifetimes + r"\(", line)
        if match:
            add("function", prefix + "::" + match[1])
            continue
        match = re.fullmatch(r"pub mod (\w+);", line)
        if match:
            add("module", PREFIX + "::" + match[1])
            continue
        if line == "pub use error::Error;":
            add("reexport", PREFIX + "::Error")
            continue
        require(not re.match(r"^\s*pub\b", line), "unsupported public declaration: " + path + ": " + line)
        require(not line.startswith("impl ") and not line.startswith("impl<"), "unsupported impl: " + path + ": " + line)
    require(not pending, "unbound derive: " + path)
    return found


def load_sources(root=ROOT):
    p = subprocess.run(["git", "ls-files", "-z", "--", "src"], cwd=root, check=True, capture_output=True)
    paths = {name.decode("utf-8") for name in p.stdout.split(b"\0") if name and name.endswith(b".rs")}
    sources = {}
    for path in paths:
        source = root / path
        require(source.is_file() and not source.is_symlink() and source.resolve().is_relative_to(root), "unsafe source: " + path)
        sources[path] = source.read_bytes()
    return sources


def load(root=ROOT):
    sources = load_sources(root)
    inventory = json.loads((root / "verification/api_inventory.json").read_text(encoding="utf-8"))
    registry = json.loads((root / "verification/module_contracts.json").read_text(encoding="utf-8"))
    return inventory, registry, sources


def validate(inventory, registry, sources, *, production=False):
    require(set(inventory) == {"schema_version", "review_basis", "authority", "files", "items"}
            and type(inventory["schema_version"]) is int and inventory["schema_version"] == 1, "inventory schema")
    require(re.fullmatch(r"[0-9a-f]{40}", inventory["review_basis"]) is not None, "review basis")
    require(isinstance(inventory["authority"], str) and inventory["authority"], "inventory authority")
    files = inventory["files"]
    require(set(files) == set(sources), "source inventory mismatch")
    modules = {m["id"]: m for m in registry["modules"]}
    implemented = {m["path"]: m["id"] for m in modules.values() if m["state"] == "implemented"}
    require(set(implemented) == set(sources), "implemented module mismatch")
    contracts = {c["id"]: c for c in registry["contracts"] if c["state"] == "implemented"}
    seen = set()
    primary = set()
    scanned = set()
    for path, raw in sources.items():
        entry = files[path]
        require(set(entry) == {"blob_sha1", "module_id"} and entry["module_id"] == implemented[path], "file owner: " + path)
        require(entry["blob_sha1"] == blob_sha(raw), "stale reviewed bytes: " + path)
        if production and is_private_production_module(path, sources.__getitem__):
            require(implemented[path] == "mod:WIDE-SCALAR-KERNEL",
                    "private arithmetic module owner changed")
            continue
        scanned.update((path, item) for item in scan(path, raw, production=production))
    for row in inventory["items"]:
        require(set(row) == {"path", "kind", "symbol", "module_id", "contract_id"}, "item schema")
        path, kind, symbol, mid, cid = (row[k] for k in ("path", "kind", "symbol", "module_id", "contract_id"))
        item = (path, key(kind, symbol))
        require(item not in seen, "duplicate API item: " + symbol)
        seen.add(item)
        require(item in scanned and mid in modules, "unknown declaration: " + symbol)
        if kind == "module":
            require(path == "src/lib.rs" and cid is None and modules[mid]["path"] == "src/" + symbol.rsplit("::", 1)[-1] + ".rs", "module export mapping")
            continue
        require(cid in contracts, "unmapped contract: " + symbol)
        c = contracts[cid]
        require(c["module_id"] == mid, "contract module mismatch: " + symbol)
        if kind == "reexport":
            require(path == "src/lib.rs" and symbol == c["rust_symbol"], "reexport mapping")
            continue
        require(mid == implemented[path], "item module mismatch: " + symbol)
        declared = {c["rust_symbol"], *c["aliases"]}
        if symbol in declared and kind != "trait":
            primary.add((cid, symbol))
        else:
            # Grouped members must belong to the type explicitly covered by
            # this contract; no unrelated free function can piggyback on it.
            require(kind in {"method", "constant", "field", "variant", "trait"}
                    and any(symbol.startswith(s + "::") or (kind == "trait" and symbol.startswith(s + " ["))
                            for s in declared), "ungrouped declaration: " + symbol)
    require(seen == scanned, "unmapped declarations: " + repr(sorted(scanned - seen)))
    require(primary == {(cid, symbol) for cid, c in contracts.items() for symbol in [c["rust_symbol"], *c["aliases"]]}, "missing contract symbol")
    return len(seen), len(contracts)


def run(root=ROOT):
    count, contracts = validate(*load(root))
    print(f"API_INVENTORY_OK: {count} source-authored entries; {contracts} mapped contracts; exact source bytes")
    return count, contracts


if __name__ == "__main__":
    run()
