"""Transactional exports (issue #52, B12): staging, read-back, no-replace publication and faults.

Standard library only. The native end-to-end test needs ENCABULATOR_LINEAR, the path of an
encabulator-linear binary; the rest runs anywhere Linux or macOS offers a no-replace rename.

    python3 -IB -m unittest discover -s companions/mcp/tests -p 'test_linear_export.py' -v
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
_SPEC = importlib.util.spec_from_file_location("linear_export", ROOT / "companions/mcp/src/encabulator_mcp/linear_export.py")
lx = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(lx)
LINEAR = os.environ.get("ENCABULATOR_LINEAR")
POSIX = unittest.skipIf(os.name == "nt", "symlinks, permissions and directory handles are POSIX checks")
ODD = ROOT / "qa/integration/beilinson-soule/odd-sums"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.dest = self.tmp / "bundle"

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def leftovers(self):
        return sorted(p.name for p in self.tmp.iterdir())


class Publication(Base):
    @POSIX
    def test_fresh_bundle(self):
        with lx.Bundle(self.dest, {"demo": 1}) as b:
            b.write("a.json", b"{}\n")
            b.write("sub/b.txt", b"x")
            b.verify_inventory()
            b.publish()
        self.assertEqual(self.leftovers(), ["bundle"])
        self.assertEqual((self.dest / "sub" / "b.txt").read_bytes(), b"x")
        self.assertEqual(oct(self.dest.stat().st_mode & 0o777), oct(0o777 & ~self._umask()))

    def _umask(self):
        mask = os.umask(0o022)
        os.umask(mask)
        return mask

    @POSIX
    def test_existing_destinations_are_refused(self):
        self.dest.mkdir()
        (self.tmp / "file").write_text("keep")
        os.symlink(self.tmp / "missing", self.tmp / "dangling")
        for target in (self.dest, self.tmp / "file", self.tmp / "dangling"):
            with self.assertRaises(lx.ExportFailed) as caught:
                lx.Bundle(target, {})
            self.assertEqual(caught.exception.stage, "prepare")
        self.assertEqual((self.tmp / "file").read_text(), "keep")
        self.assertEqual(self.leftovers(), ["bundle", "dangling", "file"])

    @POSIX
    def test_unsafe_paths(self):
        with lx.Bundle(self.dest, {}) as b:
            for bad in ("../x", "/abs", "a/./b", ".hidden", "a\\b", ""):
                with self.assertRaises(lx.ExportFailed):
                    b.write(bad, b"")
            os.symlink(self.tmp, b.stage / "link")
            with self.assertRaises(lx.ExportFailed):
                b.write("link/x", b"")
        self.assertEqual(self.leftovers(), [])

    def test_race_has_exactly_one_winner(self):
        outcomes, barrier = [], threading.Barrier(2)

        def publish(tag):
            try:
                with lx.Bundle(self.dest, {"tag": tag}) as b:
                    b.write("who", tag.encode())
                    barrier.wait()
                    b.publish(durable=False)
                outcomes.append(("won", tag))
            except lx.ExportFailed as error:
                outcomes.append((error.stage, tag))
        threads = [threading.Thread(target=publish, args=(t,)) for t in ("a", "b")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(o for o, _ in outcomes), ["publish", "won"])
        winner = next(t for o, t in outcomes if o == "won")
        self.assertEqual((self.dest / "who").read_text(), winner)
        self.assertEqual(self.leftovers(), ["bundle"])

    def test_rename_never_replaces(self):
        a, b = self.tmp / "a", self.tmp / "b"
        a.mkdir()
        b.mkdir()
        with self.assertRaises(FileExistsError):
            lx.rename_no_replace(a, b)
        self.assertTrue(a.is_dir() and b.is_dir())


class Faults(Base):
    def assert_untouched(self, stage):
        self.assertFalse(os.path.lexists(self.dest))
        self.assertEqual(self.leftovers(), [], f"stage {stage} left files")

    def test_failing_subprocess_timeout_and_empty_output(self):
        cases = {
            "exit status": [sys.executable, "-c", "import sys; sys.exit(3)"],
            "timed out": [sys.executable, "-c", "import time; time.sleep(5)"],
        }
        for invariant, argv in cases.items():
            with self.subTest(invariant):
                with self.assertRaises(lx.ExportFailed) as caught:
                    with lx.Bundle(self.dest, {}) as b:
                        b.run(argv, timeout=1, input_id="solver")
                self.assertEqual(caught.exception.stage, "generate")
                self.assertIn(invariant, str(caught.exception))
                self.assert_untouched("generate")
        with self.assertRaises(lx.ExportFailed) as caught:
            with lx.Bundle(self.dest, {}) as b:
                b.run([sys.executable, "-c", "pass"], timeout=10)  # zero exit, no output file
                b.adopt("certificate.json")
        self.assertEqual(caught.exception.stage, "read back")
        self.assert_untouched("adopt")

    def test_changed_missing_extra_and_truncated_files(self):
        def changed(b):
            (b.stage / "a.json").write_bytes(b"{\"a\":2}\n")

        def missing(b):
            os.unlink(b.stage / "a.json")

        def extra(b):
            (b.stage / "stray").write_bytes(b"")

        def truncated(b):
            (b.stage / "a.json").write_bytes(b"{\"a\"")
        for mutate in (changed, missing, extra, truncated):
            with self.subTest(mutate.__name__):
                with self.assertRaises(lx.ExportFailed) as caught:
                    with lx.Bundle(self.dest, {}) as b:
                        b.write("a.json", b"{\"a\":1}\n")
                        mutate(b)
                        b.publish()
                self.assertEqual(caught.exception.stage, "read back")
                self.assert_untouched(mutate.__name__)

    def test_malformed_and_duplicate_json(self):
        for data in (b"{", b"{\"a\":1,\"a\":2}", b"\xff"):
            with lx.Bundle(self.dest, {}) as b:
                b.write("x.json", data)
                with self.assertRaises(lx.ExportFailed):
                    b.read_json("x.json")
            self.assert_untouched("json")

    def test_disk_full_and_interrupted_manifest(self):
        real = os.write

        def full(fd, data):
            raise OSError(28, "No space left on device")
        with self.assertRaises(OSError):
            with lx.Bundle(self.dest, {}) as b:
                b.write("a", b"1")
                with mock.patch.object(lx.os, "write", full):
                    b.write("manifest.json", b"{}")
        self.assertIs(os.write, real)
        self.assert_untouched("disk full")

    def test_size_limits(self):
        with self.assertRaises(lx.ExportFailed):
            with lx.Bundle(self.dest, {}) as b:
                b.write("big", b"x" * 10, limit=4)
        with self.assertRaises(lx.ExportFailed):
            with lx.Bundle(self.dest, {}) as b:
                (b.stage / "big").write_bytes(b"x" * 10)
                b.adopt("big", limit=4)
        self.assert_untouched("limits")

    @POSIX
    def test_abort_spares_a_replaced_stage(self):
        b = lx.Bundle(self.dest, {})
        stage = b.stage
        os.rmdir(stage)
        stage.mkdir()  # a different directory now sits at the same path
        (stage / "theirs").write_text("keep")
        b.abort()
        self.assertEqual((stage / "theirs").read_text(), "keep")

    def test_post_commit_durability_failure_is_distinguished(self):
        with lx.Bundle(self.dest, {}) as b:
            b.write("a", b"1")
            calls = []
            real = lx._sync_directory

            def flaky(path):
                calls.append(path)
                if Path(path) == self.dest.parent:
                    raise OSError(5, "I/O error")
                real(path)
            with mock.patch.object(lx, "_sync_directory", flaky):
                with self.assertRaises(lx.ExportFailed) as caught:
                    b.publish()
        self.assertEqual((caught.exception.stage, caught.exception.committed), ("durability", True))
        self.assertTrue(self.dest.is_dir(), "the committed bundle stays")


class ReplaceFile(Base):
    def test_old_file_survives_a_failed_check(self):
        path = self.tmp / "cert.json"
        path.write_text("old")

        def refuse(staged):
            raise lx.ExportFailed("verify", "refused")
        with self.assertRaises(lx.ExportFailed):
            lx.replace_file(path, b"new", check=refuse)
        self.assertEqual(path.read_text(), "old")
        self.assertEqual(self.leftovers(), ["cert.json"])
        lx.replace_file(path, b"new", check=lambda staged: None)
        self.assertEqual(path.read_text(), "new")
        self.assertEqual(self.leftovers(), ["cert.json"])

    @POSIX
    def test_refuses_directories_and_symlinks(self):
        os.symlink(self.tmp / "x", self.tmp / "link")
        (self.tmp / "dir").mkdir()
        for target in ("link", "dir"):
            with self.assertRaises(lx.ExportFailed):
                lx.replace_file(self.tmp / target, b"")


class OptimizedPython(Base):
    """A failing invariant still fails in fresh children at every optimization level."""

    def test_checks_survive_optimization(self):
        probe = (
            "import importlib.util,sys\n"
            f"s=importlib.util.spec_from_file_location('lx',{str(ROOT / 'companions/mcp/src/encabulator_mcp/linear_export.py')!r})\n"
            "lx=importlib.util.module_from_spec(s);s.loader.exec_module(lx)\n"
            "d=sys.argv[1]\n"
            "try:\n"
            " with lx.Bundle(d,{}) as b:\n"
            "  b.write('a',b'1');(b.stage/'a').write_bytes(b'2');b.publish()\n"
            "except lx.ExportFailed as e: print(sys.flags.optimize,e.stage)\n")
        for flags, env, level in ((["-IB"], {}, 0), (["-IBO"], {}, 1), (["-IBOO"], {}, 2),
                                  (["-B"], {"PYTHONOPTIMIZE": "1"}, 1), (["-B"], {"PYTHONOPTIMIZE": "2"}, 2)):
            environment = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
            environment.update(env)
            out = subprocess.run([sys.executable, *flags, "-c", probe, str(self.dest)], capture_output=True,
                                 text=True, env=environment, timeout=60).stdout.strip()
            self.assertEqual(out, f"{level} read back", flags)
            self.assertFalse(os.path.lexists(self.dest))


def _module_or_skip():
    try:
        from encabulator_mcp import linear_export as module  # needs the MCP package for the tool models
    except ImportError as error:
        raise unittest.SkipTest(f"the MCP package is not importable: {error}")
    return module


class OfflineRoute(Base):
    """U3: the offline export recomputes an omitted certificate and replays it after a move."""

    def case(self):
        entries = sorted([[i, i, 1] for i in range(27)] + [[i, 27, 1] for i in range(4)])
        return {"tool": "linear_support", "arguments": {
            "matrix": {"rows": 27, "columns": 28, "entries": entries}, "target": [1] * 28, "max_size": 5}}

    def test_exclusion_bundle_is_compact_and_moves(self):
        """U5: the same search as a compact exclusion record through size 4 replays after a move."""
        module = _module_or_skip()
        request = {"tool": "linear_exclude", "arguments": dict(self.case()["arguments"], through_size=4)}
        del request["arguments"]["max_size"]
        published, manifest = module.export_request(request, self.dest)
        self.assertEqual(manifest["checks"][0]["replay"], {"eligible": [28, 378, 3276, 20475], "excluded_through": 4,
                                                          "span_exceptions": [0, 0, 0, 0], "subsets_checked": 24157})
        self.assertLess(manifest["files"]["certificate.json"]["bytes"], 1024)
        moved = self.tmp / "moved-exclusion"
        published.rename(moved)
        self.assertEqual(module.verify_offline(moved)["replay"]["excluded_through"], 4)

    def test_support_bundle_moves_and_refuses_edits(self):
        module = _module_or_skip()
        published, manifest = module.export_request(self.case(), self.dest)
        self.assertEqual(manifest["checks"][0]["replay"], {"size": 5, "subsets_checked": 24157,
                                                          "support": [0, 1, 2, 3, 27]})
        self.assertGreater(manifest["files"]["certificate.json"]["bytes"], 256 * 1024)
        moved = self.tmp / "moved"
        published.rename(moved)
        self.assertEqual(module.verify_offline(moved)["replay"]["subsets_checked"], 24157)
        # A flipped coefficient fails the manifest digest.
        matrix = json.loads((moved / "matrix.json").read_bytes())
        matrix["entries"][0][2] = 2
        (moved / "matrix.json").write_bytes(lx.canonical_json(matrix))
        with self.assertRaises(module.ExportFailed):
            module.verify_offline(moved)
        # A refreshed manifest with a changed target fails the certificate's own digest.
        (moved / "matrix.json").write_bytes(lx.canonical_json(self.case()["arguments"]["matrix"]))
        target = [1] * 27 + [0]
        data = lx.canonical_json(target)
        (moved / "target.json").write_bytes(data)
        meta = json.loads((moved / "manifest.json").read_bytes())
        meta["files"]["target.json"] = {"bytes": len(data), "sha256": lx.sha256(data)}
        (moved / "manifest.json").write_bytes(lx.canonical_json(meta))
        with self.assertRaisesRegex(module.ExportFailed, "digest mismatch"):
            module.verify_offline(moved)

    def test_sparse_export_replays_independent_goal_without_a_dense_matrix(self):
        module = _module_or_skip()
        try:
            import scipy  # noqa: F401
        except ImportError:
            self.skipTest("needs SciPy HiGHS")
        from encabulator_mcp import linear
        n = 180
        a = {"columns": n, "rows": n, "entries": [[i, i, "1"] for i in range(n)]}
        args = {"objective": ["1"] * n, "constraints": a, "rhs": ["0"] * n}
        request = {"tool": "linear_program", "arguments": args}
        policy = (ROOT / "companions/proof-verifier/examples/sparse-linear/policy.json").read_bytes()
        target = {"format": "encabulator/sparse-linear-goal-v1", "statement": {
            "problem": args, "type": "linearProgramOptimal", "point": ["0"] * n, "value": "0"}}
        goal = (json.dumps(target, sort_keys=True, indent=2) + "\n").encode()
        with mock.patch.object(linear, "_dense", side_effect=AssertionError("unexpected densification")):
            result = linear.linear_program(**args, detail=True)
            self.assertGreater(result["proof"]["bytes"], 1 << 20)
            published, manifest = module.export_request(request, self.dest, sparse_goal=goal, sparse_policy=policy)
            self.assertEqual((published / "goal.json").read_bytes(), goal)
            self.assertEqual(manifest["checks"][-1]["replay"]["status"], "established")
            self.assertEqual(module.verify_offline(published)["checked"], True)
            wrong = goal.replace(b'"value": "0"', b'"value": "1"')
            with self.assertRaises(module.ExportFailed):
                module.export_request(request, self.tmp / "bad", sparse_goal=wrong, sparse_policy=policy)
            self.assertFalse((self.tmp / "bad").exists())

    def test_dense_size_is_exact_with_irregular_entries(self):
        _module_or_skip()
        from encabulator_mcp import linear
        from types import SimpleNamespace
        from fractions import Fraction
        for rows, cols in ((0, 0), (1, 0), (3, 5), (5, 3)):
            matrix = SimpleNamespace(rows=rows, columns=cols,
                                     entries=[(i, i, Fraction(-3, 17)) for i in range(min(rows, cols))])
            args = matrix, [1] * cols, [0] * rows, {"kind": "infeasible", "dual": []}
            expected = tuple(len(json.dumps(d, indent=2, sort_keys=True).encode()) + 1
                             for d in linear._proof(*args))
            self.assertEqual(linear._dense_wire_sizes(*args), expected)

    def test_program_bundle_carries_the_proof_packet(self):
        module = _module_or_skip()
        try:
            import scipy  # noqa: F401
        except ImportError:
            self.skipTest("needs SciPy HiGHS")
        request = {"tool": "linear_program", "arguments": {
            "objective": [0, -1], "rhs": [1], "constraints": {"rows": 1, "columns": 2, "entries": [[0, 0, 1]]}}}
        published, manifest = module.export_request(request, self.dest)
        self.assertEqual({"certificate.json", "proof.json", "goal.json", "policy.json", "request.json"}
                         - set(manifest["files"]), set())
        self.assertEqual(json.loads((published / "goal.json").read_bytes())["type"], "linearProgramUnbounded")
        self.assertEqual(manifest["checks"][1]["status"], "passed")
        with self.assertRaises(module.ExportFailed):
            module.export_request({"tool": "linear_rank", "arguments": {}}, self.tmp / "other")
        self.assertFalse(os.path.lexists(self.tmp / "other"))


@unittest.skipUnless(LINEAR, "ENCABULATOR_LINEAR names the encabulator-linear binary")
class NativeExport(Base):
    def operands(self):
        return {"J.json": json.loads((ODD / "J.json").read_bytes()), "S.json": json.loads((ODD / "S.json").read_bytes())}

    def test_gap_bundle_replays_twice(self):
        path, manifest = lx.export_linear("gap", self.operands(), self.dest, LINEAR,
                                          checker=ROOT / "verification/check_linear.py")
        self.assertEqual([c["checker"] for c in manifest["checks"]],
                         ["encabulator-linear check", "verification/check_linear.py"])
        self.assertEqual([c["replay"] for c in manifest["checks"]], [{"gap": 1}, {"gap": 1}])
        certificate = json.loads((path / "certificate.json").read_bytes())
        self.assertEqual(manifest["certificate_sha256"], lx.sha256((path / "certificate.json").read_bytes()))
        self.assertEqual(certificate["kind"], "gap")
        self.assertEqual(sorted(p.name for p in path.iterdir()), ["J.json", "S.json", "certificate.json", "manifest.json"])

    def test_failed_native_run_publishes_nothing(self):
        with self.assertRaises(lx.ExportFailed) as caught:
            lx.export_linear("gap", {"J.json": {"format": "nonsense"}, "S.json": {}}, self.dest, LINEAR)
        self.assertEqual(caught.exception.stage, "generate")
        self.assertEqual(self.leftovers(), [])

    def test_atomic_cli_overwrite(self):
        out = self.tmp / "cert.json"
        out.write_text("old")
        ops = self.operands()
        for name, doc in ops.items():
            (self.tmp / name).write_text(json.dumps(doc))
        bad = subprocess.run([LINEAR, "gap", self.tmp / "J.json", self.tmp / "missing.json", "--out", out],
                             capture_output=True, timeout=120)
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(out.read_text(), "old")
        good = subprocess.run([LINEAR, "gap", self.tmp / "J.json", self.tmp / "S.json", "--out", out],
                              capture_output=True, timeout=120)
        self.assertEqual(good.returncode, 0)
        self.assertEqual(json.loads(out.read_bytes())["kind"], "gap")
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["J.json", "S.json", "cert.json"])


if __name__ == "__main__":
    unittest.main()
