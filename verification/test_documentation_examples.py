"""Regression controls for runnable Markdown and the package's public exports."""
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

import replay_documentation_examples as docs


class DocumentationExamples(unittest.TestCase):
    def test_first_rank_example_and_controls(self):
        front = docs.ROOT / "README.md"
        command = docs.blocks(front, "sh", "## Try a result in one command")
        arguments = shlex.split(command)
        self.assertEqual(arguments, ["python3", "-IBS", "research/kits/spectral/replay.py"])
        lines = subprocess.check_output(
            [sys.executable, *arguments[1:]], cwd=docs.ROOT, text=True,
        ).splitlines()
        guide = front.read_text(encoding="utf-8")
        for marker in ("original_billion 999900", "leak_billion 980001", "Mutations rejected 28"):
            with self.subTest(marker=marker):
                self.assertIn(marker, lines)
                self.assertIn(f"`{marker}`", guide)

    def test_core_acquisition_and_archive_are_separate(self):
        source = docs.GUIDE.read_text(encoding="utf-8")
        build = docs.core_build(docs.GUIDE)
        with tempfile.TemporaryDirectory() as temp:
            guide = Path(temp) / docs.GUIDE.name
            for old, new, diagnostic in (
                ("git clone --branch main", "git clone --branch refs/pull/42/head", "current checkout"),
                ("rustup toolchain install 1.100.1 --profile minimal", "", "current checkout"),
                (build, build.replace("--locked", "", 1), "current core"),
                ("CANDIDATE_COMMIT=" + docs.REHEARSAL_COMMIT, "CANDIDATE_COMMIT=" + "0" * 40, "historical"),
            ):
                with self.subTest(old=old):
                    self.assertIn(old, source)
                    guide.write_text(source.replace(old, new, 1), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, diagnostic):
                        docs.core_build(guide)

    def test_filter_walkthrough_and_changed_problem(self):
        front = docs.blocks(docs.ROOT / "README.md", "sh", "## What the repository adds")
        guide = docs.ROOT / "docs/RESEARCH_METHODS.md"
        example = docs.blocks(guide, "sh", "## First result in three commands")
        rejection = docs.blocks(guide, "sh", "### Check the wrong problem")
        _, _, propose, verify = front.strip().splitlines()
        generate, export, obstructions = example.strip().splitlines()
        self.assertEqual(propose, generate)
        self.assertEqual(export, verify + " --export-filter tie.portable.json")

        with tempfile.TemporaryDirectory() as temp:
            def replay(line, expected=0):
                python, flag, script, *args = shlex.split(line)
                self.assertEqual((python, flag), ("python3", "-B"))
                self.assertIn(script, ("companions/discovery/strategy_cli.py",
                                       "companions/discovery/strategy_check.py",
                                       "verification/replay_integration.py"))
                args = [docs.ROOT / a if a.startswith("qa/") else a for a in args]
                proc = subprocess.run([sys.executable, flag, docs.ROOT / script, *args], cwd=temp,
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, expected, proc.stderr)
                return json.loads(proc.stdout)

            result = replay(propose)
            self.assertEqual((result["status"], result["result"]["value"]), ("verified", "1"))
            for line in (verify, export):
                checked = replay(line)
                self.assertEqual(checked["status"], "accepted")
                self.assertEqual(checked["result"], result["result"])
            self.assertTrue((Path(temp) / "tie.portable.json").is_file())
            self.assertIn("F07", {item["id"] for item in replay(obstructions)})
            self.assertEqual(replay(rejection, 2)["status"], "rejected")

    def test_signed_lift_objectives(self):
        guide = docs.ROOT / "docs/RESEARCH_METHODS.md"
        heading = "### Does the evidence answer the question?"
        (_, setup), (_, control) = docs.examples(guide, "sh", heading)
        python, flag, _, source, _ = shlex.split(setup.split("<<", 1)[0].splitlines()[-1])
        self.assertEqual((python, flag), ("python3", "-IB"))
        directory = docs.ROOT / setup.splitlines()[0].removeprefix("d=")
        tool = docs.ROOT / setup.splitlines()[1].removeprefix("t=")
        with tempfile.TemporaryDirectory() as out:
            def run(args, code, body=None):
                command = [sys.executable, "-IB", *[a.replace("$d/", str(directory) + "/")
                           .replace("$out/", out + "/").replace("$t", str(tool)) for a in args]]
                result = subprocess.run(command, input=body, capture_output=True, text=True, cwd=out)
                self.assertEqual(result.returncode, code, result.stderr)
                return result.stdout

            # Execute only the Python example and the three documented CLI calls.
            body, commands = setup.split("<<'PY'\n", 1)[1].split("\nPY\n")
            run(["-", source, out], 0, body)
            pack, check = commands.splitlines()
            for line, code in ((pack, 0), (check, 0), (control, 1)):
                args = shlex.split(line)
                self.assertEqual(args[:3], ["python3", "-IB", "$t"])
                output = run(args[2:], code)
                if line != pack:
                    report = json.loads(output)
                    self.assertEqual(report["established"], ["lift"])
                    self.assertEqual(report["objectives"]["complete"], code == 0)
                    self.assertEqual(report["objectives"]["unmet"], ["lift"] if code else [])

    def test_delivery_prerequisites(self):
        # CI supplies cached dependencies and a staged wheel. Readers must obtain both first.
        for section, prerequisite, operation in (
            (docs.PROOF_SECTION, 'fetch --locked --manifest-path "$manifest"', "cargo +1.100.1 build"),
            ("## 3. Test the checkout and extracted packages", "replay_python_wheel.py prepare",
             "replay_rust_proof_verifier.py"),
        ):
            with self.subTest(section=section):
                script = docs.blocks(docs.GUIDE, "sh", section)
                self.assertIn(operation, script)
                self.assertIn(prerequisite, script.split(operation, 1)[0])

    def test_domain_coverage(self):
        required = {
            "QUADRATIC_PROGRAM.md", "buchberger.md", "finite-probability.md",
            "graph-construction.md", "homology.md", "linear-program.md",
            "lyapunov.md", "planar-geometry.md", "tensors.md", "weighted-graphs.md",
        }
        for name in sorted(required):
            with self.subTest(guide=name):
                script = docs.blocks(docs.RUNTIME / "domains" / name, "js")
                self.assertIn("@riemann-encabulator/proof-runtime/", script)
                self.assertIn("node:assert/strict", script)
                self.assertRegex(script, r"assert\.(?:equal|deepEqual|ok)\(")

    def test_linear_program_public_exports(self):
        script = docs.blocks(docs.RUNTIME / "domains/linear-program.md", "js")
        for module in ("domains/linear-program", "domains/certificates", "planner"):
            self.assertIn(f"@riemann-encabulator/proof-runtime/{module}'", script)
        output = docs.output(docs.NODE, script, docs.RUNTIME / "domains", "linear-program.md")
        self.assertIn("\ntrue\nsolve-budget\n", output)

    def test_bad_import_and_wrong_result_identify_failing_example(self):
        with tempfile.TemporaryDirectory() as temp:
            consumer = Path(temp)
            runtime = docs.packed_runtime(consumer)
            guide = runtime / "domains/linear-program.md"
            original = guide.read_text(encoding="utf-8")
            for old, new, diagnostic in (
                ("@riemann-encabulator/proof-runtime/domains/linear-program",
                 "./domains/linear-program.mjs", "ERR_MODULE_NOT_FOUND"),
                ("const verified = verifyLinearProgram(problem, result.witness);",
                 "const verified = false;", "ERR_ASSERTION"),
            ):
                with self.subTest(diagnostic=diagnostic):
                    self.assertIn(old, original)
                    guide.write_text(original.replace(old, new), encoding="utf-8")
                    # Replay the modified guide as a checkout and as a separate consumer.
                    with self.assertRaises(RuntimeError) as failure:
                        docs.domain_guide(guide, runtime, consumer)
                    self.assertRegex(str(failure.exception), r"linear-program\.md:\d+ JS example 1")
                    self.assertIn(diagnostic, str(failure.exception))

    def test_machine_wrong_verdict_even_with_zero_exit(self):
        for result in ('{"status":"rejected"}', '{}', '[]', 'invalid'):
            with self.subTest(result=result), self.assertRaisesRegex(ValueError, "MACHINE.md plan"):
                docs.check_response("MACHINE.md plan", result, "established")


if __name__ == "__main__":
    unittest.main()
