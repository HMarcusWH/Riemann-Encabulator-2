"""Certified linear algebra through the MCP layer: pilot fixtures, digests and refusals."""

import asyncio
from fractions import Fraction
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest

from pydantic import ValidationError

from encabulator_mcp import linear, registry, worker
from encabulator_mcp.bridge import native
from encabulator_mcp.failures import Code, ToolFailure

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "qa/integration/beilinson-soule"
_SPEC = importlib.util.spec_from_file_location("check_linear", ROOT / "verification/check_linear.py")
independent = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(independent)


def call(name, **args):
    params = registry.model(name).model_validate(args, strict=True)
    return registry.TOOLS[name](**params.model_dump(exclude_unset=True))


def load(name):
    return json.loads((FIXTURES / name).read_bytes())


def dense(m):
    a = [[Fraction(0)] * m["columns"] for _ in range(m["rows"])]
    for i, j, v in m["entries"]:
        a[i][j] = Fraction(v)
    return a


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "needs the native executable")
class Linear(unittest.TestCase):
    def test_kernel_dimension_boundaries_and_original_input_replay(self):
        for rows, cols, entries, rank in (
            (0, 0, [], 0), (2, 0, [], 0), (0, 3, [], 0),
            (2, 2, [[0, 0, 1], [1, 1, 1]], 2),
            (2, 2, [[0, 0, 1], [1, 0, 2]], 1),
        ):
            matrix = dict(rows=rows, columns=cols, entries=entries)
            for args in ({}, {"modulus": 5}):
                with self.subTest(matrix=matrix, field=args):
                    result = call("linear_kernel", matrix=matrix, detail=True, **args)
                    self.assertEqual((result["rank"], result["kernel_dimension"]),
                                     (rank, cols - rank))
                    cert = result["certificate"]
                    self.assertEqual(independent.check(cert, matrix=matrix)["rank"], rank)
                    self.assertEqual(call("linear_check", certificate=cert,
                                          matrix=matrix)["replay"]["rank"], rank)
                    if not args:
                        self.assertEqual(len(cert["certificate"]["kernel"]["vectors"]), cols - rank)
                        cert["certificate"]["kernel"] = None
                        with self.assertRaises(ToolFailure):
                            call("linear_check", certificate=cert, matrix=matrix)

    def test_pilot_fixtures_reproduce_the_research_numbers(self):
        manifest = load("manifest.json")
        self.assertEqual(len(manifest["cases"]), 6)
        for case in manifest["cases"]:
            with self.subTest(case=case["id"]):
                J, S = load(case["J"]["file"]), load(case["S"]["file"])
                for m, meta in ((J, case["J"]), (S, case["S"])):
                    raw = (FIXTURES / meta["file"]).read_bytes().rstrip(b"\n")
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), meta["sha256"])
                old = load(case["old_columns"]["file"])
                result = call("linear_gap", J=J, S=S, old_columns=old)
                want = case["expected"]
                self.assertEqual(result["J_sha256"], case["J"]["sha256"])
                self.assertEqual(result["S_sha256"], case["S"]["sha256"])
                for key, field in (("rank_J", "rank_J"), ("kernel_J", "kernel_J"), ("rank_S", "rank_S"),
                                   ("gap", "gap"), ("inherited", "inherited"), ("new", "new")):
                    self.assertEqual(result[key], want[field], key)
                self.assertTrue(result["verified"])
                self.assertLess(len(json.dumps(result)), 2048)
                rank = call("linear_rank", matrix=J)
                self.assertEqual(rank["rank"], want["rank_J"])

    def test_detail_certificates_replay_and_bind_their_inputs(self):
        J, S = load("elliptic-d4-J.json"), load("elliptic-d4-S.json")
        old = load("elliptic-d4-old.json")
        full = call("linear_gap", J=J, S=S, old_columns=old, detail=True)
        cert = full["certificate"]
        again = call("linear_check", certificate=cert, J=J, S=S, old_columns=old)
        self.assertEqual(again["replay"], {"gap": 1, "inherited": 1, "new": 0})
        self.assertEqual(again["certificate_sha256"], full["certificate_sha256"])
        # The representative of the inherited class lies on old columns and in ker J.
        rep = cert["certificate"]["split"]["inherited"]["representatives"][0]
        self.assertTrue({i for i, _ in rep} <= set(old))
        a = dense(J)
        z = {i: Fraction(v) for i, v in rep}
        self.assertTrue(all(sum(row[i] * v for i, v in z.items()) == 0 for row in a))
        tampered = json.loads(json.dumps(cert))
        tampered["certificate"]["split"]["inherited"]["functionals"][0][0][1] = "12345"
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=tampered, J=J, S=S, old_columns=old)
        self.assertEqual(caught.exception.code, Code.REJECTED)
        other = load("elliptic-d5-J.json")
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=cert, J=other, S=S, old_columns=old)
        self.assertEqual(caught.exception.code, Code.REJECTED)

    def test_independent_python_checker_agrees(self):
        for case in load("manifest.json")["cases"]:
            with self.subTest(case=case["id"]):
                J, S = load(case["J"]["file"]), load(case["S"]["file"])
                old = load(case["old_columns"]["file"])
                full = call("linear_gap", J=J, S=S, old_columns=old, detail=True)
                cert = full["certificate"]
                self.assertEqual(independent.sha256(cert), full["certificate_sha256"])
                replay = independent.check(cert, matrix=J, second=S, old_columns=old)
                self.assertEqual(replay, full["replay"])
                for path in (("J", "rank"), ("S", "rank"), ("gap",)):
                    bad = json.loads(json.dumps(cert))
                    node = bad["certificate"]
                    for key in path[:-1]:
                        node = node[key]
                    node[path[-1]] += 1
                    with self.assertRaises(independent.Rejected):
                        independent.check(bad, matrix=J, second=S, old_columns=old)
                    with self.assertRaises(ToolFailure):
                        call("linear_check", certificate=bad, J=J, S=S, old_columns=old)
        J = load("elliptic-d4-J.json")
        for args in ({}, {"modulus": 2}):
            full = call("linear_kernel", matrix=J, detail=True, **args)
            self.assertEqual(independent.check(full["certificate"], matrix=J)["rank"], full["rank"])
        # Dense transforms of the pilot span matrices exceed the reply budget.
        S = load("encoder2-control-d3-S.json")
        self.assertIn("certificate_omitted", call("linear_smith", matrix=S, detail=True))
        example = registry.example("linear_smith")["matrix"]
        smith = call("linear_smith", matrix=example, detail=True)
        self.assertEqual(independent.check(smith["certificate"], matrix=example), {"rank": 3})
        bad = json.loads(json.dumps(smith["certificate"]))
        bad["certificate"]["invariants"] = ["2", "12", "6"]
        with self.assertRaises(independent.Rejected):
            independent.check(bad, matrix=example)

    def test_prime_fields_smith_and_solve(self):
        J = load("elliptic-d4-J.json")
        self.assertEqual(call("linear_rank", matrix=J, modulus=2)["rank"], 54)
        self.assertEqual(call("linear_rank", matrix=J, modulus=(1 << 61) - 1)["rank"], 56)
        with self.assertRaises(ToolFailure) as caught:
            call("linear_rank", matrix=J, modulus=4)
        self.assertEqual(caught.exception.code, Code.INVALID)
        smith = call("linear_smith", matrix=load("encoder2-control-d3-S.json"))
        self.assertEqual((smith["rank"], smith["torsion"]), (105, ["2"]))
        m = {"rows": 2, "columns": 2, "entries": [[0, 0, 2], [1, 1, "1/3"]]}
        solved = call("linear_solve", matrix=m, rhs={"length": 2, "entries": [[0, 1]]}, detail=True)
        self.assertEqual(solved["certificate"]["certificate"]["solution"], [[0, "1/2"]])
        with self.assertRaises(ToolFailure) as caught:
            call("linear_smith", matrix=m)
        self.assertEqual(caught.exception.code, Code.INVALID)

    def test_refusals_are_typed(self):
        for bad in ({"rows": 1, "columns": 1, "entries": [[0, 0, 0]]},
                    {"rows": 1, "columns": 1, "entries": [[0, 1, 1]]},
                    {"rows": 2, "columns": 1, "entries": [[1, 0, 1], [0, 0, 1]]},
                    {"rows": 1, "columns": 1, "entries": [[0, 0, "2/4"]]}):
            with self.subTest(bad=bad), self.assertRaises((ToolFailure, ValueError)) as caught:
                call("linear_rank", matrix=bad)
            if isinstance(caught.exception, ToolFailure):
                self.assertEqual(caught.exception.code, Code.INVALID)
        with self.assertRaises(ToolFailure) as caught:
            native("linear", "rank", {"matrix": load("elliptic-d5-J.json"), "work": 1000}, timeout=30)
        self.assertEqual(caught.exception.code, Code.LIMIT)
        nonzero = {"rows": 1, "columns": 2, "entries": [[0, 0, 1]]}
        with self.assertRaises(ToolFailure) as caught:
            call("linear_gap", J=nonzero, S={"rows": 2, "columns": 1, "entries": [[0, 0, 1]]})
        self.assertEqual(caught.exception.code, Code.INVALID)

    def test_examples_and_reply_budget(self):
        for name in sorted(set(linear.EXAMPLES) - {"linear_support", "linear_program"}):
            with self.subTest(name=name):
                result = call(name, **registry.example(name))
                if name == "linear_program_batch":
                    self.assertEqual(len(result["results"]), len(registry.example(name)["items"]))
                    self.assertTrue(all(row["verified"] for row in result["results"]))
                    continue
                self.assertTrue(result["verified"])
                if not registry.example(name).get("detail"):
                    self.assertLess(len(json.dumps(result)), 2048)


