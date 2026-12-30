"""Test diagnostic classification, then optionally exercise both real kernel paths.

Run with --lean PATH --out FRESH for the real controls. Unittest discovery
executes only the process and parser controls. It cannot certify Lean coverage.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SPEC = spec_from_file_location("integral_checker", HERE / "check_composition_schur.py")
schur = module_from_spec(SPEC)
SPEC.loader.exec_module(schur)
formal = schur.formal
runner = formal.compiler_review
SOURCE = "theorem checked : True := True.intro\n"
LINE = b"'checked' does not depend on any axioms\n"
BOTH = (formal._compile, schur.audit)


def require(ok, label):
    if not ok:
        raise AssertionError(label)


class Reports(unittest.TestCase):
    def simulate(self, code, output, status, exception, termination=None):
        def execute(cmd, work, env, log, stats, observe):
            self.assertTrue(observe)
            self.assertNotIn("ENCABULATOR_LEAN_DIAGNOSTICS", env)
            self.assertIn("-j1", cmd)
            self.assertEqual(stats["timeout_s"], 120)
            stats.update(exit_code=code)
            log.write(output)
            (work / "Example.olean").write_bytes(b"fixture")
            return termination

        for check in BOTH:
            with self.subTest(check=check.__name__), tempfile.TemporaryDirectory() as root:
                work = Path(root)
                logs = work / "logs"
                with patch.dict(os.environ, ENCABULATOR_LEAN_DIAGNOSTICS=str(logs)), \
                        patch.object(runner, "_execute", execute):
                    if exception:
                        with self.assertRaises(exception) as caught:
                            check(__file__, work, "Example", SOURCE)
                        self.assertLess(len(str(caught.exception)), 150)
                    else:
                        self.assertEqual(check(__file__, work, "Example", SOURCE)[:2], (1, 1))
                report, = logs.glob("*.json")
                row = json.loads(report.read_bytes())
                self.assertEqual(row["status"], status)
                self.assertEqual(row["exit_code"], code)
                self.assertEqual(row["signal"], -code if status == "signal" else None)
                self.assertEqual(row["source_sha256"], sha256(SOURCE.encode()).hexdigest())
                self.assertEqual(row["input_sha256"], sha256((work / "Example.lean").read_bytes()).hexdigest())
                self.assertEqual(row["compiler_sha256"], sha256(Path(__file__).read_bytes()).hexdigest())
                self.assertEqual(row["output_sha256"], sha256(output).hexdigest())
                self.assertEqual(report.with_suffix(".log").read_bytes(), output)
                if exception:
                    self.assertEqual(caught.exception.lean_output, output)
                    self.assertEqual(caught.exception.lean_diagnostics, row)
                if output:
                    self.assertEqual(row["last"][-1], output.decode("utf-8", "replace").splitlines()[-1][-256:])
                    self.assertLessEqual(sum(map(len, row["first"] + row["last"])), 1536)

    def test_signal_is_not_diagnosed_as_an_allocation(self):
        self.simulate(-9, b"out of memory", "signal", RuntimeError)

    def test_timeout_precedes_termination_code(self):
        self.simulate(-9, b"first line\n", "timeout", OverflowError, "timeout")

    def test_reported_resource_problem(self):
        self.simulate(1, b"failed to create thread", "resource_diagnostic", OverflowError)

    def test_missing_and_malformed_output(self):
        for output in (b"", b"bad\xff", b"unrecognized", LINE + LINE):
            self.simulate(0, output, "malformed", ValueError)

    def test_schur_rejects_an_axiom_before_launch(self):
        with patch.object(runner, "_execute", side_effect=AssertionError), self.assertRaisesRegex(
                ValueError, "unexpected source construct"):
            schur.inventory("axiom untrusted : True\ntheorem checked : True := untrusted\n")

    def test_untrusted_axiom(self):
        self.simulate(0, b"'checked' depends on axioms: [sorryAx]", "unexpected_axioms", runner.UntrustedAxioms)

    def test_kernel_rejection_and_full_log(self):
        self.simulate(1, b"prefix\n" + b"x"*9000 + b"\nerror: type mismatch", "rejected", ValueError)

    def test_checked(self):
        self.simulate(0, LINE, "checked", None)

    def test_missing_lean_fails_closed(self):
        with patch.object(formal.shutil, "which", return_value=None), self.assertRaises(ValueError):
            formal._compiler("missing")


def real(path, out):
    lean = formal._compiler(path)
    out.mkdir(parents=True, exist_ok=False)

    def invocation(check, source=SOURCE):
        with tempfile.TemporaryDirectory() as temp:
            counts = check(lean, Path(temp), "Example", source)
            return [*counts[:2], list(counts[2])]

    def refuse(check, source, expected, status):
        try:
            invocation(check, source)
        except expected as error:
            require(error.lean_diagnostics["status"] == status, "unexpected disposition")
        else:
            raise AssertionError("invalid or resource-limited proof admitted")

    for phase in ("first", "cold", "concurrent", "rejected", "untrusted", "constrained"):
        env = dict(ENCABULATOR_LEAN_DIAGNOSTICS=str(out / phase))
        if phase == "constrained":
            env["ENCABULATOR_LEAN_WORK_BYTES"] = "1"
        with patch.dict(os.environ, env):
            if phase == "concurrent":
                with ThreadPoolExecutor(max_workers=2) as pool:
                    require(list(pool.map(invocation, BOTH)) == [[1, 1, []]] * 2, phase)
            elif phase in ("first", "cold"):
                for check in BOTH:
                    require(invocation(check) == [1, 1, []], phase)
            else:
                for check in BOTH:
                    if phase == "rejected":
                        refuse(check, "theorem checked : True := (0 : Nat)\n", ValueError, "rejected")
                    elif phase == "untrusted":
                        refuse(check, "theorem checked : 2 + 2 = 4 := by native_decide\n",
                               runner.UntrustedAxioms, "unexpected_axioms")
                    else:
                        refuse(check, SOURCE, OverflowError, "workspace_limit")
        reports = list((out / phase).glob("*.json"))
        require(len(reports) == 2, "lost compiler diagnostic")
        kinds = set()
        for file in reports:
            row = json.loads(file.read_bytes())
            kinds.add(row["reviewer"])
            require(row["compiler_sha256"] == sha256(Path(lean).read_bytes()).hexdigest(), phase)
            require(sha256(file.with_suffix(".log").read_bytes()).hexdigest() == row["output_sha256"], phase)
            if phase in ("first", "cold", "concurrent"):
                require(row["status"] == "checked" and row["exit_code"] == 0, "missing kernel success")
            elif phase == "constrained":
                require(row["exit_code"] is None, "launched over budget")
        require(kinds == {"formal", "schur"}, "missing reviewer")
        print("PASS", phase, "both reviewers", flush=True)


def constrained_workers(lean):
    """Test the installed one-shot MCP worker, including the public refusal."""
    import asyncio
    from encabulator_mcp import worker
    from encabulator_mcp.failures import Code, ToolFailure

    examples = HERE.parent / "companions/solver/examples/composition"
    with patch.dict(os.environ, ENCABULATOR_LEAN=str(lean), ENCABULATOR_LEAN_WORK_BYTES="1"):
        for kind in ("filtered_family", "integral_schur"):
            request = json.loads((examples / (kind + ".json")).read_bytes())
            request["objective"]["formal"] = True
            try:
                asyncio.run(worker.execute("composition_solve", dict(request=request),
                                           profile="solver-composition"))
            except ToolFailure as failure:
                require(failure.code == Code.LIMIT and "Lean worker allocation" in str(failure),
                        f"wrong refusal for {kind}: {failure.code} {failure}")
            else:
                raise AssertionError(f"unverified {kind} proof escaped the worker")
            print("PASS constrained worker", kind, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--mcp", action="store_true", help="also check two constrained installed workers")
    args = parser.parse_args()
    suite = unittest.main(argv=[__file__], exit=False, verbosity=2)
    require(suite.result.wasSuccessful(), "unit tests")
    if args.lean or args.out or args.mcp:
        if not (args.lean and args.out):
            parser.error("--lean and --out are required together")
        real(args.lean, args.out)
        if args.mcp:
            constrained_workers(args.lean)
