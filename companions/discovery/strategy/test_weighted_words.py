"""Independent Cartesian expansions and refusal controls for state and stream weights."""
from copy import deepcopy
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from math import prod
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from . import engine, research_budget
from .check import admit, envelope
from .common import Budget, BudgetStop
from .examples.weighted_words import cases
from .test_commuting_words import million_words
from .word_stream import weights


def base():
    return dict(kind="orderedWordSumV1", dimension=2, initial=["7/4", "-5/3"],
                operators=[[["1", "1"], ["0", "1"]], [["1", "0"], ["1", "1"]],
                           [["0", "1/2"], ["-1", "0"]]], masks=[[0, 2], [0, 1, 2], [1, 2]])


def expanded(p):
    """Expand every hidden path of every word, independently of both recurrences."""
    train = p["weightTrain"]
    states = [range(len(layer[0])) for layer in train] + [range(1)]
    for word in product(*(range(len(mask)) for mask in p["masks"])):
        yield str(sum(prod(Q(train[t][k][path[t]][path[t+1]]) for t, k in enumerate(word))
                      for path in product(*states)))


def solve(p, **kw):
    return engine.solve(p, "auto", 2_000_000, 12_288, policy="research", **kw)


def spec(data, count):
    return dict(encoding="rational-lines-v1", order="lexicographic", bytes=len(data),
                count=count, sha256=sha256(data).hexdigest())


class WeightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.path = self.directory / "weights.txt"

    def test_signed_noncommuting_exhaustive(self):
        rng = random.Random(331)
        for widths in [(1, 1, 1, 1), (1, 2, 3, 1), (1, 8, 2, 1), (1, 4, 8, 1)]:
            p = base()
            def scalar():
                return str(Q(rng.randint(-2, 2), rng.randint(1, 5)))
            train = [[[[scalar() for _ in range(widths[t+1])] for _ in range(widths[t])]
                      for _ in mask] for t, mask in enumerate(p["masks"])]
            g = dict(p, weightTrain=train)
            flat = list(expanded(g))
            direct = engine.solve(dict(p, weights=flat), "direct", 2_000_000, 12_288)["result"]
            if max(widths) == 1:
                factors = [[b[0][0] for b in layer] for layer in train]
                self.assertEqual(direct, solve(dict(p, slotWeights=factors))["result"])
            data = "".join(w+"\n" for w in flat).encode()
            self.path.write_bytes(data)
            stream = dict(p, weightStream=spec(data, len(flat)))
            for goal, rule, opts in [(g, "state_sum_words", {}),
                                     (stream, "stream_sum_words", {"weights_file": self.path})]:
                result = solve(goal, **opts)
                self.assertEqual(result["result"], direct)
                evidence = result["evidence"]
                self.assertEqual(evidence["proof"]["rule"], rule)
                cost = result["metrics"]["fresh_admission_work"]
                self.assertEqual(admit(goal, evidence, Budget(cost), **opts)["result"], direct)
                with self.assertRaises(BudgetStop):
                    admit(goal, evidence, Budget(cost-1), **opts)
                total = result["metrics"]["aggregate_work"]
                self.assertEqual(solve(goal, max_total_work=total, **opts)["status"], "verified")
                short = solve(goal, max_total_work=total-1, **opts)
                self.assertEqual(short["status"], "open")
                self.assertNotIn("evidence", short)
                for other in ("ordered_words", "grouped_words", "slot_sum_words"):
                    fake = envelope(goal, {"rule": other, "certificate": {"value": direct["value"]}})
                    with self.assertRaises(ValueError):
                        admit(goal, fake, **opts)
                self.assertEqual(solve(dict(goal, weights=flat), **opts)["status"], "unsupported")
                self.assertEqual(solve(dict(goal, slotWeights=[]), **opts)["status"], "unsupported")

    def test_state_prefix_integrity(self):
        goals = cases(3, self.directory)
        g = goals["train"]
        # The final map erases all states. A correct total alone gives no authority
        # to alter the intermediate contributions.
        g["weightTrain"][-1] = [[["0"] for _ in range(4)] for _ in range(4)]
        e = solve(g)["evidence"]
        self.assertEqual(e["proof"]["certificate"]["value"], ["0", "0"])
        bad = deepcopy(e)
        bad["proof"]["certificate"]["statePrefixes"][0][0][0] = "-1"
        with self.assertRaises(ValueError):
            admit(g, bad)
        modified = deepcopy(g)
        modified["weightTrain"][0][0][0][0] = "2"
        with self.assertRaises(ValueError):
            admit(modified, e)
        with self.assertRaises(ValueError):
            admit(modified, envelope(modified, e["proof"]))
        for t, layer in [(0, []), (0, [[["1"]*9]]*4), (1, [[["1"]]]*4),
                         (2, [[["0", "1"]]*4]*4), (2, [[["0/2"]]*4]*4)]:
            malformed = deepcopy(g)
            malformed["weightTrain"][t] = layer
            self.assertEqual(solve(malformed)["status"], "unsupported")
        self.assertEqual(solve(dict(g, weightStream=goals["stream"]["weightStream"]))["status"],
                         "unsupported")

    def test_stream_integer_meter(self):
        for shared in (False, True):
            total = research_budget.Total(100, stream=True) if shared else None
            stream = research_budget.budget(100, 8, total, stream=True)
            reference = Budget(100, 8)
            for x in (0, -1, 2, Q(-3, 151), 255, 0, 256, Q(1, 257)):
                for meter in (reference, stream):
                    if x in (256, Q(1, 257)):
                        with self.assertRaisesRegex(BudgetStop, "exact rational width cap reached"):
                            meter.mul(x, 1)
                    else:
                        self.assertEqual(meter.mul(x, 1), x)
                self.assertEqual(stream.metrics(), reference.metrics())
                self.assertEqual(stream.peak_numerator_bits, reference.peak_numerator_bits)
                self.assertEqual(stream.peak_denominator_bits, reference.peak_denominator_bits)
                if shared:
                    self.assertEqual(total.remaining, 100 - reference.work)

    def test_integer_record_boundaries(self):
        # Include LF in the 64-byte metering threshold. Exercise cache eviction
        # and both signed endpoints of the input digit cap.
        records = [str(x) for x in range(-130, 131)]
        records += ["0", "1"*62, "1"*63, "1"*256, "-"+"1"*256, "-3/5"]
        data = "".join(x+"\n" for x in records).encode()
        self.path.write_bytes(data)
        meter = research_budget.StreamBudget()
        with weights(spec(data, len(records)), self.path, meter) as read:
            for x in records:
                self.assertEqual(read(), Q(x))
        self.assertEqual(meter.work, sum(1 + (len(x)+1)//64 for x in records))
        self.assertEqual(meter.peak_numerator_bits, int("1"*256).bit_length())
        self.assertEqual(meter.peak_denominator_bits, 3)
        for text in ("+1", "-0", "01", " 1", "1_2", "-"+"1"*257):
            data = (text+"\n").encode()
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                with weights(spec(data, 1), self.path, meter) as read:
                    read()

    def test_stream_binding_and_refusals(self):
        g = cases(3, self.directory)["stream"]
        self.assertEqual(solve(g)["status"], "unsupported")
        # A missing file must reach shape validation even above the ordinary work cap.
        for total in (None, 50_000_000):
            refusal = engine.solve(g, "auto", 10_000_001, 12_288, policy="research",
                                   max_total_work=total)
            self.assertEqual(refusal["status"], "unsupported")
            self.assertIn("--weights-file", refusal["reason"])
        self.assertEqual(solve(base(), weights_file=self.path)["status"], "unsupported")
        known = solve(g, weights_file=self.path)["evidence"]
        changed = deepcopy(known)
        changed["proof"]["certificate"]["split"] = True
        with self.assertRaises(ValueError):
            admit(g, changed, weights_file=self.path)
        with self.assertRaises(ValueError):
            admit(g, known)
        for update in (dict(count=63), dict(bytes=2**26+1), dict(order="reversed"),
                       dict(sha256="0"*63+"Z"), dict(path="weights.txt"), dict(encoding="v2")):
            goal = dict(g, weightStream=dict(g["weightStream"], **update))
            self.assertEqual(solve(goal, weights_file=self.path)["status"], "unsupported")
        stale = research_budget.knowledge(g, known, "research")
        self.assertEqual(solve(g, weights_file=self.path, knowledge=stale)["trace"][-1]["route"],
                         "research_replay")
        old = self.path.read_bytes()
        for data in (old+b"1\n", old[:-1], b"1"+old[1:]):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                admit(g, known, weights_file=self.path)
            self.assertNotIn("evidence", solve(g, weights_file=self.path, knowledge=stale))
        for line in (b"1", b"2/4\n", b"0\r\n", b"1\n1\n", b"00\n", b"\xff\n", b"1"*257+b"\n"):
            data = b"1\n"*63+line
            self.path.write_bytes(data)
            matching = dict(g, weightStream=spec(data,64))
            with self.assertRaises(ValueError):
                admit(matching, envelope(matching, known["proof"]), weights_file=self.path)

    def test_full_state_route_and_old_identity(self):
        g = cases(10, self.directory)["train"]
        run = solve(g)
        self.assertEqual(run["result"]["value"], ["1080874", "731879"])
        self.assertEqual(len(run["evidence"]["proof"]["certificate"]["statePrefixes"]), 9)
        self.assertEqual(solve(million_words())["metrics"]["aggregate_work"], 1075)

    def test_cli_and_retention(self):
        home = Path(__file__).resolve().parents[1]
        for kind,g in cases(1, self.directory).items():
            goal = self.directory / (kind+".json")
            proof = self.directory / (kind+".proof")
            goal.write_text(json.dumps(g), encoding="ascii")
            opts = ["--weights-file", self.path] if kind == "stream" else []
            run = json.loads(subprocess.check_output([sys.executable, "-B", home/"strategy_cli.py",
                goal, "--write-evidence", proof, *opts]))
            replay = json.loads(subprocess.check_output([sys.executable, "-B", home/"strategy_check.py",
                goal, proof, *opts]))
            self.assertEqual(replay["result"], run["result"])
            self.assertEqual(run["status"], "verified")
            self.assertEqual(replay["status"], "accepted")
            with self.assertRaises(ValueError):
                research_budget.retained(g, dict(research_budget.knowledge(g, run["evidence"], "research"),
                                        checker="weighted-word-sum/1"), "research", Budget())


if __name__ == "__main__":
    unittest.main()
