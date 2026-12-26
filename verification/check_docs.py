"""Offline documentation inventory, proof-link and executable recipe checks.

This verifies the authored navigation/recipe contract, not every Markdown
rendering engine, mathematical theorem, compiler, or external review.
"""
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tomllib
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PIN = "5715232642c58e092aec90460bb92dbabf36b60d"
REPO = "HMarcusWH/Riemann-Encabulator"
RH_PIN = "24895bed922d8a24ed8937c1cac56547260d4ddf"
# Historical documentation-complete baseline, not this file's own commit.
ONBOARDING_PIN = "4988a726410124a037d005a7b83b5af9e299c7a8"
ONBOARDING_RUN = "46516158352"
GUIDES = (
    "01-arithmetic-and-intervals.md", "02-matrices.md", "03-gram-and-energy.md",
    "04-certificates.md", "05-polynomials-and-basis.md", "06-blocks-and-schur.md",
    "07-finite-trees.md", "08-errors-and-resources.md",
)
GUIDE_PATHS = {"docs/guide/" + p for p in GUIDES}
CONSUMER_DOCS = {"docs/" + p + ".md" for p in (
    "README", "GETTING_STARTED", "COOKBOOK", "API", "SPEC", "NUMERICS",
    "LIMITATIONS", "PROVENANCE", "PERFORMANCE", "MATHEMATICAL_FOUNDATIONS",
    "DEFERRED_OPERATIONS",
)} | GUIDE_PATHS | {"README.md", "CHANGELOG.md"}
REVIEW_DOCS = {"docs/COMPLETE_QUALIFICATION.md", "docs/INDEPENDENT_REVIEW.md",
               "docs/RELEASE_CHECKLIST.md", "docs/RELEASE_QUALIFICATION.md",
               "docs/FOUNDATION_QUALIFICATION.md", "docs/ARCHITECTURE.md"}
ROOT_FILES = {"Cargo.toml", "Cargo.lock", "README.md", "LICENSE", "NOTICE",
              "CITATION.cff", "CHANGELOG.md", "rust-toolchain.toml"}
INCLUDE = {"/" + p for p in ROOT_FILES | (CONSUMER_DOCS - GUIDE_PATHS)} | {
    "/src/**", "/examples/**", "/tests/**", "/docs/guide/**"}
RECIPE_FILES = {
    "README.md": ("first-calculation",),
    "docs/guide/" + GUIDES[0]: ("checked-integers", "rational-representation", "closed-intervals"),
    "docs/guide/" + GUIDES[1]: ("integer-matrix", "rational-matrix"),
    "docs/guide/" + GUIDES[2]: ("weighted-gram", "finite-energy"),
    "docs/guide/" + GUIDES[3]: ("integer-certificate", "rational-certificate", "nonpositive-witnesses"),
    "docs/guide/" + GUIDES[4]: ("polynomial-arithmetic", "interpolate-and-check", "coordinate-metric"),
    "docs/guide/" + GUIDES[5]: ("block-copy", "schur-identities"),
    "docs/guide/" + GUIDES[6]: ("finite-tree",),
    "docs/guide/" + GUIDES[7]: ("error-and-workspace",),
}
# Only these hosted adapters distinguish fallible application allocation from
# library errors via a boxed host error. All other recipes retain the core type.
HOSTED_RECIPE_IDS = frozenset({"rational-matrix", "interpolate-and-check"})

