"""Negative controls for the authored documentation verifier."""
import json
import tempfile
import tomllib
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_docs as d

RUST = "use riemann_encabulator::Error;\nfn main() -> Result<(), Error> { assert!(true); println!(\"ok\"); Ok(()) }"
F = d.FENCE
SUCCESSOR = (d.ROOT / "verification/epochs/production-selection.json").is_file()
if SUCCESSOR:
    from release_identity import MANIFEST, VERSION
    from replay_documentation_examples import blocks
    from replay_profile_packages import release_members, toml


def sample(ident="sample", output="ok"):
    return f"### Sample\n\n<!-- recipe: {ident} -->\n{F}rust\n{RUST}\n{F}\n\nExpected output:\n\n{F}text\n{output}\n{F}\n"


def legacy_onboarding():
    """Minimal 1.x acquisition examples for a checkout with 2.x instructions."""
    repo = "https://github.com/HMarcusWH/Riemann-Encabulator"
    pin = "4988a726410124a037d005a7b83b5af9e299c7a8"
    run = repo + "/actions/runs/46516158352"
    review = f"""{run}
{repo}/blob/{pin}/docs/RELEASE_CHECKLIST.md
{repo}/blob/{pin}/docs/INDEPENDENT_REVIEW.md"""
    return {
        "Cargo.toml": '[package]\nname = "riemann-encabulator"\nversion = "1.0.0-rc.1"\npublish = false\n',
        "README.md": f"""First acquisition of the repository/toolchain requires network access.
{F}sh
rustup toolchain install 1.100.1 --profile minimal
git clone {repo}.git
git -C Riemann-Encabulator checkout --detach {pin}
git -C Riemann-Encabulator rev-parse HEAD
cargo +1.100.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
{F}
{F}toml
riemann-encabulator = {{ path = "../Riemann-Encabulator", version = "=1.0.0-rc.1" }}
{F}
{F}sh
cargo +1.100.1 generate-lockfile --offline
cargo +1.100.1 run --offline --locked
{F}
## Release status and evidence
This is an unpublished release candidate and there is no stable release or registry installation yet.
{review}
""",
        "docs/GETTING_STARTED.md": f"""The initial lockfile generation and fetch require network access.
{F}sh
cargo +1.100.1 new encabulator-git-demo --edition 2021 --bin
cd encabulator-git-demo
{F}
{F}toml
riemann-encabulator = {{ git = "{repo}.git", rev = "{pin}", version = "=1.0.0-rc.1" }}
{F}
{F}sh
cargo +1.100.1 generate-lockfile
cargo +1.100.1 fetch --locked
cargo +1.100.1 run --offline --locked
{F}
There is no crates.io installation instruction until actual publication.
{run}
""",
        "docs/README.md": review,
    }


