"""Linear producers own the field and LLL delta. Replay cannot override them."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

LINEAR = os.environ.get("ENCABULATOR_LINEAR")
NATIVE = os.environ.get("ENCABULATOR_NATIVE")
MATRIX = {"rows": 1, "columns": 1, "entries": [[0, 0, 7]]}


class LinearOptions(unittest.TestCase):
    @unittest.skipUnless(LINEAR, "needs encabulator-linear")
    def test_cli(self):
        with tempfile.TemporaryDirectory() as work:
            def cli(*args):
                return subprocess.run([LINEAR, *args], cwd=work, capture_output=True, timeout=30)

            Path(work, "M").write_text(json.dumps(MATRIX))
            Path(work, "B").write_text("[[1, 0], [0, 1]]")
            cli("rank", "M", "--modulus", "7", "--out", "C").check_returncode()
            self.assertEqual(json.loads(cli("check", "C", "M").stdout)["replay"],
                             {"field": "F_7", "rank": 0})
            self.assertEqual(json.loads(cli("rank", "M", "--modulus", "11").stdout)["rank"], 1)
            cli("lll", "B", "--delta", "3/4", "--out", "L").check_returncode()
            cli("check", "L", "B").check_returncode()
            for args in [
                ("check", "C", "M", "--modulus", "11"), ("check", "L", "B", "--delta", "1/2"),
                ("check", "C", "M", "--out", "COPY"), ("rank", "M", "--delta", "3/4"),
                ("lll", "B", "--modulus", "7"), ("rank", "M", "--modulus", "7", "--modulus", "11"),
                ("lll", "B", "--delta", "3/4", "--delta", "1/2"),
            ]:
                with self.subTest(args=args):
                    self.assertNotEqual(cli(*args).returncode, 0)
            self.assertFalse(Path(work, "COPY").exists())

    @unittest.skipUnless(NATIVE, "needs encabulator-mcp-native")
    def test_wire(self):
        def wire(op, args, extra=""):
            text = json.dumps(["linear", op, args])
            return json.loads(subprocess.check_output(
                [NATIVE], input=(text[:-2] + extra + "}]").encode(), timeout=30))

        rank = dict(matrix=MATRIX, modulus=7, detail=True)
        lll = dict(basis=[[1, 0], [0, 1]], delta="3/4", detail=True)
        for op, args, key, override, invalid in [
            ("rank", rank, "modulus", 11, dict(delta="3/4")),
            ("lll", lll, "delta", "1/2", dict(modulus=7)),
        ]:
            with self.subTest(op=op):
                cert = wire(op, args)["ok"]["certificate"]
                replay = dict(args, certificate=cert)
                del replay[key], replay["detail"]
                self.assertTrue(wire("check", replay)["ok"]["checked"])
                duplicate = f',"{key}":{json.dumps(override)}'
                for label, reply in [
                    ("override", wire("check", dict(replay, **{key: override}))),
                    ("irrelevant", wire(op, dict(args, **invalid))),
                    ("duplicate", wire(op, args, duplicate)),
                    ("wire output", wire("check", dict(replay, out="COPY"))),
                ]:
                    with self.subTest(case=label):
                        self.assertEqual(reply.get("kind"), "invalid_input")
                        self.assertNotIn("ok", reply)