# Declaration starts located at the original, immutable extraction pin.
LEAN_LINES = {
    "src:FINITE-POSDEF-SHIFT": 106, "src:FINITE-QUAD": 41, "src:FINITE-NORM": 47,
    "src:WEIGHTED-CROSS": 12, "src:WEIGHTED-ENERGY": 10, "src:WEIGHTED-MINORS": 28,
    "src:WEIGHTED-SIGNED-ENERGY": 18, "src:WEIGHTED-DET-NONNEG": 48,
    "src:SIGNED-SELECTOR": 28, "src:CODIM-COMPLETION": 193,
    "src:LOCAL-QUOTIENT": 249, "src:BOUNDARY-PROJECTION": 263,
    "src:MOMENT-METRIC": 189, "src:KERNEL-SAFE": 65, "src:STOPPING-COVER": 84,
    "src:OBS-TREE-NODE": 63, "src:OBS-TREE-VALUE": 68, "src:OBS-TREE-COVER": 74,
    "src:OBS-TREE-HIGH": 79, "src:STOPPING-HIGH": 91, "src:STOPPING-NO-COVER": 98,
}
NEW_PAPERS = {
    "XXX": ("0.3.1", "Paper_XXX_Literal_Prime_Ramp_Normalization_Positive_Energy_Localization_v0_3_1_PROOFREAD.pdf", "6a868f326ed4fbdd80412ac0c91b05a00cc84f49"),
    "XXXI": ("0.3.1", "Paper_XXXI_Both_Parity_Power_Comparison_Cofinal_Moment_Slice_Closure_v0_3_1_PROOFREAD.pdf", "5c47431e964e5013f16786674ea82cb2ccce270d"),
    "XXXII": ("0.3.1", "Paper_XXXII_Principal_Character_Arithmetic_Supply_Terminal_Composition_v0_3_1_PROOFREAD_CANDIDATE.pdf", "e967744e3e584a830afe46c6b966bba89e857e36"),
    "XXXIII": ("0.2.1", "Paper_XXXIII_Compact_Arithmetic_and_Native_Terminal_Closure_v0_2_1_PROOFREAD_CANDIDATE.pdf", "3a00aaca006709aaa3400e8c51310d1a6824000b"),
    "XXXIV": ("1.0.1", "Paper_XXXIV_Fixed_Twist_Positive_Energy_Zero_Confinement_v1_0_1_PROOFREAD.pdf", "0e421191eaf4459e258aa98ba44b89db98d65a4d"),
    "XXXV": ("1.0.1", "Paper_XXXV_Compact_Weil_Tests_Weighted_Literal_Rate_Transfer_v1_0_1_PROOFREAD.pdf", "5b6d10cc0f63391bb5043582f90b11908b7bbd75"),
}
FENCE = "\x60" * 3
TICK = "\x60"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def regular(root, name):
    p = root / name
    require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()),
            "unsafe or missing documentation input: " + name)
    return p


def read(root, name):
    return regular(root, name).read_text(encoding="utf-8")


def inventory(root=ROOT):
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    return {p.decode("utf-8") for p in raw.split(b"\0") if p}


def package_paths(root, tracked):
    require(ROOT_FILES | CONSUMER_DOCS <= tracked, "missing consumer package path")
    require({p for p in tracked if p.startswith("docs/guide/")} == GUIDE_PATHS, "unexpected guide inventory")
    manifest = tomllib.loads(read(root, "Cargo.toml"))["package"]
    include = manifest["include"]
    require(isinstance(include, list) and len(include) == len(INCLUDE) and set(include) == INCLUDE,
            "consumer Cargo include policy mismatch")
    require("exclude" not in manifest and manifest["publish"] is False, "package/release policy mismatch")
    return ROOT_FILES | CONSUMER_DOCS | {p for p in tracked if p.startswith(("src/", "tests/", "examples/"))}


def canonical_package_path(name, *, windows_listing=False):
    """Portable relative file name; normalize only the native Cargo listing."""
    require(isinstance(name, str) and bool(name), "invalid package path")
    path = name.replace("\\", "/") if windows_listing else name
    # The reviewed package uses portable ASCII file names. Reject rather than
    # resolve traversal, roots, drives, ADS, empty components or path aliases.
    require(re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", path) is not None
            and all(part not in (".", "..") and not part.endswith(".")
                    for part in path.split("/")), "unsafe or noncanonical package path: " + repr(name))
    return path


def check_package_list(listed, expected, *, windows_listing=False):
    # Cargo adds the original manifest and optional VCS metadata. Cargo.lock
    # is already part of our intended tracked package inventory.
    rows = [canonical_package_path(name, windows_listing=windows_listing) for name in listed]
    actual = set(rows)
    require(len(rows) == len(actual), "duplicate Cargo package path after normalization")
    required = set(expected) | {"Cargo.toml.orig"}
    allowed = required | {".cargo_vcs_info.json"}
    missing, unexpected = required - actual, actual - allowed
    require(not missing and not unexpected,
            "package inventory mismatch: missing=" + repr(sorted(missing)) +
            "; unexpected=" + repr(sorted(unexpected)))
    return sorted(actual)


