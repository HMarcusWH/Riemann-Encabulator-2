"""Regression controls for runnable Markdown and the package's public exports."""
from pathlib import Path
import tempfile
import unittest

import replay_documentation_examples as docs


class DocumentationExamples(unittest.TestCase):
    def test_core_acquisition_and_archive_are_separate(self):
        source = docs.GUIDE.read_text(encoding="utf-8")
        build = docs.core_build(docs.GUIDE)
        with tempfile.TemporaryDirectory() as temp:
            guide = Path(temp) / docs.GUIDE.name
            for old, new, diagnostic in (
                ("git clone --branch main", "git clone --branch refs/pull/42/head", "current checkout"),
                ("rustup toolchain install 1.85.1 --profile minimal", "", "current checkout"),
                (build, build.replace("--locked", "", 1), "current core"),
                ("CANDIDATE_COMMIT=" + docs.REHEARSAL_COMMIT, "CANDIDATE_COMMIT=" + "0" * 40, "historical"),
            ):
                with self.subTest(old=old):
                    self.assertIn(old, source)
                    guide.write_text(source.replace(old, new, 1), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, diagnostic):
                        docs.core_build(guide)

    def test_delivery_prerequisites(self):
        # CI supplies cached dependencies and a staged wheel. Readers must obtain both first.
        for section, prerequisite, operation in (
            (docs.PROOF_SECTION, 'fetch --locked --manifest-path "$manifest"', "cargo +1.85.1 build"),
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