def has_scipy():
    return importlib.util.find_spec("scipy") is not None


REDUCTION = FIXTURES / "reduction"


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "needs the native executable")
class Reduce(unittest.TestCase):
    """Issue #52 R1: batch reduction through MCP, the worker and the independent checker."""

    def case(self, name):
        manifest = json.loads((REDUCTION / "manifest.json").read_bytes())
        case = next(c for c in manifest["cases"] if c["id"] == name)
        S, T = (json.loads((REDUCTION / case[k]["file"]).read_bytes()) for k in ("S", "T"))
        S.pop("format"), T.pop("format")
        return case, S, T

    def test_two_row_and_graph_examples(self):
        for name in ("exterior-row", "exterior-row-closed", "dual-update", "square-diagonal", "annulus"):
            case, S, T = self.case(name)
            with self.subTest(case=name):
                reply = call("linear_reduce", S=S, T=T, detail=True)
                self.assertTrue(reply["verified"])
                self.assertEqual({k: reply[k] for k in case["expected"]}, case["expected"])
                self.assertEqual(reply["individually_obstructed"],
                                 T["columns"] - len(case["expected"]["reducible_targets"]))
                certificate = reply["certificate"]
                self.assertEqual(call("linear_check", certificate=certificate, S=S, T=T)["replay"],
                                 independent.check(certificate, matrix=S, second=T))
                worker_reply = asyncio.run(worker.execute("linear_check", {"certificate": certificate, "S": S, "T": T}))
                self.assertEqual(worker_reply["replay"]["residual_dimension"], case["expected"]["residual_dimension"])
                # The stored native certificate and the fresh one both replay; witnesses may differ.
                stored = json.loads((REDUCTION / case["certificate"]["file"]).read_bytes())
                self.assertEqual(call("linear_check", certificate=stored, S=S, T=T)["replay"]["residual_dimension"],
                                 case["expected"]["residual_dimension"])

    def test_negatives_and_operand_rules(self):
        case, S, T = self.case("exterior-row-closed")
        stale = json.loads((REDUCTION / case["negative"][0]["file"]).read_bytes())
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=stale, S=S, T=T)
        self.assertEqual(caught.exception.code, Code.REJECTED)
        with self.assertRaises(ToolFailure) as caught:
            asyncio.run(worker.execute("linear_check", {"certificate": stale, "S": S, "T": T}))
        self.assertEqual(caught.exception.code, Code.REJECTED)
        good = call("linear_reduce", S=S, T=T, detail=True)["certificate"]
        for extra in ({"matrix": S}, {"J": S}, {"rhs": [1, 0]}):
            with self.subTest(extra=list(extra)), self.assertRaises(ToolFailure) as caught:
                call("linear_check", certificate=good, S=S, T=T, **extra)
            self.assertEqual(caught.exception.code, Code.INVALID)
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", **registry.example("linear_check"), T=T)
        self.assertEqual(caught.exception.code, Code.INVALID)
        # Swapping S and T asks a different question.
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=good, S=T, T=S)
        self.assertEqual(caught.exception.code, Code.REJECTED)
        with self.assertRaises(ToolFailure) as caught:
            call("linear_reduce", S=S, T={"rows": 3, "columns": 1, "entries": []})
        self.assertEqual(caught.exception.code, Code.INVALID)

    def test_split_window_and_budget(self):
        case, S, T = self.case("split-r12")
        reply = call("linear_reduce", S=S, T=T)
        self.assertEqual((reply["residual_dimension"], reply["reducible_targets"], reply["relations"]), (5, [], 912))
        self.assertEqual((reply["S_sha256"], reply["T_sha256"]), (case["S"]["sha256"], case["T"]["sha256"]))
        # A refused work budget leaves the question open with a typed limit.
        with self.assertRaises(ToolFailure) as caught:
            native("linear", "reduce", {"S": S, "T": T, "work": 1000}, timeout=60)
        self.assertEqual(caught.exception.code, Code.LIMIT)


