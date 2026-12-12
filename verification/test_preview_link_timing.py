"""Controls for optional linker timings and compile fallback."""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

import preview_link_timing as timing


class PreviewLinkTimingTests(unittest.TestCase):
    def test_native_link_time_is_matched_to_each_compiler_and_excludes_other_wall(self):
        with tempfile.TemporaryDirectory() as work:
            work = Path(work)
            (work / "2.compiler").write_text("matrix\ttest\ttrue\ttrue\t0\t50\n")
            (work / "1.compiler").write_text("matrix\tlib\ttrue\tfalse\t0\t100\n")
            (work / "2.16.link").write_text("0\t12\n")
            data = timing.read_link_records(work, "cc")
            self.assertEqual(data["status"], "measured")
            self.assertEqual(data["sum_link_process_wall_ns"], 12)
            self.assertEqual(data["sum_non_link_compiler_wall_ns"], 138)
            (work / "3.compiler").write_text("other\ttest\ttrue\ttrue\t0\t50\n")
            with self.assertRaisesRegex(ValueError, "missing native link"):
                timing.read_link_records(work, "cc")

    def test_failed_instrumentation_runs_original_build_and_excludes_warm_retry(self):
        outcomes = [subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0)]
        with tempfile.TemporaryDirectory() as work, \
                mock.patch.object(timing, "custom_compiler_configuration", return_value=False), \
                mock.patch.object(timing.qualification, "command", side_effect=outcomes) as command:
            work = Path(work)
            env = {"CARGO_NET_OFFLINE": "true"}
            overrides = {"RUSTC_WRAPPER": "preview-rustc"}
            elapsed, detail = timing.cold_build(["cargo"], work, env, (overrides, None), work / "records")
            self.assertIsNone(elapsed)
            self.assertEqual(detail["status"], "unavailable")
            self.assertTrue(detail["retry_may_reuse_partial_artifacts"])
            self.assertGreaterEqual(detail["fallback_build_wall_ns"], 0)
            self.assertEqual(command.call_args_list[0].kwargs["env"]["RUSTC_WRAPPER"], "preview-rustc")
            self.assertEqual(command.call_args_list[1].kwargs["env"], env)


if __name__ == "__main__":
    unittest.main()