def archive_member_path(name, crate_name, *, directory=False):
    """Archive/evidence paths must already be canonical POSIX paths."""
    if directory and name.endswith("/"):
        name = name[:-1]
    path = canonical_package_path(name)
    if path == crate_name and directory:
        return ""
    prefix = crate_name + "/"
    require(path.startswith(prefix), "unexpected archive root: " + repr(name))
    return path[len(prefix):]


def strip_fences(text):
    return re.sub(r"^" + FENCE + r"[^\n]*\n[\s\S]*?^" + FENCE + r"[ \t]*$", "", text, flags=re.MULTILINE)


def heading_slug(heading):
    heading = re.sub(r"<[^>]*>", "", heading.strip())
    heading = re.sub(r"[^\w\s-]", "", heading.lower(), flags=re.UNICODE)
    return re.sub(r"\s", "-", heading)


def anchors(text):
    found = set()
    for line in strip_fences(text).splitlines():
        match = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if match:
            base = heading_slug(match[1])
            slug = base
            i = 1
            while slug in found:
                slug = f"{base}-{i}"
                i += 1
            found.add(slug)
    return found


def target_path(source, path):
    return posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(path))) if path else source


def check_links(root, paths, docs=CONSUMER_DOCS):
    count = 0
    for name in sorted(docs):
        text = strip_fences(read(root, name))
        for raw in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", text):
            u = urlsplit(raw.strip())
            if u.scheme or u.netloc:
                continue
            require(not u.query, "unsupported local link query: " + raw)
            p = target_path(name, u.path)
            require(not p.startswith(("/", "../")) and p != "..", "documentation link escapes package")
            require(p in paths or any(f.startswith(p.rstrip("/") + "/") for f in paths),
                    f"missing packaged documentation link: {name} -> {raw}")
            if p in paths:
                regular(root, p)
            if u.fragment:
                if p.endswith(".md"):
                    require(unquote(u.fragment) in anchors(read(root, p)),
                            f"missing heading anchor: {name} -> {raw}")
                else:
                    require(p.endswith(".rs") and re.fullmatch(r"L[1-9]\d*", u.fragment)
                            and int(u.fragment[1:]) <= len(read(root, p).splitlines()),
                            "unsupported local source fragment: " + raw)
            count += 1
    return count


def check_review_navigation(root, tracked):
    require(REVIEW_DOCS <= tracked, "missing release-review documents")
    for path, anchor in (("docs/COMPLETE_QUALIFICATION.md", "consumer-package-and-docs"),
                         ("docs/INDEPENDENT_REVIEW.md", "cold-start-usability-review")):
        require(anchor in anchors(read(root, path)), "missing release-review heading: " + path + "#" + anchor)
    return check_links(root, tracked, docs=REVIEW_DOCS)


def parse_recipes(text, path):
    pattern = (r"^<!-- recipe: ([a-z][a-z0-9-]*) -->\n" + FENCE + r"rust\n([\s\S]*?)\n"
               + FENCE + r"\n\nExpected output:\n\n" + FENCE + r"text\n([\s\S]*?)\n" + FENCE + r"(?=\n|$)")
    matches = list(re.finditer(pattern, text, flags=re.MULTILINE))
    require(len(matches) == len(re.findall(r"<!--\s*recipe:", text)), "malformed recipe: " + path)
    result = {}
    for match in matches:
        ident, code, output = match.groups()
        require(ident not in result and FENCE not in code and FENCE not in output
                and "<!-- recipe:" not in code and "<!-- recipe:" not in output, "duplicate or nested recipe")
        error_type = "Box<dyn std::error::Error>" if ident in HOSTED_RECIPE_IDS else "Error"
        signature = "fn main() -> Result<(), " + error_type + ">"
        require(re.search(r"^" + re.escape(signature) + r"\s*\{", code, flags=re.MULTILINE) is not None
                and "assert" in code and output.strip(), "recipe is not a checked standalone program: " + ident)
        headings = re.findall(r"^### (.+)$", text[:match.start()], flags=re.MULTILINE)
        require(bool(headings), "recipe heading absent: " + ident)
        result[ident] = {"id": ident, "path": path, "anchor": heading_slug(headings[-1]),
                         "source": code + "\n", "expected": output + "\n"}
    return result


