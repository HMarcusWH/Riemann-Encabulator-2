"""Campaign recovery, identity, metering and adverse replay controls."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from campaign_archive import ATTEMPTS, admission, manifest, read, store, validate
from campaign_cases import digest, generate, groups
from campaign_v3 import run
from campaign_worker import construct


class Campaign(unittest.TestCase):
    def test_inventory(self):
        dev, held = groups("development"), groups("heldout")
        self.assertEqual((len(dev) * len(ATTEMPTS), len(held) * len(ATTEMPTS)), (13824, 41472))
        self.assertTrue({x[0] for x in dev}.isdisjoint(x[0] for x in held))
        for keys in (dev, held):
            self.assertEqual(len(keys), len(set(keys)))
        raw = [generate(key) for key in dev[:3]]
        self.assertEqual(len({digest(p) for p, _ in raw}), 3)
        self.assertEqual(len({val for _, val in raw}), 1)
        self.assertEqual(len({digest(sorted(zip(p["rows"], p["rhs"]))) for p, _ in raw}), 1)
        with self.assertRaises(ValueError):
            manifest("test", "development", dev + dev[:1])

    def test_tampering(self):
        key = groups("sentinel")[1]
        goal, expected = generate(key)
        body, samples, _ = construct("one", key)
        for record in body["attempts"]:
            if record["status"] != "verified":
                continue
            primary = body["proofs"][record["primary"]]
            with self.assertRaises(ValueError):
                admission(goal, str(int(expected) + 1), record["lane"], primary)
            if "aux" in record:
                with self.assertRaises(ValueError):
                    admission(goal, expected, record["lane"], primary, primary)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "record"
            for change in ("duplicate", "missing", "extra", "meter", "bad_id", "leak"):
                damaged = copy.deepcopy(body)
                entries = damaged["attempts"]
                if change == "duplicate":
                    entries[0] = entries[1]
                elif change == "missing":
                    entries.pop()
                elif change == "extra":
                    damaged["proofs"][digest({})] = {}
                elif change == "meter":
                    entries[-1]["work"] -= 1
                elif change == "leak":
                    next(a for a in entries if a["status"] == "open")["primary"] = entries[-1]["primary"]
                else:
                    entries[0]["id"] = "foreign"
                store(path, damaged, samples, {})
                with self.assertRaises(ValueError, msg=change):
                    validate(path, "one", key)

    @patch("campaign_v3.revision", return_value={"sha": "test", "tree": "test"})
    @patch("campaign_v3.groups", return_value=groups("development")[:10])
    def test_recovery(self, _, revision):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            serial = run(root / "serial", "sentinel", "run", quiet=True)
            for count in (1, 5, 9):
                out = root / str(count)
                part = run(out, "sentinel", "run", 2, stop_after=count, quiet=True)
                self.assertEqual(part["checked"], count * 12)
                self.assertFalse(part["complete"])
                with self.assertRaises(ValueError):
                    run(out, "sentinel", "replay", quiet=True)
                directory = out / "sentinel" / "groups"
                path = next(directory.iterdir())
                path.write_bytes(b"corrupt")
                (directory / "tmp_abcd123").write_bytes(b"abandoned writer")
                resumed = run(out, "sentinel", "run", 1, quiet=True)
                self.assertEqual(resumed["recovered"], 1)
                self.assertEqual(len(list((out / "sentinel" / "quarantine").iterdir())), 2)
                self.assertEqual(resumed["receipts"], serial["receipts"])
                replayed = run(out, "sentinel", "replay", 2, quiet=True)
                self.assertEqual(replayed["receipts"], serial["receipts"])
                self.assertEqual(replayed["checked"], 120)
                self.assertEqual(len(list(directory.iterdir())), 10)
            revision.return_value = {"sha": "other", "tree": "test"}
            with self.assertRaises(ValueError):
                run(out, "sentinel", "run", quiet=True)
            with self.assertRaises(ValueError):
                run(out, "heldout", "run", quiet=True)
            self.assertTrue(read(out / "sentinel" / "verified.json")["complete"])


if __name__ == "__main__":
    unittest.main()