ODD_SUMS = FIXTURES / "odd-sums"


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "needs the native executable")
class BlockQuotient(unittest.TestCase):
    """B1: the issue's first example, its controls and the odd nine-sum system."""

    def example(self, **change):
        args = dict(registry.example("linear_block_quotient"))
        args.update(change)
        return args

    def both(self, reply, args):
        """The native and the independent replay agree on a fresh certificate."""
        certificate = reply["certificate"]
        inputs = {k: args[k] for k in ("J", "S", "blocks", "representative", "charged_columns") if k in args}
        native_replay = call("linear_check", certificate=certificate, **inputs)["replay"]
        self.assertEqual(native_replay, independent.check(
            certificate, matrix=args["J"], second=args["S"], blocks=args["blocks"],
            representative=args.get("representative"), charged_columns=args.get("charged_columns")))
        return certificate

    def test_first_example_and_its_controls(self):
        args = self.example()
        reply = call("linear_block_quotient", **args)
        self.assertEqual((reply["status"], reply["rank_W"], reply["gap"], reply["delivery"]), ("certified", 1, 1, "inline"))
        self.assertEqual(reply["scope"], "original_slots_mod_supplied_moves")
        self.assertEqual((reply["fixed_class"]["objective"], reply["nonzero_class"]["objective"]), (2, 2))
        body = self.both(reply, args)["certificate"]
        self.assertEqual(body["fixed_class"]["totals"], [[0, "1"], [1, "1"]])
        self.assertEqual(body["fixed_class"]["solution"], [[0, "1"], [2, "1"]])
        self.assertEqual(body["fixed_class"]["move_coefficients"], [[0, "1"], [1, "-1"]])
        charged = self.example(charged_columns=[0, 1, 2])
        reply = call("linear_block_quotient", **charged)
        self.assertEqual((reply["fixed_class"]["objective"], reply["fixed_class"]["support"]), (1, 2))
        self.assertEqual(self.both(reply, charged)["certificate"]["fixed_class"]["solution"], [[0, "1"], [3, "1"]])
        free = self.example(charged_columns=[])
        reply = call("linear_block_quotient", **free)
        self.assertEqual((reply["fixed_class"]["objective"], reply["nonzero_class"]["objective"]), (0, 0))
        self.both(reply, free)
        zero = self.example(representative=[1, -1, 0, 0])
        reply = call("linear_block_quotient", **zero)
        self.assertEqual(reply["fixed_class"], {"status": "optimal", "objective": 0, "lower_bound": 0, "support": 0,
                                                "charged_support": 0, "active_blocks": 0, "is_zero_class": True})
        self.assertEqual(reply["nonzero_class"]["objective"], 2)
        self.both(reply, zero)
        structure = self.example(representative=None, detail=False)
        reply = call("linear_block_quotient", **structure)
        self.assertEqual((reply["fixed_class"], reply["delivery"]), ({"status": "not_requested"}, "summary"))
        # The zero boundary: gap 2, the fixed class still optimal, every nonzero class open.
        flat = self.example(J={"rows": 1, "columns": 4, "entries": []})
        reply = call("linear_block_quotient", **flat)
        self.assertEqual((reply["gap"], reply["fixed_class"]["objective"], reply["nonzero_class"]["status"]),
                         (2, 2, "open"))
        self.both(reply, flat)

    def test_signed_weights(self):
        args = self.example(
            J={"rows": 1, "columns": 4, "entries": [[0, 0, "1"], [0, 1, "-2"], [0, 2, "-1"], [0, 3, "-1"]]},
            S={"rows": 4, "columns": 2, "entries": [[0, 0, "2"], [1, 0, "1"], [2, 1, "1"], [3, 1, "-1"]]},
            blocks={"format": "encabulator/block-partition-v1", "count": 2, "block_of": [0, 0, 1, 1],
                    "weights": ["1", "-2", "1", "1"]},
            representative=[3, 1, 1, 0])
        reply = call("linear_block_quotient", **args)
        self.assertEqual((reply["gap"], reply["fixed_class"]["objective"]), (1, 2))
        self.assertEqual(self.both(reply, args)["certificate"]["fixed_class"]["totals"], [[0, "1"], [1, "1"]])

    def test_declined_compressions_and_refusals(self):
        for S in ({"rows": 4, "columns": 1, "entries": [[0, 0, "1"], [1, 0, "-1"]]},
                  {"rows": 4, "columns": 2, "entries": [[0, 0, "1"], [0, 1, "1"], [1, 0, "-1"], [1, 1, "-1"]]}):
            reply = call("linear_block_quotient", **self.example(S=S))
            self.assertEqual((reply["status"], reply["gap"], reply["rank_W"]), ("not_applicable", 2, None))
            self.assertEqual(reply["fixed_class"]["status"], "open")
            self.assertEqual(reply["certificate"]["kind"], "gap")
        noncycle = self.example(representative=[1, 0, 0, 0])
        for bad in (noncycle, self.example(representative=[1, 0, 0]),
                    self.example(charged_columns=[2, 1]), self.example(charged_columns=[4]),
                    self.example(blocks={"format": "encabulator/block-partition-v1", "count": 3,
                                         "block_of": [0, 0, 1, 1], "weights": ["1", "1", "1", "1"]})):
            with self.assertRaises(ToolFailure) as caught:
                call("linear_block_quotient", **bad)
            self.assertEqual(caught.exception.code, Code.INVALID)
        partition = self.example()["blocks"]
        # The strict schema refuses these before any native call.
        for bad in (self.example(blocks=dict(partition, weights=["1", "1", "0", "1"])),
                    self.example(blocks=dict(partition, weights=[1, 1, 1, 1])),
                    self.example(blocks=dict(partition, weights=["1", "1", "2/4", "1"])),
                    self.example(blocks=dict(partition, block_of=[0, 0, True, 1])),
                    self.example(blocks=dict(partition, note=1)),
                    self.example(charged_columns=[True]),
                    dict(self.example(), matrix=partition)):
            with self.assertRaises(ValueError):
                call("linear_block_quotient", **bad)
        good = call("linear_block_quotient", **self.example())["certificate"]
        args = self.example()
        inputs = {k: args[k] for k in ("J", "S", "blocks", "representative")}
        for extra in ({"matrix": args["J"]}, {"rhs": [1]}, {"T": args["S"]}, {"old_columns": [0]}):
            with self.subTest(extra=list(extra)), self.assertRaises(ToolFailure) as caught:
                call("linear_check", certificate=good, **inputs, **extra)
            self.assertEqual(caught.exception.code, Code.INVALID)
        for change in ({"representative": None}, {"charged_columns": [0, 1, 2]}, {"charged_columns": []}):
            with self.subTest(change=change), self.assertRaises(ToolFailure) as caught:
                call("linear_check", certificate=good, **{k: v for k, v in dict(inputs, **change).items()
                                                          if v is not None})
            self.assertEqual(caught.exception.code, Code.REJECTED)
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", **registry.example("linear_check"), blocks=args["blocks"])
        self.assertEqual(caught.exception.code, Code.INVALID)
        worker_reply = asyncio.run(worker.execute("linear_check", dict(inputs, certificate=good)))
        self.assertEqual(worker_reply["replay"]["gap"], 1)

    def test_odd_nine_sum_system(self):
        args = {name: json.loads((ODD_SUMS / f"{name}.json").read_bytes()) for name in ("J", "S", "blocks", "representative")}
        for m in (args["J"], args["S"]):
            m.pop("format", None)
        reply = call("linear_block_quotient", **args, detail=True)
        self.assertEqual((reply["rank_W"], reply["gap"], reply["fixed_class"]["objective"],
                          reply["nonzero_class"]["objective"]), (28, 1, 20, 20))
        stored = json.loads((ODD_SUMS / "block-quotient-odd.json").read_bytes())
        self.assertEqual(reply["certificate"], stored)
        self.assertEqual(reply["certificate_sha256"], independent.sha256(stored))