def recipes(root=ROOT):
    result = {}
    for path in sorted(CONSUMER_DOCS):
        found = parse_recipes(read(root, path), path)
        require(tuple(found) == RECIPE_FILES.get(path, ()), "recipe coverage changed: " + path)
        require(not (set(result) & set(found)), "duplicate recipe id")
        result.update(found)
    require(len(result) == 18, "recipe count mismatch")
    return result


def record(recipe, stdout):
    require(stdout == recipe["expected"], "recipe stdout mismatch: " + recipe["id"])
    return {"id": recipe["id"], "path": recipe["path"], "source_sha256": sha(recipe["source"].encode()),
            "stdout_sha256": sha(stdout.encode())}


def recipe_records(root=ROOT):
    return [record(r, r["expected"]) for _, r in sorted(recipes(root).items())]


def check_cookbook(root, found):
    text = read(root, "docs/COOKBOOK.md")
    rows = re.findall(r"^\| \[[^\]\n]+\]\(([^)\n]+)\) \| " + TICK
                      + r"([a-z][a-z0-9-]*)" + TICK + r" \|$", text, flags=re.MULTILINE)
    require(len(rows) == len(found) and {ident for _, ident in rows} == set(found),
            "cookbook recipe inventory mismatch")
    for href, ident in rows:
        u = urlsplit(href)
        r = found[ident]
        require(not u.scheme and not u.netloc and target_path("docs/COOKBOOK.md", u.path) == r["path"]
                and u.fragment == r["anchor"], "wrong cookbook target: " + ident)


def code(value):
    return TICK + esc(value) + TICK


def esc(value):
    return str(value).replace("|", r"\|").replace("\r\n", " ").replace("\n", " ")


def pinned(path):
    return f"https://github.com/{REPO}/blob/{PIN}/{path}"


def source_link(source):
    line = LEAN_LINES.get(source["id"])
    return (f"https://github.com/{source['repo']}/blob/{source['commit']}/{source['path']}"
            + (f"#L{line}" if line else ""))


