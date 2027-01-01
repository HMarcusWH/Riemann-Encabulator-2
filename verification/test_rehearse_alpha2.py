"""Negative controls for release order, normalized locks and raw package content."""

from copy import deepcopy
from pathlib import Path
import hashlib
import json
import re
from tempfile import TemporaryDirectory
import unittest
from release_identity import AUDIT_FORMAT
from unittest.mock import patch

from rehearse_alpha2 import REGISTRY, VERSION, audit_local, check_blob, check_lock, registry_page_digest, rehearse
from replay_profile_packages import ROOT, check_consumer_pins, release_members, toml


class ReleaseDryRun(unittest.TestCase):
    def test_unpacked_readme_program_inventory(self):
        from replay_profile_packages import FAMILY, VERIFIER, readme_programs
        _, members = release_members()
        for manifest, name, _ in members:
            if manifest.parent == ROOT or manifest == VERIFIER:
                continue
            with self.subTest(package=name):
                doc = manifest.with_name("README.md").read_text(encoding="utf-8")
                programs = readme_programs(name, doc)
                if name == FAMILY + "-validated-real":
                    self.assertIn("scale::review_window", programs[1])
                    with self.assertRaises(ValueError):
                        readme_programs(name, doc.replace(programs[1], programs[0]))
                for program in programs:
                    with self.assertRaises(ValueError):
                        readme_programs(name, doc.replace(program, ""))
                with self.assertRaises(ValueError):
                    readme_programs(name, doc + doc)

    def test_candidate_consumers_and_production_records_use_release_version(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            copies = []
            for name in ("companions/discovery/native/Cargo.lock", "verification/native_analytic_reference/Cargo.lock",
                         "companions/solver/Cargo.lock", "companions/mcp/native/Cargo.lock",
                         "verification/epochs/production-selection.json", "verification/release_scope.json"):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
                copies.append(target)
            check_consumer_pins(VERSION, root)
            for target in copies:
                original = target.read_bytes()
                # Exercise each dependency separately. A current core can mask a stale profile.
                matches = list(re.finditer(re.escape(VERSION.encode()), original))
                self.assertTrue(matches, target)
                for match in matches:
                    target.write_bytes(original[:match.start()] + b"2.0.0-alpha.0" + original[match.end():])
                    with self.subTest(path=target.relative_to(root), offset=match.start()):
                        with self.assertRaisesRegex(ValueError, "stale"):
                            check_consumer_pins(VERSION, root)
                target.write_bytes(original)

    def setUp(self):
        self.prior = {"core": "a" * 64}
        self.source = {"version": 4, "package": [
            {"name": "core", "version": VERSION},
            {"name": "profile", "version": VERSION, "dependencies": ["core"]},
            {"name": "external", "version": "1.0", "checksum": "b" * 64, "source": REGISTRY}]}
        self.lock = deepcopy(self.source)
        self.lock["package"][0].update(source=REGISTRY, checksum=self.prior["core"])

    def test_local_scope_and_host_rejection(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            summary = folder / "replay.json"
            summary.write_text(json.dumps({"builds": {"release": "host: invalid"}}))
            with self.assertRaisesRegex(ValueError, "unsupported local release host"):
                audit_local(folder, "a" * 40)
            summary.write_text(json.dumps({"builds": {"release": "host: x86_64-unknown-linux-gnu"}}))
            with patch("rehearse_alpha2.check_host", return_value=({}, {})) as checker, \
                    patch("rehearse_alpha2.inspect_archives", return_value={"publicationAuthorized": False}):
                report = audit_local(folder, "a" * 40)
                self.assertEqual(report["format"], AUDIT_FORMAT)
                self.assertNotIn("run", report)
                self.assertFalse(report["publicationAuthorized"])
                self.assertEqual(checker.call_args.args[1], "ubuntu-latest")
            with self.assertRaises(FileNotFoundError):
                rehearse(folder, "a" * 40, "1", "1")

    def test_candidate_package_order(self):
        version, members = release_members()
        self.assertEqual((version, len(members)), (VERSION, 12))
        prior = set()
        for manifest, name, _ in members:
            for package in toml(manifest.with_name("Cargo.lock"))["package"]:
                if package["name"] != name and "source" not in package:
                    self.assertIn(package["name"], prior)
            prior.add(name)

    def test_order_and_normalized_lock(self):
        self.assertEqual(check_lock(self.lock, deepcopy(self.source), "profile", self.prior), ["core"])
        with self.assertRaisesRegex(ValueError, "earlier"):
            check_lock(self.lock, deepcopy(self.source), "profile", {})
        for index, key in [(0, "checksum"), (0, "source"), (1, "version"), (2, "checksum")]:
            altered = deepcopy(self.lock)
            altered["package"][index][key] = "changed"
            with self.assertRaisesRegex(ValueError, "normalized Cargo.lock"):
                check_lock(altered, deepcopy(self.source), "profile", self.prior)

    def test_packaged_readme_selection_and_content(self):
        manifest = toml(ROOT / "Cargo.toml")
        pages = {name: (ROOT / name).read_bytes() for name in ("CRATE.md", "README.md")}
        self.assertEqual(registry_page_digest(manifest, pages), hashlib.sha256(pages["CRATE.md"]).hexdigest())
        for name in pages:
            with self.subTest(missing=name), self.assertRaisesRegex(ValueError, "must package both"):
                registry_page_digest(manifest, {name: pages[name]})
        with patch.dict(manifest["package"], readme="README.md"), self.assertRaisesRegex(ValueError, "must use"):
            registry_page_digest(manifest, pages)
        with self.assertRaisesRegex(ValueError, "registry README"):
            registry_page_digest(manifest, {**pages, "CRATE.md": pages["CRATE.md"].replace(
                VERSION.encode(), b"2.0.0-alpha.4")})

    def test_archive_content_must_match_git(self):
        blobs = {"src/lib.rs": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"}
        check_blob(blobs, Path("src/lib.rs"), b"")
        for path, data in [("src/lib.rs", b"changed"), ("src/unknown.rs", b"")]:
            with self.assertRaisesRegex(ValueError, "content differs"):
                check_blob(blobs, Path(path), data)


if __name__ == "__main__":
    unittest.main()