class Exact(unittest.TestCase):
    """The Python-side tools: minimum support and exact linear programs."""

    def test_campaign22_minimum_support_with_exhaustion(self):
        manifest = load("campaign22-support.json")
        D, z = load(manifest["matrix"]["file"]), load(manifest["target"])
        self.assertEqual(hashlib.sha256((FIXTURES / manifest["matrix"]["file"]).read_bytes()).hexdigest(),
                         manifest["matrix"]["sha256"])
        D.pop("format")
        result = call("linear_support", matrix=D, target=z, detail=True)
        expected = manifest["expected"]
        self.assertEqual(result["support"], expected["support"])
        self.assertEqual(result["counts"], expected["counts"][:3])
        self.assertTrue(result["verified"])
        certificate = result["certificate"]
        self.assertEqual(independent.check(certificate, matrix=load(manifest["matrix"]["file"]), target=z)["size"], 4)
        # Every record matters: dropping or changing one is rejected.
        self.assertEqual({r[0] for r in certificate["certificate"]["exhaustion"]}, {"single"})
        for change in ("drop", "row", "kind"):
            altered = json.loads(json.dumps(certificate))
            records = altered["certificate"]["exhaustion"]
            if change == "drop":
                records.pop()
            elif change == "row":
                k = next(i for i, r in enumerate(records) if r[0] == "single")
                records[k] = ["single", records[k][1] + 1]
            else:
                records[0] = ["span", []]
            with self.subTest(change=change), self.assertRaises(ToolFailure) as caught:
                call("linear_check", certificate=altered, matrix=D, target=z)
            self.assertEqual(caught.exception.code, Code.REJECTED)
        replay = call("linear_check", certificate=certificate, matrix=D, target=z)
        self.assertEqual(replay["replay"]["subsets_checked"], sum(expected["counts"][:3]))

    def test_span_records(self):
        D = {"rows": 2, "columns": 4, "entries": [[0, 0, 1], [0, 1, 1], [0, 3, 1], [1, 2, 1], [1, 3, 1]]}
        result = call("linear_support", matrix=D, target=[1, 1, 1, 0], detail=True)
        self.assertEqual(result["support"], [0, 2, 3])
        records = result["certificate"]["certificate"]["exhaustion"]
        self.assertIn(["span", [[0, "1"]]], records)
        altered = json.loads(json.dumps(result["certificate"]))
        k = records.index(["span", [[0, "1"]]])
        altered["certificate"]["exhaustion"][k] = ["span", [[0, "2"]]]
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=altered, matrix=D, target=[1, 1, 1, 0])
        self.assertEqual(caught.exception.code, Code.REJECTED)
        weights = json.loads(json.dumps(result["certificate"]))
        weights["certificate"]["weights"][0][1] = "2"
        with self.assertRaises(ToolFailure):
            call("linear_check", certificate=weights, matrix=D, target=[1, 1, 1, 0])

    def test_forged_minimum_is_rejected_in_every_replay_path(self):
        """Issue #52 U1: D = [[1,1,1]], z = (1,0,0) has minimum support 2, not 3."""
        D = {"rows": 1, "columns": 3, "entries": [[0, 0, 1], [0, 1, 1], [0, 2, 1]]}
        z = [1, 0, 0]
        true = call("linear_support", matrix=D, target=z, detail=True)
        self.assertEqual((true["support"], true["counts"]), ([0, 1], [1]))
        self.assertEqual(call("linear_check", certificate=true["certificate"], matrix=D, target=z)["replay"]["size"], 2)
        forged = json.loads(json.dumps(true["certificate"]))
        forged["certificate"].update(support=[0, 1, 2], weights=[[0, "2"], [1, "-1"], [2, "-1"]],
                                     exhaustion=[["single", 0], ["single", None], ["single", None]], counts=[1, 2])
        variants = {"null_rows": forged}
        for name, exhaustion in {"boolean_row": [["single", False]], "trailing_null": [["single", 0], None]}.items():
            v = json.loads(json.dumps(true["certificate"]))
            v["certificate"]["exhaustion"] = exhaustion
            variants[name] = v
        boolean_counts = json.loads(json.dumps(true["certificate"]))
        boolean_counts["certificate"]["counts"] = [True]
        variants["boolean_counts"] = boolean_counts
        for name, certificate in variants.items():
            with self.subTest(path="mcp", variant=name), self.assertRaises(ToolFailure) as caught:
                call("linear_check", certificate=certificate, matrix=D, target=z)
            self.assertEqual(caught.exception.code, Code.REJECTED)
            with self.subTest(path="worker", variant=name), self.assertRaises(ToolFailure) as caught:
                asyncio.run(worker.execute("linear_check", {"certificate": certificate, "matrix": D, "target": z}))
            self.assertEqual(caught.exception.code, Code.REJECTED)
            if name == "null_rows":
                self.assertIn("3 is a feasible upper bound", str(caught.exception))
            with self.subTest(path="standalone", variant=name), self.assertRaises(independent.Rejected):
                independent.check(certificate, matrix=D, target=z)
        # The forged vector itself checks, so the rejection keeps its size as a feasible upper bound.
        with self.assertRaises(independent.Rejected) as caught:
            independent.check(forged, matrix=D, target=z)
        self.assertEqual(caught.exception.upper_bound, 3)
        self.assertIn("feasible upper bound", str(caught.exception))
        self.assertEqual(asyncio.run(worker.execute("linear_check", {"certificate": true["certificate"],
                                                                      "matrix": D, "target": z}))["replay"]["size"], 2)

    def test_small_support_and_refusal(self):
        result = call("linear_support", **registry.example("linear_support"))
        self.assertEqual((result["support"], result["size"]), ([0, 1, 2], 3))
        with self.assertRaises(ToolFailure) as caught:
            call("linear_support", **registry.example("linear_support"), max_size=2)
        self.assertEqual(caught.exception.code, Code.LIMIT)
        # A column without rows that meets the target is a support of size one.
        alone = call("linear_support", matrix={"rows": 1, "columns": 2, "entries": [[0, 0, 1]]}, target=[1, 1])
        self.assertEqual(alone["support"], [1])

    @unittest.skipUnless(has_scipy(), "needs SciPy HiGHS")
    def test_programs_with_hundreds_of_columns(self):
        fixture = json.loads((ROOT / "qa/integration/linear-program/transport-360.json").read_bytes())
        args = {k: fixture[k] for k in ("objective", "rhs", "constraints")}
        result = call("linear_program", **args, detail=True)
        self.assertEqual((result["status"], result["value"]), ("optimal", fixture["certificate"]["value"]))
        self.assertTrue(result["proof"]["established"])
        self.assertIn("certificate_omitted", result) if result["certificate_bytes"] > 384 * 1024 else None
        certificate = result["certificate"]
        self.assertEqual(independent.check(certificate, matrix=args["constraints"], rhs=args["rhs"],
                                           objective=args["objective"])["value"], fixture["certificate"]["value"])
        cheaper = dict(args, objective=["0"] + args["objective"][1:])
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=certificate, matrix=args["constraints"], rhs=args["rhs"],
                 objective=cheaper["objective"])
        self.assertEqual(caught.exception.code, Code.REJECTED)
        example = call("linear_program", **registry.example("linear_program"))
        self.assertEqual((example["status"], example["value"]), ("optimal", "1"))
        infeasible = call("linear_program", objective=[1, 1], rhs=[1, -1],
                          constraints={"rows": 2, "columns": 2, "entries": [[0, 0, 1], [0, 1, 1], [1, 0, 1], [1, 1, 1]]},
                          detail=True)
        self.assertEqual(infeasible["status"], "infeasible")
        self.assertTrue(infeasible["proof"]["established"])
        # U2: the third outcome. A zero column with negative cost is unbounded at once.
        empty = call("linear_program", objective=[-1], rhs=[0], constraints={"rows": 1, "columns": 1, "entries": []})
        self.assertEqual((empty["status"], empty["proof"]["established"]), ("unbounded", True))
        self.assertIn("delivery", result["proof"])
        self.assertEqual(result["proof"]["delivery"]["status"],
                         "inline" if result["proof"]["delivery"].get("bytes", 0) <= 384 * 1024 else "offline")

    def test_linear_failures_reach_the_client_typed(self):
        """A no-hit support search and a refused replay return typed failures through the service.

        Before 2026-12-26 both carried plain-string alternatives, and ToolFailure.result raised
        TypeError inside Service.dispatch instead of returning the failure.
        """
        import asyncio
        from encabulator_mcp.service import Service
        row = {"rows": 1, "columns": 3, "entries": [[0, 0, 1], [0, 1, 1], [0, 2, 1]]}

        async def dispatch(name, arguments):
            return await Service().dispatch("tools/call", {"name": name, "arguments": arguments})
        out = asyncio.run(dispatch("linear_support", {"matrix": row, "target": [1, 1, 1], "max_size": 2}))
        self.assertTrue(out["isError"])
        self.assertEqual(out["structuredContent"]["code"], Code.LIMIT)
        self.assertIn("linear_exclude", out["structuredContent"]["message"])
        with self.assertRaises(TypeError):
            ToolFailure(Code.LIMIT, "x", alternatives=["free advice"])

    def test_exclusion_route(self):
        """U5: linear_exclude reports excluded_through, hit or open, and linear_check replays its record."""
        row = {"rows": 1, "columns": 3, "entries": [[0, 0, 1], [0, 1, 1], [0, 2, 1]]}
        out = call("linear_exclude", matrix=row, target=[1, 1, 1], through_size=2, detail=True)
        self.assertEqual((out["status"], out["excluded_through"]), ("excluded_through", 2))
        body = out["certificate"]["certificate"]
        self.assertEqual(body["levels"][1]["span_exceptions"], [[0, [[0, "1"]]], [1, [[0, "1"]]], [2, [[0, "1"]]]])
        self.assertIn("larger supports are not addressed", out["scope"])
        replay = call("linear_check", certificate=out["certificate"], matrix=row, target=[1, 1, 1])
        self.assertEqual(replay["replay"]["subsets_checked"], 6)
        broken = json.loads(json.dumps(out["certificate"]))
        del broken["certificate"]["levels"][1]["span_exceptions"][1]
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=broken, matrix=row, target=[1, 1, 1])
        self.assertEqual(caught.exception.code, Code.REJECTED)
        # The legacy route keeps its no-hit refusal; the new route turns the same search into a record.
        with self.assertRaises(ToolFailure) as caught:
            call("linear_support", matrix=row, target=[1, 1, 1], max_size=2)
        self.assertEqual(caught.exception.code, Code.LIMIT)

    def test_exclusion_agrees_with_linear_support(self):
        entries = sorted([[i, i, 1] for i in range(27)] + [[i, 27, 1] for i in range(4)])
        matrix = {"rows": 27, "columns": 28, "entries": entries}
        support = call("linear_support", matrix=matrix, target=[1] * 28, max_size=5)
        through4 = call("linear_exclude", matrix=matrix, target=[1] * 28, through_size=4)
        self.assertEqual([lv["eligible"] for lv in through4["levels"]], support["counts"])
        self.assertEqual(through4["certificate_bytes"] < 1000, True)
        hit = call("linear_exclude", matrix=matrix, target=[1] * 28, through_size=5)
        self.assertEqual((hit["status"], hit["support"], hit["excluded_through"]), ("hit", support["support"], 4))

    def test_exclusion_stops_cooperatively(self):
        """Work, time and size budgets each leave the last completed level, never a false exclusion."""
        from encabulator_mcp.linear import _exclude_core
        entries = sorted([[i, i, 1] for i in range(27)] + [[i, 27, 1] for i in range(4)])
        matrix = {"rows": 27, "columns": 28, "entries": entries}
        _, work = _exclude_core(matrix, [1] * 28, 5, False, work=1000)
        self.assertEqual((work["status"], work["excluded_through"], work["stopped"]["reason"]), ("open", 2, "work"))
        _, late = _exclude_core(matrix, [1] * 28, 5, False, seconds=0)
        self.assertEqual((late["status"], late["stopped"]["reason"]), ("open", "time"))
        self.assertEqual(late["excluded_through"], 1)
        row = {"rows": 1, "columns": 40, "entries": [[0, j, 1] for j in range(40)]}
        _, big = _exclude_core(row, [1] * 40, 3, False, size_limit=2000)
        self.assertEqual((big["status"], big["excluded_through"], big["stopped"]["reason"]), ("open", 1, "bytes"))
        for result in (work, late, big):
            self.assertIn("not decided", result["scope"])
            self.assertTrue(result["replay"]["excluded_through"] == result["excluded_through"])

    def test_exclusion_deadline_equality(self):
        from unittest.mock import patch
        from encabulator_mcp.linear import _exclude_core

        matrix = {"rows": 28, "columns": 28, "entries": [[j, j, 1] for j in range(28)]}
        for seconds in (0, 1):
            # One reading sets the deadline. The first checkpoint lands on it.
            with self.subTest(seconds=seconds), patch("time.monotonic", side_effect=[10, 10 + seconds]):
                cert, result = _exclude_core(matrix, [1] * 28, 3, True, seconds=seconds)
            self.assertEqual((result["status"], result["excluded_through"]), ("open", 1))
            self.assertEqual(result["stopped"], {"reason": "time", "at_size": 2, "visited": 256,
                                                 "limit_seconds": seconds})
            replay = call("linear_check", certificate=cert, matrix=matrix, target=[1] * 28)
            self.assertEqual(replay["replay"]["excluded_through"], 1)

    def test_exclusion_replay_limit_is_a_refusal(self):
        row = {"rows": 1, "columns": 2000, "entries": [[0, j, 1] for j in range(2000)]}
        cert = {"format": "encabulator/linear-certificate-v1", "kind": "exclusion",
                "certificate": {"format": "encabulator/support-exclusion-v1", "through_size": 2,
                                "levels": [{"size": 1, "eligible": 2000, "span_exceptions": []},
                                           {"size": 2, "eligible": 1999000, "span_exceptions": []}]}}
        from encabulator_mcp.linear import _checker, _read
        c, m, (z,) = _read(row, ([1] * 2000, "columns"))
        cert.update(matrix_sha256=m.digest(), target_sha256=c.sha256(c.sparse_text(z)))
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=cert, matrix=row, target=[1] * 2000)
        self.assertEqual(caught.exception.code, Code.LIMIT)
        self.assertIn("not checked", str(caught.exception))
        self.assertTrue(_checker().Refused)

    def test_shared_certificate_grammar(self):
        """U4: the native linear_check route gives each shared grammar case its stated verdict."""
        folder = ROOT / "qa/integration/linear-grammar"
        cases = json.loads((folder / "cases.json").read_bytes())["cases"]
        names = {"rank": ("matrix",), "kernel": ("matrix",), "solve": ("matrix", "rhs")}
        for case in cases:
            inputs = [json.loads((folder / "inputs" / n).read_bytes()) for n in case["inputs"]]
            with self.subTest(case["name"]):
                try:
                    call("linear_check", certificate=case["certificate"],
                         **dict(zip(names[case["certificate"]["kind"]], inputs)))
                    verdict = "accept"
                except ValidationError as failure:
                    # An invalid container is rejected before the native call.
                    # The CLI corpus checks those same files without the MCP model.
                    self.assertNotIsInstance(inputs[0]["entries"], list)
                    self.assertEqual([(e["loc"], e["type"]) for e in failure.errors()],
                                     [(("matrix", "entries"), "list_type")])
                    verdict = "reject"
                except ToolFailure as failure:
                    self.assertIn(failure.code, (Code.REJECTED, Code.INVALID))
                    verdict = "reject"
                self.assertEqual(verdict, case["expect"])

    @unittest.skipUnless(has_scipy(), "needs SciPy HiGHS")
    def test_lp_statuses_are_exact(self):
        """U2: a floating status is only a proposal; every conclusion carries an exact certificate."""
        for scale in ("1/10000000000", "1/10000000000000000000000"):
            tiny = call("linear_program", objective=[-1], rhs=[0],
                        constraints={"rows": 1, "columns": 1, "entries": [[0, 0, scale]]})
            self.assertEqual((tiny["status"], tiny["value"], tiny["verified"]), ("optimal", "0", True), scale)
        ray = {"objective": [0, -1], "rhs": [1], "constraints": {"rows": 1, "columns": 2, "entries": [[0, 0, 1]]}}
        found = call("linear_program", **ray, detail=True)
        self.assertEqual(found["status"], "unbounded")
        body = found["certificate"]["certificate"]
        self.assertEqual(body, {"kind": "unbounded", "primal": [[0, "1"]], "ray": [[1, "1"]]})
        self.assertEqual(found["proof"]["document"]["statement"]["type"], "linearProgramUnbounded")
        self.assertTrue(found["proof"]["established"])
        reversed_ray = call("linear_program", **dict(ray, objective=[0, 1]))
        self.assertEqual((reversed_ray["status"], reversed_ray["value"]), ("optimal", "0"))
        homogeneous = call("linear_program", objective=[0, -1], rhs=[1, 2],
                           constraints={"rows": 2, "columns": 2, "entries": [[0, 0, 1], [1, 0, 1]]})
        self.assertEqual(homogeneous["status"], "infeasible")
        for name, change in (("ray leaves the cone", {"ray": [[0, "1"], [1, "1"]]}),
                             ("negative ray", {"ray": [[1, "-1"]]}),
                             ("flat ray", {"ray": []}),
                             ("bad base", {"primal": [[0, "2"]]})):
            forged = json.loads(json.dumps(found["certificate"]))
            forged["certificate"].update(change)
            with self.subTest(name), self.assertRaises(independent.Rejected):
                independent.check(forged, matrix=ray["constraints"], rhs=ray["rhs"], objective=ray["objective"])
        forged = json.loads(json.dumps(found["certificate"]))
        forged["certificate"]["kind"] = "bounded"
        with self.assertRaises(independent.Rejected):
            independent.check(forged, matrix=ray["constraints"], rhs=ray["rhs"], objective=ray["objective"])

    @unittest.skipUnless(has_scipy(), "needs SciPy HiGHS")
    def test_exact_result_survives_a_failed_admission(self):
        """U2/F3: the dense proof of I_180 exceeds the policy; the exact optimum is still returned."""
        n = 180
        big = call("linear_program", objective=[1] * n, rhs=[0] * n, detail=True,
                   constraints={"rows": n, "columns": n, "entries": [[i, i, 1] for i in range(n)]})
        self.assertEqual((big["status"], big["value"], big["verified"]), ("optimal", "0", True))
        self.assertFalse(big["proof"]["established"])
        self.assertEqual(big["proof"]["admission"]["status"], "rejected")
        self.assertEqual(big["proof"]["delivery"]["status"], "offline")
        small = call("linear_program", objective=[1] * 178, rhs=[0] * 178,
                     constraints={"rows": 178, "columns": 178, "entries": [[i, i, 1] for i in range(178)]})
        self.assertEqual((small["value"], small["proof"]["admission"]["status"]), ("0", "passed"))


if __name__ == "__main__":
    unittest.main()