def verify_indexes(root, *, inherited_prefix=False):
    api = json.loads(read(root, "verification/api_inventory.json"))["items"]
    registry = json.loads(read(root, "verification/module_contracts.json"))["contracts"]
    mapping = json.loads(read(root, "verification/theorem_map.json"))
    if inherited_prefix:
        # Only the historical tables in API.md and MATHEMATICAL_FOUNDATIONS.md
        # use these prefixes. Validate the full successor registries separately.
        api, registry = api[:161], registry[:63]
        mapping = {"sources": mapping["sources"][:31], "bindings": mapping["bindings"][:63]}
    sources = {s["id"]: s for s in mapping["sources"]}
    bindings = {b["contract_id"]: b for b in mapping["bindings"]}
    require(len(api) == 161 and len(registry) == len(bindings) == 63 and len(sources) == 31,
            "documentation authority inventory mismatch")
    require({s["id"] for s in sources.values() if s["declaration"]} == set(LEAN_LINES), "Lean location inventory mismatch")
    api_text = read(root, "docs/API.md")
    chunks = api_text.split("<!-- api-index: begin -->\n")
    require(len(chunks) == 2, "missing/duplicated API section")
    chunks = chunks[1].split("\n<!-- api-index: end -->")
    require(len(chunks) == 2, "missing/duplicated API end")
    want = ["| Kind | Public symbol | Contract | Source |", "| --- | --- | --- | --- |"]
    want += [f"| {code(a['kind'])} | {code(a['symbol'])} | {code(a['contract_id'] or 'module-export')} | [{a['path']}](../{a['path']}) |" for a in api]
    require(chunks[0].splitlines() == want, "public declaration index differs from authored inventory")
    doc = read(root, "docs/MATHEMATICAL_FOUNDATIONS.md")
    actual_contracts = [l for l in doc.splitlines() if l.startswith("| " + TICK + "ctr:")]
    expected_contracts = []
    for c in registry:
        b = bindings[c["id"]]
        refs = "; ".join(f"[{esc(a['source_id'][4:])}]({source_link(sources[a['source_id']])}) ({a['role']})"
                         for a in b["anchors"]) or "No registered anchor"
        cases = ", ".join(code(r["id"]) for r in c["reference_cases"])
        expected_contracts.append(f"| {code(c['id'])} — {code(c['rust_symbol'].removeprefix('riemann_encabulator::'))} | {b['relation']} | [{esc(c['spec_locator'])}]({pinned(c['spec_path'])}) | {refs} | {cases} |")
    require(len(actual_contracts) == len(set(actual_contracts)) == 63
            and set(actual_contracts) == set(expected_contracts), "foundations contract/source-role/case index mismatch")
    actual_sources = [l for l in doc.splitlines() if l.startswith("| " + TICK + "src:")]
    expected_sources = []
    for s in sources.values():
        loc = code(s["declaration"]) if s["declaration"] else esc(s["locator"])
        line = f":L{LEAN_LINES[s['id']]}" if s["id"] in LEAN_LINES else ""
        expected_sources.append(f"| {code(s['id'])} | {loc} | [{esc(s['path'].split('/')[-1])}{line}]({source_link(s)}) | {code(s['blob_sha1'])} |")
    require(len(actual_sources) == len(set(actual_sources)) == 31
            and set(actual_sources) == set(expected_sources), "pinned source catalogue mismatch")
    for date in ("2026-11-21", "2026-11-26", "2026-11-29"):
        require(f"https://github.com/HMarcusWH/zeta-23-lean/tree/{RH_PIN}/papers/{date}" in doc,
                "missing manuscript archive: " + date)
    for paper, (version, name, blob) in NEW_PAPERS.items():
        rows = [l for l in doc.splitlines() if l.startswith(f"| {paper} | {version} | ")]
        require(len(rows) == 1 and f"https://github.com/HMarcusWH/zeta-23-lean/blob/{RH_PIN}/papers/2026-11-29/{name}" in rows[0]
                and code(blob) in rows[0], "revised manuscript index mismatch: " + paper)


def check_onboarding(root=ROOT):
    """Check the documented acquisition contract offline, not remote authenticity."""
    package = tomllib.loads(read(root, "Cargo.toml"))["package"]
    require(package["name"] == "riemann-encabulator" and package["publish"] is False,
            "onboarding publication policy mismatch")
    version = "=" + package["version"]
    base_url = "https://github.com/" + REPO
    readme = read(root, "README.md")
    getting = read(root, "docs/GETTING_STARTED.md")
    home = read(root, "docs/README.md")

    def blocks(doc, language):
        return re.findall(r"^" + FENCE + language + r"\n([\s\S]*?)\n" + FENCE + r"$",
                          doc, flags=re.MULTILINE)

    def dependencies(doc):
        return [tomllib.loads(block) for block in blocks(doc, "toml")]

    require(dependencies(readme) == [{"riemann-encabulator": {
                "path": "../Riemann-Encabulator", "version": version}}],
            "onboarding local dependency or version mismatch")
    require(dependencies(getting) == [{"riemann-encabulator": {
                "git": base_url + ".git", "rev": ONBOARDING_PIN, "version": version}}],
            "onboarding Git dependency pin or version mismatch")
    checkout = ("rustup toolchain install 1.100.1 --profile minimal\n"
                "git clone " + base_url + ".git\n"
                "git -C Riemann-Encabulator checkout --detach " + ONBOARDING_PIN + "\n"
                "git -C Riemann-Encabulator rev-parse HEAD\n"
                "cargo +1.100.1 new encabulator-demo --edition 2021 --bin\n"
                "cd encabulator-demo")
    require(checkout in blocks(readme, "sh"), "onboarding checkout pin or acquisition steps mismatch")
    require(re.findall(r"^git -C Riemann-Encabulator checkout --detach (\S+)$",
                       readme, flags=re.MULTILINE) == [ONBOARDING_PIN],
            "onboarding ambiguous checkout pin")
    require("cargo +1.100.1 generate-lockfile --offline\n"
            "cargo +1.100.1 run --offline --locked" in blocks(readme, "sh"),
            "onboarding local offline lock/run steps missing")
    require("cargo +1.100.1 new encabulator-git-demo --edition 2021 --bin\n"
            "cd encabulator-git-demo" in blocks(getting, "sh"),
            "onboarding Git consumer creation steps missing")
    require("cargo +1.100.1 generate-lockfile\n"
            "cargo +1.100.1 fetch --locked\n"
            "cargo +1.100.1 run --offline --locked" in blocks(getting, "sh"),
            "onboarding Git online fetch/offline run steps missing")
    require("First acquisition of the repository/toolchain requires network access" in readme
            and "The initial lockfile generation and fetch require network access" in getting,
            "onboarding network prerequisite missing")
    require("unpublished release candidate" in readme
            and "there is no stable release or registry installation yet" in readme
            and "There is no crates.io installation instruction until actual publication." in getting,
            "onboarding release status mismatch")
    for doc in (readme, getting, home):
        require(not re.search(r"^\s*cargo(?:\s+\+\S+)?\s+(?:add|install|publish)\b",
                              doc, flags=re.MULTILINE),
                "onboarding premature registry or publication command")
        require(base_url + "/actions/runs/" + ONBOARDING_RUN in doc,
                "onboarding qualification link missing")
    for doc in (readme, home):
        for path in ("docs/RELEASE_CHECKLIST.md", "docs/INDEPENDENT_REVIEW.md"):
            require(base_url + "/blob/" + ONBOARDING_PIN + "/" + path in doc,
                    "onboarding review navigation missing")