class DocsControls(unittest.TestCase):
    def test_recipe_format_and_output(self):
        r = d.parse_recipes(sample(), "sample.md")["sample"]
        self.assertEqual(d.record(r, "ok\n")["id"], "sample")
        with self.assertRaises(ValueError):
            d.record(r, "wrong\n")
        for text in (sample() + sample(), sample().replace(F + "text", F + "toml"),
                     sample().replace("Expected output:", "Output:"),
                     sample().replace("assert!(true); ", "")):
            with self.subTest(text=text), self.assertRaises(ValueError):
                d.parse_recipes(text, "sample.md")

    def test_recipe_main_signatures(self):
        # Hosted adapters can propagate allocation errors without pretending
        # that a host failure is a mathematical Error. The exception is exact.
        core = "fn main() -> Result<(), Error>"
        hosted = "fn main() -> Result<(), Box<dyn std::error::Error>>"
        hosted_ids = ("rational-matrix", "interpolate-and-check")
        self.assertEqual(d.HOSTED_RECIPE_IDS, frozenset(hosted_ids))
        for ident in hosted_ids:
            valid = sample(ident).replace(core, hosted)
            with self.subTest(ident=ident):
                recipe = d.parse_recipes(valid, "sample.md")[ident]
                self.assertEqual(d.record(recipe, "ok\n")["id"], ident)
                with self.assertRaises(ValueError):
                    d.record(recipe, "wrong\n")
            for bad in (sample(ident),
                        valid.replace(hosted, "fn main() -> Result<(), Box<dyn core::fmt::Debug>>"),
                        valid.replace(hosted, "// " + hosted),
                        valid.replace("assert!(true); ", "")):
                with self.subTest(ident=ident, bad=bad), self.assertRaisesRegex(
                        ValueError, "recipe is not a checked standalone program: " + ident):
                    d.parse_recipes(bad, "sample.md")

        for bad in (sample().replace(core, hosted),
                    sample().replace(core, "// " + core),
                    sample("first-calculation").replace(core, hosted)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.parse_recipes(bad, "sample.md")

    def test_package_list(self):
        expected = {"Cargo.toml", "README.md", "src/lib.rs"}
        valid = sorted(expected | {"Cargo.toml.orig", ".cargo_vcs_info.json"})
        self.assertEqual(d.check_package_list(valid, expected), valid)
        without_vcs = [p for p in valid if p != ".cargo_vcs_info.json"]
        self.assertEqual(d.check_package_list(without_vcs, expected), without_vcs)
        for actual in (valid + ["verification/internal.py"], valid + [valid[0]], [x for x in valid if x != "README.md"],
                       [x for x in valid if x != "Cargo.toml.orig"]):
            with self.assertRaises(ValueError):
                d.check_package_list(actual, expected)

    def test_windows_package_list(self):
        # Exercise the entire current package, not just a one-path example.
        tracked = d.inventory(d.ROOT)
        if SUCCESSOR:
            from production_scope import package_policy
            tree = SimpleNamespace(files=tracked, read=lambda name: d.regular(d.ROOT, name).read_bytes())
            package, expected = package_policy(tree)
            self.assertCountEqual(package["include"], d.INCLUDE | {"/CRATE.md"})
            self.assertTrue(d.ROOT_FILES | d.CONSUMER_DOCS <= expected)
        else:
            expected = d.package_paths(d.ROOT, tracked)
        canonical = sorted(expected | {"Cargo.toml.orig", ".cargo_vcs_info.json"})
        native = [p.replace("/", "\\") for p in canonical]
        self.assertEqual(d.check_package_list(native, expected, windows_listing=True), canonical)
        self.assertEqual(d.check_package_list(canonical, expected, windows_listing=True), canonical)
        with self.assertRaisesRegex(ValueError, "duplicate Cargo package path"):
            d.check_package_list(native + ["src/lib.rs"], expected, windows_listing=True)
        # Native listing spellings are not accepted as canonical archive/evidence paths.
        with self.assertRaises(ValueError):
            d.check_package_list(native, expected)
        with self.assertRaisesRegex(ValueError, "missing=.*src/lib.rs.*unexpected=.*src/Lib.rs"):
            d.check_package_list([p.replace("src\\lib.rs", "src\\Lib.rs") for p in native],
                                 expected, windows_listing=True)

    def test_unsafe_package_paths(self):
        expected = {"src/lib.rs"}
        for path in ("", ".", "..", "/src/lib.rs", "\\src\\lib.rs", "\\\\server\\share\\lib.rs",
                     "C:src\\lib.rs", "C:\\src\\lib.rs", "src\\lib.rs:stream",
                     "\\\\?\\C:\\src\\lib.rs", "../src/lib.rs", "src/../lib.rs",
                     "src\\..\\lib.rs", "src/./lib.rs", "src\\.\\lib.rs",
                     "src//lib.rs", "src\\\\lib.rs", "src/lib.rs/", "src/lib.rs.",
                     "src/lib.rs ", "src/lib.rs\n", "src/lib.rs\0"):
            for windows in (False, True):
                with self.subTest(path=path, windows=windows), self.assertRaisesRegex(
                        ValueError, "invalid package path|unsafe or noncanonical package path"):
                    d.check_package_list(["Cargo.toml.orig", path], expected, windows_listing=windows)

    def test_archive_member_paths(self):
        crate = "riemann-encabulator-1.0.0-rc.1"
        self.assertEqual(d.archive_member_path(crate, crate, directory=True), "")
        self.assertEqual(d.archive_member_path(crate + "/src/", crate, directory=True), "src")
        self.assertEqual(d.archive_member_path(crate + "/src/lib.rs", crate), "src/lib.rs")
        for path in (crate, crate + "/src\\lib.rs", crate + "/src//lib.rs", crate + "/src/./lib.rs",
                     crate + "/src/../lib.rs", crate + "/src/lib.rs:stream",
                     crate + "/src/lib.rs/", "/" + crate + "/src/lib.rs",
                     "other/src/lib.rs", crate + "-other/src/lib.rs", "C:/" + crate + "/src/lib.rs"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                d.archive_member_path(path, crate)
        with self.assertRaises(ValueError):
            d.archive_member_path(crate + "/src//", crate, directory=True)

    def test_review_navigation(self):
        tracked = d.inventory(d.ROOT)
        self.assertGreater(d.check_review_navigation(d.ROOT, tracked), 0)
        original = d.read
        for path, heading in (("docs/COMPLETE_QUALIFICATION.md", "## Consumer package and docs"),
                              ("docs/INDEPENDENT_REVIEW.md", "## Cold-start usability review")):
            def joined(root, name):
                text = original(root, name)
                return text.replace("\n\n" + heading, " " + heading, 1) if name == path else text
            with self.subTest(path=path), patch.object(d, "read", side_effect=joined), self.assertRaises(ValueError):
                d.check_review_navigation(d.ROOT, tracked)

    def test_local_link_and_anchor(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "page.md").write_text("# Heading\n\n[ok](other.md#some-heading)\n", encoding="utf-8")
            (root / "other.md").write_text("# Some heading\n", encoding="utf-8")
            paths = {"page.md", "other.md"}
            self.assertEqual(d.check_links(root, paths, {"page.md"}), 1)
            for href in ("other.md#missing", "absent.md", "../outside.md"):
                (root / "page.md").write_text(f"[bad]({href})\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    d.check_links(root, paths, {"page.md"})

    def test_live_index_negative_controls(self):
        # The documentation tables cover the inherited 1.x rows. Successor
        # fragments append rows, so use only the historical prefixes here.
        api = "docs/API.md"
        foundations = "docs/MATHEMATICAL_FOUNDATIONS.md"
        inputs = {path: d.read(d.ROOT, path) for path in (api, foundations)}
        for path, counts in (
            ("verification/api_inventory.json", {"items": 161}),
            ("verification/module_contracts.json", {"contracts": 63}),
            ("verification/theorem_map.json", {"sources": 31, "bindings": 63}),
        ):
            inputs[path] = d.read(d.ROOT, path)
            if SUCCESSOR:
                registry = json.loads(inputs[path])
                inputs[path] = json.dumps({key: registry[key][:n] for key, n in counts.items()})

        separator = d.TICK + " \u2014 " + d.TICK
        with patch.object(d, "read", side_effect=lambda root, name: inputs[name]):
            d.verify_indexes(d.ROOT)
            for path, old, new, error in (
                (api, "| " + d.code("function") + " |", "| " + d.code("missing") + " |", "public declaration index"),
                (foundations, separator, separator.encode("utf-8").decode("cp1252"), "foundations contract"),
                (foundations, "(primary)", "(consumer)", "foundations contract"),
                (foundations, d.RH_PIN + "/papers/2026-11-29", "0" * 40 + "/papers/2026-11-29",
                 "missing manuscript archive"),
            ):
                with self.subTest(path=path, old=old):
                    self.assertIn(old, inputs[path])
                    with patch.dict(inputs, {path: inputs[path].replace(old, new, 1)}), self.assertRaisesRegex(
                            ValueError, error):
                        d.verify_indexes(d.ROOT)

    def test_onboarding_controls(self):
        if SUCCESSOR:
            # The 1.x verifier must never accept the live successor as the
            # unpublished candidate. Exercise all its positive and negative
            # controls on the historical acquisition contract instead.
            with self.assertRaisesRegex(ValueError, "onboarding publication policy mismatch"):
                d.check_onboarding(d.ROOT)
            inputs = legacy_onboarding()
            self.enterContext(patch.object(d, "read", side_effect=lambda root, name: inputs[name]))
        d.check_onboarding(d.ROOT)
        original = d.read
        for path, old, new in (
            ("README.md", "checkout --detach " + d.ONBOARDING_PIN,
             "checkout --detach " + "0" * 40),
            ("docs/GETTING_STARTED.md", 'rev = "' + d.ONBOARDING_PIN + '"',
             'rev = "' + "0" * 40 + '"'),
            ("README.md", 'version = "=1.0.0-rc.1"', 'version = "=1.0.0"'),
            ("docs/GETTING_STARTED.md", 'version = "=1.0.0-rc.1"', 'version = "=1.0.0"'),
            ("README.md", "rustup toolchain install 1.100.1 --profile minimal\n", ""),
            ("README.md", "cargo +1.100.1 generate-lockfile --offline\n", ""),
            ("docs/GETTING_STARTED.md", "cargo +1.100.1 fetch --locked\n", ""),
            ("docs/GETTING_STARTED.md", "cargo +1.100.1 generate-lockfile\n",
             "cargo +1.100.1 generate-lockfile --offline\n"),
            ("README.md", "First acquisition of the repository/toolchain requires network access",
             "No network is needed"),
            ("docs/GETTING_STARTED.md", "The initial lockfile generation and fetch require network access",
             "The initial acquisition is offline"),
            ("README.md", "unpublished release candidate", "published release"),
            ("docs/GETTING_STARTED.md", "There is no crates.io installation instruction until actual publication.",
             "cargo add riemann-encabulator"),
            ("README.md", "## Release status and evidence",
             "cargo +1.100.1 install riemann-encabulator\n\n## Release status and evidence"),
            ("docs/README.md", "actions/runs/" + d.ONBOARDING_RUN, "actions/runs/0"),
            ("README.md", "/blob/" + d.ONBOARDING_PIN + "/docs/INDEPENDENT_REVIEW.md",
             "/blob/main/docs/INDEPENDENT_REVIEW.md"),
        ):
            def mutated(root, name):
                text = original(root, name)
                if name == path:
                    self.assertIn(old, text)
                    return text.replace(old, new, 1)
                return text
            with self.subTest(path=path, old=old), patch.object(d, "read", side_effect=mutated), self.assertRaises(ValueError):
                d.check_onboarding(d.ROOT)

    def test_real_recipe_inventory(self):
        found = d.recipes(d.ROOT)
        self.assertEqual(len(found), 18)
        self.assertEqual({ident for ident, recipe in found.items()
                          if "fn main() -> Result<(), Box<dyn std::error::Error>>" in recipe["source"]},
                         {"rational-matrix", "interpolate-and-check"})
        if SUCCESSOR:
            # The production loader checks the complete cookbook, including
            # all inherited recipes and every additional guide.
            from run_production_preview import recipes
            full = recipes(d.ROOT)
            self.assertEqual({name: full[name] for name in found}, found)
        else:
            d.check_cookbook(d.ROOT, found)
        original = d.read
        def missing(root, path):
            return original(root, path).replace("<!-- recipe: first-calculation -->", "<!-- removed -->") if path == "README.md" else original(root, path)
        with patch.object(d, "read", side_effect=missing), self.assertRaises(ValueError):
            d.recipes(d.ROOT)


@unittest.skipUnless(SUCCESSOR, "2.x consumer documentation")
class SuccessorDocs(unittest.TestCase):
    # Registry instructions, historical Git examples and checkout builds have separate pins.
    target = VERSION if SUCCESSOR else None
    release_tag = "v" + (target or "")
    historical = "2.0.0-alpha.1"
    historical_commit = "488b503371d1d573824d6c4b9493afd468dec7fa"
    getting = d.ROOT / "docs/GETTING_STARTED.md"
    readme = d.ROOT / "README.md"
    local = "## Install from a local checkout"
    pinned = "## Install from a pinned Git dependency"

    @classmethod
    def setUpClass(cls):
        cls.version, cls.members = release_members()
        cls.core = toml(d.ROOT / "Cargo.toml")["package"]

    def test_successor_inventory_and_historical_tables(self):
        version, paths = d.successor_package()
        self.assertEqual(version, self.target)
        self.assertIn("CRATE.md", paths)
        self.assertTrue(d.ROOT_FILES | d.CONSUMER_DOCS <= paths)
        d.validate_successor(version, paths)
        with self.assertRaisesRegex(ValueError, "authority inventory"):
            d.verify_indexes(d.ROOT)
        # A glob still matches after deleting one guide. Keep the inherited floor.
        with patch.object(d, "inventory", return_value=d.inventory() - {min(d.GUIDE_PATHS)}):
            with self.assertRaisesRegex(ValueError, "missing inherited"):
                d.successor_package()

    def test_cli_selects_only_recognized_package_identities(self):
        with patch.object(d, "read", return_value=legacy_onboarding()["Cargo.toml"]):
            self.assertIsNone(d.successor_package())
        with patch.object(d, "read", return_value='[package]\nname = "unsupported"'):
            with self.assertRaisesRegex(ValueError, "unknown package identity"):
                d.successor_package()

    def test_release_packages(self):
        status = d.read(d.ROOT, "docs/RELEASE_STATUS.md")
        for doc in (status, d.read(d.ROOT, "README.md")):
            self.assertIn(self.core["repository"] + "/releases/tag/v" + self.target, doc)
            self.assertIn(self.version, doc)
        expected = [(d.code(name), d.code(toml(path)["lib"]["name"])) for path, name, _ in self.members]
        released = json.loads(d.read(d.ROOT, MANIFEST))
        self.assertEqual(released["version"], self.target)
        names = [d.code(row["name"]) for row in released["packages"]]
        self.assertEqual(len(names), 12)
        for doc, column in (("docs/RELEASE_STATUS.md", 2), ("docs/API.md", 1)):
            with self.subTest(doc=doc):
                rows = [line.strip("| ").split(" | ") for line in d.read(d.ROOT, doc).splitlines()
                        if line.startswith("| `riemann-encabulator")]
                self.assertCountEqual([(row[0], row[column]) for row in rows], expected)
                # Both guides use release order, including all four additions since alpha.1.
                self.assertEqual([row[0] for row in rows], names)
                for row in rows:
                    self.assertNotIn("candidate only", " ".join(row).lower())

    def test_registry_readme_rejects_stale_instructions(self):
        from replay_profile_packages import check_registry_page
        status = d.read(d.ROOT, "docs/RELEASE_STATUS.md")
        api = d.read(d.ROOT, "docs/API.md")
        for manifest, name, _ in self.members:
            data = toml(manifest)
            page = manifest.with_name("CRATE.md").read_text(encoding="utf-8")
            url = f"https://crates.io/crates/{name}/{self.target}"
            with self.subTest(package=name):
                self.assertIn(f"]({url})", api)
                self.assertIn(f"]({url})", status)
                self.assertIn(f"]({url})", manifest.with_name("README.md").read_text(encoding="utf-8"))
                def check(body):
                    return check_registry_page(data["package"], data["lib"]["name"], body)

                check(page)
                for marker in ("=" + self.target, url, "https://docs.rs/"):
                    self.assertIn(marker, page)
                    with self.assertRaises(ValueError):
                        check(page.replace(marker, marker + "-wrong", 1))
                with self.assertRaises(ValueError):
                    check_registry_page(dict(data["package"], readme="README.md"), data["lib"]["name"], page)

    def test_package_runtimes_and_hosted_documentation(self):
        api = d.read(d.ROOT, "docs/API.md")
        rows = [line.strip("| ").split(" | ") for line in api.splitlines()
                if line.startswith("| `riemann-encabulator")]
        self.assertEqual(sum(embedded for _, _, embedded in self.members), 6)
        for (path, name, embedded), row in zip(self.members, rows, strict=True):
            with self.subTest(package=name):
                library = toml(path)["lib"]["name"]
                self.assertEqual(row[2], "`no_std`" if embedded else "Host")
                self.assertIn(f"https://docs.rs/{name}/{self.target}/{library}/", row[-1])
                self.assertIn("README.md", row[-1])

    def test_profile_navigation_uses_release_snapshot(self):
        from check_markdown_links import GUIDE_REVISION

        path = "docs/OPTIONAL_PROFILE_PACKAGES.md"
        for page in [self.readme, d.ROOT / "docs/README.md", *d.ROOT.glob("profiles/*/README.md")]:
            with self.subTest(page=page):
                body = page.read_text(encoding="utf-8")
                self.assertIn(f"/blob/{GUIDE_REVISION}/{path}", body)
                self.assertNotIn(f"/blob/main/{path}", body)

    def test_source_snapshot_keeps_follow_up_links_in_the_same_tree(self):
        # A registry page can reach the right file while its next link points
        # back to a revision predating the new walkthrough or checklist.
        import posixpath
        import re
        from check_markdown_links import GUIDE_REVISION, PinnedTree

        tree = PinnedTree(d.ROOT, GUIDE_REVISION)
        prefix = re.escape(self.core["repository"])
        pattern = re.compile(r"\]\(" + prefix + r"/(?:blob|tree)/" + GUIDE_REVISION
                             + r"/([^# )]+)(#[^)]*)?\)")
        seen = set()
        for name in sorted(d.inventory()):
            if not name.endswith(".md"):
                continue
            links = pattern.findall(d.read(d.ROOT, name))
            if links:
                snapshot = tree.read(name).decode("utf-8")
                for target, fragment in links:
                    with self.subTest(page=name, target=target, fragment=fragment):
                        local = posixpath.relpath(target, posixpath.dirname(name) or ".")
                        self.assertIn(f"]({local}{fragment})", snapshot)
                        self.assertIn(target, tree.files)
                        seen.add(target)
        self.assertTrue({MANIFEST, "docs/GETTING_STARTED.md", "docs/API.md"} <= seen)

    def test_registry_guides_install_the_candidate_version(self):
        # A valid path and heading can still install yesterday's verifier.
        from check_markdown_links import GUIDE_REVISION, PinnedTree

        snapshot = PinnedTree(d.ROOT, GUIDE_REVISION)
        prefix = f"{self.core['repository']}/blob/{GUIDE_REVISION}/"
        for manifest, name, _ in self.members:
            with self.subTest(package=name):
                relative = manifest.relative_to(d.ROOT)
                pinned = tomllib.loads(snapshot.read(relative.as_posix()).decode("utf-8"))
                self.assertEqual(pinned["package"]["version"], self.version)
                guide = ("docs/GETTING_STARTED.md" if name == self.core["name"]
                         else relative.with_name("README.md").as_posix())
                page = manifest.with_name("CRATE.md").read_text(encoding="utf-8")
                self.assertIn(f"[Guide]({prefix}{guide})", page)
                self.assertIn(f"https://crates.io/crates/{name}/{self.version}",
                              snapshot.read(guide).decode("utf-8"))
        companion = "docs/MATHEMATICAL_COMPANIONS.md"
        self.assertIn(f"{prefix}{companion}#build-your-own-rust-application",
                      d.read(d.ROOT, "companions/discovery/rust/README.md"))
        self.assertIn(f'riemann-encabulator-2-discovery@={self.version}',
                      snapshot.read(companion).decode("utf-8"))
        verifier = "companions/proof-verifier/README.md"
        self.assertIn(f"{prefix}{verifier}#reproduce-the-published-verifier",
                      d.read(d.ROOT, "companions/python-sdk/README.md"))
        self.assertIn(f'--version "={self.version}" {self.core["name"]}-proof-verifier',
                      snapshot.read(verifier).decode("utf-8"))

    def test_mcp_installation_commands_match_the_distribution(self):
        version = toml(d.ROOT / "pyproject.toml")["project"]["version"]
        guide = d.ROOT / "companions/mcp/README.md"
        wheel = f"riemann_encabulator_mcp-{version}-py3-none-any.whl"
        for language in ("sh", "powershell"):
            with self.subTest(language=language):
                commands = blocks(guide, language, "### Install the wheel")
                installs = [line for line in commands.splitlines() if "--wheel " in line]
                self.assertEqual(len(installs), 1)
                self.assertTrue(installs[0].endswith(wheel), installs)
                self.assertTrue(all(wheel in line for line in commands.splitlines() if ".whl" in line))
        self.assertIn(f"encabulator-full-linux-x86_64-{version}.zip", guide.read_text(encoding="utf-8"))

    def test_current_installation_guides(self):
        import re

        names = {name for _, name, _ in self.members}
        family = self.core["name"]
        label = self.version.split("-", 1)[1]
        for guide, required in (
            ("OPTIONAL_PROFILE_PACKAGES", names - {family + "-" + slug for slug in
                                                   ("discovery", "theorems", "accumulation")}),
            ("MATHEMATICAL_COMPANIONS", {family + "-" + slug for slug in
                                         ("discovery", "theorems", "accumulation")}),
            ("GETTING_STARTED", {family, family + "-analytic-core", family + "-proof-verifier"}),
            ("API", names), ("RELEASE_STATUS", names),
        ):
            with self.subTest(guide=guide):
                text = d.read(d.ROOT, f"docs/{guide}.md")
                links = re.findall(r"https://crates\.io/crates/(riemann-encabulator-2[\w-]*)([^)\s]*)", text)
                self.assertEqual(set(links), {(name, "/" + self.version) for name in required})
                for action in re.findall(r"\[((?:Install|Try|Use) [^\]]+)\]", text):
                    for version in re.findall(r"alpha\.\d+", action):
                        self.assertEqual(version, label)
                if guide in {"OPTIONAL_PROFILE_PACKAGES", "MATHEMATICAL_COMPANIONS"}:
                    self.assertEqual(set(re.findall(r"alpha\.\d+", text)), {label})

    def test_release_source_and_commands(self):
        integration = d.read(d.ROOT, "docs/END_TO_END.md")
        self.assertIn(f"git fetch origin tag {self.release_tag}\ngit checkout --detach {self.release_tag}", integration)
        self.assertIn(f"git clone --branch v{self.target} {self.core['repository']}.git",
                      blocks(self.readme, "sh", "## What the repository adds"))
        commands = blocks(self.getting, "sh", "## Install a command")
        for manifest, name, _ in self.members:
            for binary in toml(manifest).get("bin", []):
                self.assertIn(f'install --locked --version "={self.target}" {name}', commands)
                self.assertIn("\n" + binary["name"] + " ", commands)

    def test_guide_routes_and_benchmark_links(self):
        index = d.read(d.ROOT, "docs/README.md")
        # P24 checks the exact bytes of local mathematical sources, including
        # two cookbook guides. Give them incoming links without editing the source.
        from production_scope import REPOSITORY, git_blob

        sources = json.loads(d.read(d.ROOT, "verification/theorem_map.json"))["sources"]
        pinned = set()
        for source in sources:
            name = source["path"]
            if source["repo"] == REPOSITORY and name.endswith(".md"):
                with self.subTest(source=source["id"], path=name):
                    self.assertEqual(git_blob((d.ROOT / name).read_bytes()), source["blob_sha1"])
                pinned.add(name)
        for path in (d.ROOT / "docs/guide").glob("*.md"):
            self.assertIn(f"](guide/{path.name})", index)
            if path.relative_to(d.ROOT).as_posix() not in pinned:
                self.assertIn("](../README.md#learn-by-task)", path.read_text(encoding="utf-8"))
        for section in ("rust-benchmarks", "research-benchmarks"):
            target = f"PERFORMANCE.md#{section}"
            self.assertIn(target, index)
            self.assertIn("docs/" + target, d.read(d.ROOT, "README.md"))

    def test_companion_registry_examples(self):
        for manifest, name, _ in self.members:
            if manifest.parent != d.ROOT and manifest.parent.name != "proof-verifier":
                with self.subTest(package=name):
                    readme = manifest.with_name("README.md")
                    self.assertEqual(tomllib.loads(blocks(readme, "toml")), {name: "=" + self.target})
                    self.assertIn("fn main()", blocks(readme, "rust"))

    def test_verifier_installation(self):
        verifier = d.ROOT / "companions/proof-verifier/README.md"
        current = blocks(verifier, "sh", "## Install the verifier")
        self.assertIn("cargo +1.100.1 install --locked --path companions/proof-verifier", current)
        self.assertNotIn("--version", current)
        replay = blocks(verifier, "sh", "### Reproduce the published verifier")
        self.assertIn(f'--locked --version "={self.target}" riemann-encabulator-2-proof-verifier', replay)
        self.assertIn(f'riemann-encabulator-2-proof-verifier = "={self.target}"',
                      verifier.read_text(encoding="utf-8"))

    def test_registry_and_source_dependencies(self):
        name = self.core["name"]
        published = "=" + self.target
        self.assertEqual(tomllib.loads(blocks(self.readme, "toml", "## Quick start")), {name: published})
        registry = tomllib.loads(blocks(self.getting, "toml", "## Install from crates.io"))
        self.assertEqual(registry, {name: published})
        earlier = "## Working with earlier releases"
        aliases = tomllib.loads(blocks(self.getting, "toml", earlier))["dependencies"]
        self.assertEqual(aliases["encabulator_v1"], {"package": "riemann-encabulator", "version": "=1.0.0-rc.1"})
        history = self.getting.read_text(encoding="utf-8").split(earlier, 1)[1]
        self.assertIn(f'rev = "{self.historical_commit}"', history)
        self.assertIn(f'version = "={self.historical}"', history)
        self.assertEqual(aliases["encabulator_v2"], {"package": name, "version": published})
        self.assertEqual(tomllib.loads(blocks(self.getting, "toml", self.local)), {
            name: {"path": "../Riemann-Encabulator-2", "version": "=" + self.version},
        })
        self.assertEqual(tomllib.loads(blocks(self.getting, "toml", self.pinned)), {
            name: {"git": self.core["repository"] + ".git", "tag": self.release_tag,
                   "version": "=" + self.version},
        })

    def test_acquisition_before_offline_runs(self):
        # A warm CI cache would otherwise hide a missing toolchain, fetch or lockfile step.
        install = "rustup toolchain install 1.100.1 --profile minimal"
        lock = "cargo +1.100.1 generate-lockfile"
        fetch = "cargo +1.100.1 fetch --locked"
        run = "cargo +1.100.1 run --offline --locked"
        for path, heading, steps in (
            (self.readme, None, [install, lock, fetch, run]),
            (self.getting, self.local, [install, "git clone --branch main " + self.core["repository"] + ".git",
                                       "git -C Riemann-Encabulator-2 fetch origin tag " + self.release_tag,
                                       "git -C Riemann-Encabulator-2 checkout --detach " + self.release_tag,
                                       "git -C Riemann-Encabulator-2 rev-parse HEAD 'HEAD^{tree}'",
                                       lock + " --offline", run]),
            (self.getting, self.pinned, [lock, fetch, run]),
        ):
            with self.subTest(path=path, heading=heading):
                script = blocks(path, "sh", heading)
                self.assertNotRegex(script, r"refs/pull/|FETCH_HEAD")
                lines = iter(script.splitlines())
                for step in steps:
                    self.assertIn(step, lines, f"missing or out of order: {step}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
