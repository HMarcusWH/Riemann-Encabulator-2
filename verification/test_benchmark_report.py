"""The measurement parser rejects incomplete and contradictory results."""
import unittest
from unittest.mock import patch

from benchmark_reference import expected
from run_benchmarks import capacity_report, parse_rows
from run_p24_capacity import OPERATIONS, parse_timings


class BenchmarkReportTests(unittest.TestCase):
    def setUp(self):
        self.expected = expected()
        self.lines = [f"BENCHMARK\t{case}\t{dims}\t0\t1\t{int(case != 'rational_reject')}\t{int(case == 'rational_reject')}\t1\t2\t0\t{result}"
                      for case, (dims, result) in self.expected.items()]

    def parse(self, lines):
        return parse_rows("\n".join(lines), self.expected, 1, 1)

    def test_complete(self):
        self.assertEqual(len(self.parse(self.lines)), 10)

    def test_invalid(self):
        for lines in (self.lines[:-1], self.lines + self.lines[:1],
                      [self.lines[0].replace("5/6", "1/2"), *self.lines[1:]],
                      [self.lines[0].replace("\t1\t1\t0\t", "\t1\t0\t0\t"), *self.lines[1:]],
                      [self.lines[0].replace("\t1\t2\t0\t", "\t1\t-2\t0\t"), *self.lines[1:]]):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                self.parse(lines)


class CapacityReportTests(unittest.TestCase):
    def test_combined_report_tracks_the_active_compiler(self):
        for compiler in ("rustc 1.85.1", "rustc 1.100.1"):
            result = {"rustc": compiler}
            with self.subTest(compiler=compiler), patch("run_p24_capacity.measure", return_value=result) as probe:
                self.assertEqual(capacity_report(compiler, 5), result)
                probe.assert_called_once_with(None, "release", 5)
                with self.assertRaisesRegex(ValueError, "different Rust compiler"):
                    capacity_report(compiler + " altered", 5)

    def test_raw_timing_samples(self):
        payload = "".join(f"{case}\t9\t1\t3\n" for case in sorted(OPERATIONS)).encode()
        measured = parse_timings(payload, 3)
        self.assertEqual(set(measured), OPERATIONS)
        for samples in measured.values():
            self.assertEqual(samples, {"samples_ns": [9, 1, 3], "minimum_ns": 1,
                                       "middle_ns": 3, "maximum_ns": 9})
        for altered in (payload.split(b"\n", 1)[1], payload + payload, payload.replace(b"9", b"-1"),
                        payload.replace(b"\t1", b""), payload.replace(b"9", b"1.0")):
            with self.assertRaises(ValueError):
                parse_timings(altered, 3)


if __name__ == "__main__":
    unittest.main()