def validate(root=ROOT):
    tracked = inventory(root)
    paths = package_paths(root, tracked)
    count = check_links(root, paths)
    review_count = check_review_navigation(root, tracked)
    print(f"REVIEW_LINKS_OK: {review_count} local release-review links")
    check_cookbook(root, recipes(root))
    verify_indexes(root)
    check_onboarding(root)
    require("1.0.0-rc.1" in read(root, "README.md") and "unpublished" in read(root, "README.md").lower()
            and "version: 1.0.0-rc.1" in read(root, "CITATION.cff"), "stale consumer release identity")
    print(f"DOCS_OK: {len(recipes(root))} recipes; 161 public entries; 63 contracts; 31 sources; {count} local package links")


def successor_package(root=ROOT):
    """Return the reviewed 2.x core inputs, or None for the separate 1.x checks."""
    from production_scope import CORE_PACKAGE, LEGACY_PACKAGE

    package = tomllib.loads(read(root, "Cargo.toml"))["package"]
    if package["name"] == LEGACY_PACKAGE:
        return None
    require(package["name"] == CORE_PACKAGE, "unknown package identity")
    from check_markdown_links import core_package_paths
    from replay_profile_packages import check_consumer_pins

    version = package["version"]
    require(version.startswith("2."), "expected a 2.x core")
    check_consumer_pins(version, root)
    tracked = inventory(root)
    paths = core_package_paths(root, tracked)
    require(set(package["include"]) == INCLUDE | {"/CRATE.md"}, "successor Cargo include policy mismatch")
    require(ROOT_FILES | CONSUMER_DOCS | {"CRATE.md"} <= paths, "missing inherited core package path")
    require(all(p.endswith(".md") for p in paths if p.startswith("docs/guide/")), "unexpected guide input")
    return version, paths


def validate_successor(version, paths):
    """Check the current checkout without treating its guides as the frozen 1.x set."""
    import check_api
    from replay_profile_packages import release_members
    from run_production_preview import recipes as production_recipes

    release, members = release_members()
    require(version == release, "documentation release version mismatch")
    found = production_recipes(ROOT)
    require(all(found.get(k) == v for k, v in recipes(ROOT).items()), "missing inherited recipe")
    require({p for p in paths if p.startswith("docs/guide/")} <= {r["path"] for r in found.values()},
            "packaged guide missing a checked recipe")
    count = check_links(ROOT, paths, docs={p for p in paths if p.endswith(".md")})
    review_count = check_review_navigation(ROOT, inventory())
    scope = json.loads(read(ROOT, "verification/release_scope.json"))
    for path in ("verification/api_inventory.json", "verification/module_contracts.json",
                 "verification/theorem_map.json"):
        require(check_api.blob_sha(regular(ROOT, path).read_bytes()) == scope["frozen_files"][path],
                "release scope registry mismatch: " + path)
    api, contracts, sources = check_api.load(ROOT)
    entries, implemented = check_api.validate(api, contracts, sources, production=True)
    require(sorted(c["id"] for c in contracts["contracts"]) == scope["selected_contracts"],
            "release contract selection changed")
    mapping = json.loads(read(ROOT, "verification/theorem_map.json"))
    pins = {s["id"]: {"blob_sha1": s["blob_sha1"], "path": s["path"]} for s in mapping["sources"]}
    require(pins == scope["source_pins"] and len(pins) == len(mapping["sources"]), "source pins changed")
    verify_indexes(ROOT, inherited_prefix=True)
    print(f"REVIEW_LINKS_OK: {review_count} local release-review links")
    print(f"DOCS_OK: {version}, {len(members)} packages, {len(found)} recipes, {entries} public entries, "
          f"{implemented} contracts, {len(pins)} sources, {count} local package links")


def cargo_executables(root, env, args, kind, expected_sources):
    """Build selected targets and match their executables to exact source paths."""
    if not expected_sources:
        return {}
    result = subprocess.run(
        ["cargo", "+1.100.1", *args, "--message-format=json"], cwd=root, env=env,
        capture_output=True, text=True, encoding="utf-8")
    require(result.returncode == 0, f"Cargo target build failed:\n{result.stdout}\n{result.stderr}")
    expected = {name: (root / source).resolve() for name, source in expected_sources.items()}
    executables = {}
    for line in result.stdout.splitlines():
        message = json.loads(line)
        if message.get("reason") != "compiler-artifact" or not message.get("executable"):
            continue
        target = message["target"]
        name = target["name"]
        if kind not in target["kind"] or name not in expected:
            continue
        require(Path(target["src_path"]).resolve() == expected[name],
                f"Cargo executable source mismatch for {name}")
        exe = Path(message["executable"])
        require(exe.is_absolute() and exe.is_file() and name not in executables,
                f"invalid Cargo executable for {name}")
        executables[name] = exe
    require(executables.keys() == expected.keys(), "incomplete Cargo executable inventory")
    return executables


def run_recipes(library, consumer, env, profile, *, recipe_loader=recipes):
    require(profile in ("debug", "release"), "unknown documentation profile")
    # Read the distributed documentation bytes from the actual staged crate.
    # Each complete program is compiled as a separate consumer binary.
    result = []
    bin_dir = consumer / "src/bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    found = recipe_loader(library)
    sources = {}
    for ident, r in sorted(found.items()):
        target = "doc_" + ident.replace("-", "_")
        require(target not in sources, "duplicate recipe binary")
        source = bin_dir / (target + ".rs")
        source.write_text(r["source"], encoding="utf-8", newline="\n")
        sources[target] = source.relative_to(consumer)
    flags = ["--release"] if profile == "release" else []
    selection = [arg for target in sources for arg in ("--bin", target)]
    executables = cargo_executables(consumer, env, ["build", "--offline", "--locked", *flags,
                                                   *selection], "bin", sources)
    for ident, r in sorted(found.items()):
        target = "doc_" + ident.replace("-", "_")
        p = subprocess.run([str(executables[target])], cwd=consumer, env=env,
                           capture_output=True, text=True, encoding="utf-8")
        require(p.returncode == 0, f"recipe failed: {ident} ({profile})\n{p.stdout}\n{p.stderr}")
        result.append(record(r, p.stdout))
        print(f"DOC_RECIPE_OK: {ident} ({profile})")
    require(result == [record(r, r["expected"]) for _, r in sorted(found.items())],
            "incomplete documentation execution")
    return result


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "verification"))
    current = successor_package()
    if current is None:
        validate()
    else:
        validate_successor(*current)
