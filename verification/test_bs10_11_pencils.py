"""Pencil fillings of the corrected nine-sum cycle (issue #52, B6-B8 and B12): fixtures and mutations.

Standard library only and offline: the fixtures in verification/fixtures/bs10_11 are the
pinned Beilinson-Soule PR 11 evidence and two RE2 bundles. Every test uses explicit
checks, so the results agree under -O and -OO; one test runs the checker in fresh
children in every optimization mode. Run from the repository root:

    python3 -IB -m unittest discover -s verification -p 'test_bs10_11*.py' -v
    RE2_BS_FULL=1 python3 -IB -m unittest discover -s verification -p 'test_bs10_11*.py' -v

RE2_BS_FULL=1 adds the complete 625-assignment scan replay and the 624-assignment budget cut
(about 16 s each).
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_pencils as cp  # noqa: E402

FIXTURES = HERE / "fixtures" / "bs10_11"
ARCHIVE = FIXTURES / "archive" / "pencil-solve"
FULL = os.environ.get("RE2_BS_FULL") == "1"


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, doc):
    Path(path).write_text(json.dumps(doc, separators=(",", ":")) + "\n")


EXPECTED = load(FIXTURES / "expected.json")


class Fixtures(unittest.TestCase):
    def test_every_file_matches_its_recorded_digest(self):
        source = load(FIXTURES / "source.json")
        for rel, record in source["imported"].items():
            self.assertEqual(hashlib.sha256((FIXTURES / rel).read_bytes()).hexdigest(), record["sha256"], rel)
        for name, record in source["derived"].items():
            for f, digest in record["files"].items():
                self.assertEqual(hashlib.sha256((FIXTURES / name / f).read_bytes()).hexdigest(), digest, f"{name}/{f}")
        self.assertEqual(source["imported"]["archive/pencil-solve/full/chain.json"]["sha256"],
                         EXPECTED["lifts"]["archive"]["chain_sha256"])

    def test_bundle_manifests_bind_their_files(self):
        for name in ("supplement", "winner"):
            manifest = load(FIXTURES / name / "manifest.json")
            for f, digest in manifest["files"].items():
                self.assertEqual(hashlib.sha256((FIXTURES / name / f).read_bytes()).hexdigest(), digest)
            self.assertEqual(sorted(p.name for p in (FIXTURES / name).iterdir()),
                             sorted([*manifest["files"], "manifest.json"]))


class Target(unittest.TestCase):
    def test_corrected_cycle(self):
        z, (leading, low, f) = cp.target()
        self.assertEqual((len(z), leading, low, f), (324, 140, 280, 184))
        self.assertEqual(cp.four_boundary(z), ({}, {}))

    def test_naked_leading_terms_are_not_the_target(self):
        chain = cp.read_chain(load(ARCHIVE / "full" / "chain.json"))
        naked = cp.leading_terms()
        self.assertEqual(len(naked), 140)
        self.assertTrue(cp.four_boundary(naked)[1], "the naked terms have lower faces")
        with self.assertRaises(cp.Rejected):
            cp.check_chain(chain, naked)


class SignedLifts(unittest.TestCase):
    def test_archive_five_pencils(self):
        r = cp.check_archive(ARCHIVE / "full")
        e = EXPECTED["lifts"]["archive"]
        self.assertEqual((r["terms"], r["rows"], r["nonzeros"], r["chain_sha256"]),
                         (e["terms"], e["rows"], e["nonzeros"], e["chain_sha256"]))
        self.assertEqual(r["families"], dict(sorted(e["families"].items())))
        self.assertEqual(r["rows_by_family"], dict(sorted(e["rows_by_family"].items())))

    def test_four_pencil_bundles(self):
        for name in ("supplement", "winner"):
            r = cp.check_bundle(FIXTURES / name)
            e = EXPECTED["lifts"][name]
            self.assertEqual((r["terms"], r["rows"], r["chain_sha256"]), (e["terms"], e["rows"], e["chain_sha256"]))
            if "families" in e:
                self.assertEqual(r["families"], dict(sorted(e["families"].items())))
                self.assertEqual(r["nonzeros"], e["nonzeros"])

    def test_projected_archive(self):
        r = cp.check_projected(ARCHIVE)
        e = EXPECTED["projected"]
        self.assertEqual((r["rows"], r["columns"], r["nonzeros"]), (e["rows"], e["columns"], e["nonzeros"]))
        self.assertEqual(r["solution"], e["archived_solution"])


class Mutations(unittest.TestCase):
    """Each mutation keeps the files well formed and refreshes any digest; the checker must reject."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.folder = self.tmp / "full"
        shutil.copytree(ARCHIVE / "full", self.folder)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rejects(self, folder=None):
        with self.assertRaises(cp.Rejected):
            cp.check_archive(folder or self.folder)

    def test_sign_flip(self):
        chain = load(self.folder / "chain.json")
        chain[17][3] = chain[17][3][1:] if chain[17][3].startswith("-") else "-" + chain[17][3]
        write(self.folder / "chain.json", chain)
        self.rejects()

    def test_swapped_column_coefficients(self):
        chain = load(self.folder / "chain.json")
        i = next(k for k in range(len(chain) - 1) if chain[k][3] != chain[k + 1][3])
        chain[i][3], chain[i + 1][3] = chain[i + 1][3], chain[i][3]
        write(self.folder / "chain.json", chain)
        self.rejects()

    def test_swapped_matrix_columns(self):
        m = load(self.folder / "matrix.json")
        m["entries"] = sorted([i, {0: 1, 1: 0}.get(j, j), v] for i, j, v in m["entries"])
        write(self.folder / "matrix.json", m)
        self.rejects()

    def test_dropped_zero_target_face(self):
        m, b = load(self.folder / "matrix.json"), load(self.folder / "target.json")
        nonzero = {i for i, _ in b["entries"]}
        drop = next(i for i, _, _ in m["entries"] if i not in nonzero)
        shift = lambda i: i - (i > drop)  # noqa: E731
        m["entries"] = [[shift(i), j, v] for i, j, v in m["entries"] if i != drop]
        m["rows"] -= 1
        b["entries"] = [[shift(i), v] for i, v in b["entries"]]
        b["length"] -= 1
        write(self.folder / "matrix.json", m)
        write(self.folder / "target.json", b)
        # With refreshed digests the cropped system still has the same solution, so an
        # arithmetic replay alone passes. Only the rebuild from labels notices the lost row.
        linear = cp.linear_checker()
        cert = load(self.folder / "solve.json")
        cert["matrix_sha256"] = linear.Matrix(m).digest()
        cert["rhs_sha256"] = linear.sha256(linear.sparse_text(linear.vector(b, m["rows"])))
        write(self.folder / "solve.json", cert)
        self.assertEqual(linear.check(cert, matrix=m, rhs=b)["verdict"], "solution")
        self.rejects()

    def test_same_sum_rows_merged(self):
        m = load(self.folder / "matrix.json")
        z, _ = cp.target()
        labels, rows, _, _ = cp.system(cp.read_chain(load(self.folder / "chain.json")), z)
        js = [k for k, r in enumerate(rows) if r[0] == "J"]
        a, b = next((p, q) for p in js for q in js if p < q and sum(rows[p][2]) == sum(rows[q][2]))
        merged = {}
        for i, j, v in m["entries"]:
            key = (a if i == b else i, j)
            merged[key] = merged.get(key, 0) + int(v)
        m["entries"] = sorted([i, j, str(v)] for (i, j), v in merged.items() if v)
        write(self.folder / "matrix.json", m)
        self.rejects()

    def test_conflating_or_unguarded_j_labels(self):
        original = cp.j_label
        try:
            cp.j_label = lambda t, p, U: min((t, p), (t, sum(U) - p))  # drop the guarded (p - t, p) form
            self.rejects()
            cp.j_label = lambda t, p, U: min((t, p), (t, sum(U) - p), (p - t, p))  # identify without the guard
            self.rejects()
            cp.j_label = lambda t, p, U: (t + p + sum(U), 0)  # conflate by a shared sum
            self.rejects()
        finally:
            cp.j_label = original
        cp.check_archive(self.folder)

    def test_invalid_marks(self):
        chain = load(self.folder / "chain.json")
        bad = copy.deepcopy(chain)
        bad[0][2][1] = bad[0][2][0]
        write(self.folder / "chain.json", bad)
        self.rejects()
        p = next(k for k, e in enumerate(chain) if e[0] == "P")
        bad = copy.deepcopy(chain)
        w = bad[p][1][2]
        bad[p][2] = sorted(m if m != w else 9 for m in bad[p][2])
        write(self.folder / "chain.json", bad)
        self.rejects()

    def test_omitted_f_correction(self):
        b, m = load(self.folder / "target.json"), load(self.folder / "matrix.json")
        z, _ = cp.target()
        _, rows, _, _ = cp.system(cp.read_chain(load(self.folder / "chain.json")), z)
        b["entries"] = [[i, v] for i, v in b["entries"] if rows[i][0] == "T"]
        write(self.folder / "target.json", b)
        self.rejects()

    def test_changed_rhs_with_refreshed_digest(self):
        b = load(self.folder / "target.json")
        b["entries"][0][1] = str(int(b["entries"][0][1]) + 1)
        write(self.folder / "target.json", b)
        source = load(FIXTURES / "source.json")
        source["imported"]["archive/pencil-solve/full/target.json"]["sha256"] = \
            hashlib.sha256((self.folder / "target.json").read_bytes()).hexdigest()
        self.rejects()

    def test_projection_only_certificate(self):
        shutil.copy(ARCHIVE / "solve.json", self.folder / "solve.json")
        self.rejects()
        with self.assertRaises(cp.Rejected):
            cp.check_bundle(self.folder)

    def test_first_difference_is_reported(self):
        chain = cp.read_chain(load(self.folder / "chain.json"))
        key = sorted(chain)[0]
        chain[key] += 1
        with self.assertRaisesRegex(cp.Rejected, r"differs from z first at .* with residual"):
            cp.check_chain(chain)


class Discovery(unittest.TestCase):
    """B6 then B7 from definitions alone: the stored bundle and its mutations."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.folder = self.tmp / "discovery"
        shutil.copytree(FIXTURES / "discovery", self.folder)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_fresh_solve_reproduces_the_archive(self):
        r = cp.check_discovery(self.folder)
        self.assertEqual(r["selected"], EXPECTED["projected"]["archived_solution"])
        self.assertEqual(r["full"]["chain_sha256"], EXPECTED["lifts"]["archive"]["chain_sha256"])
        self.assertEqual((FIXTURES / "discovery" / "chain.json").read_bytes(), (ARCHIVE / "full" / "chain.json").read_bytes())

    def mutate_candidates(self, change):
        doc = load(self.folder / "candidates.json")
        change(doc)
        write(self.folder / "candidates.json", doc)
        with self.assertRaises(cp.Rejected):
            cp.check_discovery(self.folder)

    def test_duplicated_pair(self):
        self.mutate_candidates(lambda d: (d["candidates"].insert(5, d["candidates"][4]), d.update(count=39)))

    def test_changed_order_without_remapping(self):
        self.mutate_candidates(lambda d: d["candidates"].insert(0, d["candidates"].pop(1)))

    def test_omitted_final_candidate_claimed_complete(self):
        self.mutate_candidates(lambda d: (d["candidates"].pop(), d.update(count=37)))
        doc = load(FIXTURES / "discovery" / "candidates.json")
        doc["candidates"].pop()
        doc["count"] = 37
        with self.assertRaises(cp.Rejected):
            cp.check_candidates(doc)  # exhausted stays true for a prefix
        doc["exhausted"] = False
        self.assertEqual(len(cp.check_candidates(doc)[2]), 37)

    def test_missing_orbit_row(self):
        m, b = load(self.folder / "projected" / "matrix.json"), load(self.folder / "projected" / "target.json")
        nonzero = {i for i, _ in b["entries"]}
        drop = next(i for i, _, _ in m["entries"] if i not in nonzero)
        shift = lambda i: i - (i > drop)  # noqa: E731
        m["entries"] = [[shift(i), j, v] for i, j, v in m["entries"] if i != drop]
        m["rows"] -= 1
        b["entries"] = [[shift(i), v] for i, v in b["entries"]]
        b["length"] -= 1
        write(self.folder / "projected" / "matrix.json", m)
        write(self.folder / "projected" / "target.json", b)
        with self.assertRaises(cp.Rejected):
            cp.check_discovery(self.folder)

    def test_wrong_factor_on_both_sides(self):
        from fractions import Fraction
        for name in ("matrix", "target"):
            doc = load(self.folder / "projected" / f"{name}.json")
            doc["entries"] = [[*e[:-1], str(Fraction(e[-1]) / 4)] for e in doc["entries"]]
            write(self.folder / "projected" / f"{name}.json", doc)
        with self.assertRaises(cp.Rejected):
            cp.check_discovery(self.folder)

    def test_chain_must_be_the_lift_of_the_solve(self):
        shutil.copy(FIXTURES / "supplement" / "chain.json", self.folder / "chain.json")
        with self.assertRaisesRegex(cp.Rejected, "not the lift"):
            cp.check_discovery(self.folder)


class ExplicitEnlargement(unittest.TestCase):
    """explicit_finite_v1: no old moves, target (1, 0), columns (1, 1) and (0, -1)."""

    linear = cp.linear_checker()
    z = {0: 1}
    D = [{0: 1, 1: 1}, {1: -1}]

    def certificate(self, columns, verdict):
        """A solve certificate in the native layout, with digests of the given inputs."""
        if verdict == "solution":
            body = {"solution": [[0, "1"], [1, "1"]], "witness": None}
        else:
            body = {"solution": None, "witness": [[0, "1"], [1, "-1"]]}
        matrix = {"format": "encabulator/sparse-matrix-v1", "rows": 2, "columns": len(columns),
                  "entries": sorted([r, j, str(v)] for j, c in enumerate(columns) for r, v in c.items())}
        vector = {"length": 2, "entries": [[0, "1"]]}
        return {"format": "encabulator/linear-certificate-v1", "kind": "solve",
                "matrix_sha256": self.linear.Matrix(matrix).digest(),
                "rhs_sha256": self.linear.sha256(self.linear.sparse_text(self.linear.vector(vector, 2))),
                "certificate": body}

    def test_both_columns_are_needed(self):
        verdict, a = cp.check_explicit_enlargement([], self.D, self.z, self.certificate(self.D, "solution"))
        self.assertEqual((verdict, a), ("filled", {0: 1, 1: 1}))
        verdict, y = cp.check_explicit_enlargement([], self.D[:1], self.z, self.certificate(self.D[:1], "inconsistent"))
        self.assertEqual(verdict, "obstructed")

    def test_stale_old_obstruction(self):
        # (1, 0) obstructs the empty old dictionary; it pairs to zero with the second column
        # but not with the first, so it says nothing about the enlarged one.
        self.assertTrue(cp.check_obstruction({0: 1}, [], [], self.z))
        with self.assertRaisesRegex(cp.Rejected, "stale"):
            cp.check_obstruction({0: 1}, [], self.D, self.z)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LINEAR"), "ENCABULATOR_LINEAR names encabulator-linear")
    def test_native_solves(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            for columns, verdict in ((self.D, "filled"), (self.D[:1], "obstructed")):
                m = {"format": "encabulator/sparse-matrix-v1", "rows": 2, "columns": len(columns),
                     "entries": sorted([r, j, str(v)] for j, c in enumerate(columns) for r, v in c.items())}
                write(tmp / "m.json", m)
                write(tmp / "z.json", {"length": 2, "entries": [[0, "1"]]})
                subprocess.run([os.environ["ENCABULATOR_LINEAR"], "solve", tmp / "m.json", tmp / "z.json",
                                "--out", tmp / "s.json"], check=True, capture_output=True, timeout=60)
                self.assertEqual(cp.check_explicit_enlargement([], columns, self.z, load(tmp / "s.json"))[0], verdict)
        finally:
            shutil.rmtree(tmp)

    def test_forged_solution(self):
        cert = self.certificate(self.D, "solution")
        cert["certificate"]["solution"] = [[0, "1"]]
        with self.assertRaises(cp.Rejected):
            cp.check_explicit_enlargement([], self.D, self.z, cert)


class ProjectedMinimum(unittest.TestCase):
    def test_minimum_four_and_its_certificate(self):
        r = cp.check_minimum(EXPECTED, load(FIXTURES / "projected" / "support.json"))
        self.assertEqual((r["triples_excluded"], r["rank"], r["nullity"], r["minimum_support"]), (8436, 24, 14, 4))

    def test_corrupted_final_exclusion(self):
        cert = load(FIXTURES / "projected" / "support.json")
        last = cert["certificate"]["exhaustion"][-1]
        last[1] = last[1] + 1 if last[0] == "single" else [[last[1][0][0], str(int(last[1][0][1].split("/")[0]) + 7)]]
        with self.assertRaises(cp.Rejected):
            cp.check_minimum(EXPECTED, cert)

    def test_zero_target_control(self):
        _, _, columns = cp.projected()
        with self.assertRaisesRegex(cp.Rejected, "reach the target"):
            cp.projected_minimum(columns, {}, ([], []))

    def test_wrong_witness(self):
        bad = copy.deepcopy(EXPECTED)
        bad["projected"]["four_pencils"]["weights"][0] = "1"
        with self.assertRaises(cp.Rejected):
            cp.check_minimum(bad)

    def test_factor_four_and_orbits(self):
        z, _ = cp.target()
        b = cp.block_totals(z)
        slot = {}
        for (a, bb, x, y), v in cp.normal_part(z).items():
            slot[(a, bb, x, y)] = v
        # Four orientations of each oriented quadruple land on one block, so totals are 4 times a slot sum.
        self.assertTrue(all(v % 4 == 0 for v in b.values()))
        params, _, columns = cp.projected()
        self.assertEqual(len(params), 38)
        self.assertEqual(len({tuple(p) for p in params}), 38, "no duplicated pair")


class Scan(unittest.TestCase):
    def setUp(self):
        self.scan = load(FIXTURES / "scan" / "scan.json")

    def test_table_rows(self):
        by = {tuple(r["marks"]): r for r in self.scan["records"]}
        for row in EXPECTED["scan"]["rows"]:
            self.assertEqual((by[tuple(row["marks"])]["terms"], by[tuple(row["marks"])]["rows"]), (row["terms"], row["rows"]))
        winner = by[(2, -1, -3, 0)]
        self.assertEqual(winner["chain_sha256"], EXPECTED["lifts"]["winner"]["chain_sha256"])
        self.assertEqual(by[(2, -1, 3, 0)]["chain_sha256"], EXPECTED["lifts"]["supplement"]["chain_sha256"])

    def test_prefix_is_only_an_upper_bound(self):
        r = cp.check_scan(self.scan, EXPECTED, limit=6)
        self.assertEqual((r["status"], r["complete"], r["replayed"]), ("upper_bound", False, 6))

    def test_record_mutations(self):
        cases = {
            "omitted": lambda s: s["records"].pop(),
            "duplicated": lambda s: s["records"].__setitem__(1, copy.deepcopy(s["records"][0])),
            "misordered": lambda s: s["records"].insert(0, s["records"].pop(1)),
            "stale digest": lambda s: s["records"][2].__setitem__("chain_sha256", "0" * 64),
            "wrong score": lambda s: s["records"][3].__setitem__("terms", s["records"][3]["terms"] - 1),
            "invalid mark": lambda s: s["records"][4].__setitem__("marks", [5, 5, 5, 6]),
            "other domains": lambda s: s["domains"][0].append(3),
        }
        for name, mutate in cases.items():
            with self.subTest(name):
                bad = copy.deepcopy(self.scan)
                mutate(bad)
                with self.assertRaises(cp.Rejected):
                    cp.check_scan(bad, EXPECTED, limit=None if name in ("omitted", "duplicated", "other domains") else 8)

    @unittest.skipUnless(FULL, "RE2_BS_FULL=1 replays all 625 assignments")
    def test_complete_scan(self):
        r = cp.check_scan(self.scan, EXPECTED)
        self.assertEqual((r["status"], r["incumbent"]["terms"], r["incumbent"]["rows"], r["term_ties"]),
                         ("minimum_in_domain", 398, 1339, 3))
        self.assertEqual(r["incumbent"]["marks"], [2, -1, -3, 0])


def proposer():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_pencil_search", HERE.parent / "companions" / "discovery" /
                                                  "pencil_search.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Resume(unittest.TestCase):
    """B8: a stable resume cursor bound to input and policy; an interrupted scan stays an upper bound."""

    SELECTED, WEIGHTS = [22, 26, 34, 35], [-1, -1, -1, -1]

    @classmethod
    def setUpClass(cls):
        cls.ps = proposer()
        cls.z = cls.ps.target()

    def run_scan(self, limit, resume=None, weights=None):
        return self.ps.scan(self.z, self.SELECTED, weights or self.WEIGHTS, limit, resume)

    def test_resume_equals_clean_scan_under_changed_budgets(self):
        clean = self.run_scan(12)
        first = self.run_scan(5)
        self.assertEqual((first["status"], first["cursor"]["next_ordinal"]), ("upper_bound", 5))
        stalled = self.run_scan(3, first)
        self.assertEqual(stalled["records"], first["records"], "a smaller budget adds nothing and loses nothing")
        resumed = self.run_scan(12, self.run_scan(9, stalled))
        self.assertEqual(resumed, clean)
        r = cp.check_scan(resumed, EXPECTED)
        self.assertEqual((r["status"], r["replayed"], r["incumbent"]), ("upper_bound", 12, clean["incumbent"]))

    def test_changed_input_or_rule_is_refused(self):
        partial = self.run_scan(4)
        with self.assertRaisesRegex(self.ps.Failed, "another input"):
            self.run_scan(8, partial, weights=[-1, -1, -1, 1])
        original = self.ps.SCAN_POLICY
        self.ps.SCAN_POLICY = dict(original, rule="another lift rule")
        try:
            with self.assertRaisesRegex(self.ps.Failed, "another policy"):
                self.run_scan(8, partial)
        finally:
            self.ps.SCAN_POLICY = original

    def test_checker_refuses_tampered_cursors(self):
        partial = self.run_scan(6)
        cases = {
            "next ordinal": lambda s: s["cursor"].__setitem__("next_ordinal", 5),
            "input digest": lambda s: s["cursor"].__setitem__("input_sha256", "0" * 64),
            "policy digest": lambda s: s["cursor"].__setitem__("policy_sha256", "0" * 64),
            "claims complete": lambda s: s.__setitem__("complete", True),
        }
        for name, mutate in cases.items():
            with self.subTest(name):
                bad = copy.deepcopy(partial)
                mutate(bad)
                with self.assertRaises(cp.Rejected):
                    cp.check_scan(bad, EXPECTED)

    def cut_after_624(self):
        stored = load(FIXTURES / "scan" / "scan.json")
        cut = dict(stored, records=stored["records"][:624], visited=624, complete=False, status="upper_bound")
        binding = self.ps.scan_binding(self.z, self.SELECTED, self.WEIGHTS, stored["domains"])
        cut["cursor"] = dict(binding, next_ordinal=624)
        return cut

    def test_budget_cut_after_624_is_an_upper_bound(self):
        r = cp.check_scan(self.cut_after_624(), EXPECTED, limit=6)
        self.assertEqual((r["status"], r["complete"]), ("upper_bound", False))

    @unittest.skipUnless(FULL, "RE2_BS_FULL=1 replays 624 assignments")
    def test_budget_cut_after_624_full(self):
        r = cp.check_scan(self.cut_after_624(), EXPECTED)
        self.assertEqual((r["status"], r["replayed"], r["incumbent"]["terms"], r["incumbent"]["rows"], r["term_ties"]),
                         ("upper_bound", 624, 398, 1339, 3))


class OptimizationModes(unittest.TestCase):
    """The checker gives the same verdicts in fresh children at every optimization level."""

    MODES = [(["-IB"], {}, 0), (["-IBO"], {}, 1), (["-IBOO"], {}, 2),
             (["-B"], {"PYTHONOPTIMIZE": "1"}, 1), (["-B"], {"PYTHONOPTIMIZE": "2"}, 2)]

    def run_mode(self, flags, env, args):
        environment = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        environment.update(env)
        probe = ("import runpy,sys;print(sys.flags.optimize,file=sys.stderr);"
                 f"sys.argv=['check_pencils.py',*{args!r}];runpy.run_path({str(HERE / 'check_pencils.py')!r},run_name='__main__')")
        done = subprocess.run([sys.executable, *flags, "-c", probe], capture_output=True, text=True, env=environment,
                              cwd=str(HERE.parent), timeout=300)
        return done.returncode, done.stdout, int(done.stderr.strip().splitlines()[0])

    def test_modes_agree(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            bad = tmp / "bad"
            shutil.copytree(ARCHIVE / "full", bad)
            chain = load(bad / "chain.json")
            chain[0][3] = "7"
            write(bad / "chain.json", chain)
            outputs = []
            for flags, env, level in self.MODES:
                good = self.run_mode(flags, env, ["archive", str(ARCHIVE / "full")])
                worse = self.run_mode(flags, env, ["archive", str(bad)])
                self.assertEqual((good[0], good[2], worse[0], worse[2]), (0, level, 1, level), flags)
                outputs.append((good[1], worse[1]))
            self.assertEqual(len(set(outputs)), 1)
        finally:
            shutil.rmtree(tmp)

    def test_assert_wrapped_calls_vanish_under_O(self):
        # The PR 10 failure pattern: a necessary call inside assert. A counter shows it skipped
        # under -O, while the explicit require pattern used in RE2 always runs.
        code = ("calls=[0]\n"
                "def run():\n calls[0]+=1\n return True\n"
                "def require(ok):\n if not ok: raise SystemExit(3)\n"
                "assert run()\nrequire(run())\nprint(calls[0])\n")
        for flags, env, level in self.MODES:
            environment = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
            environment.update(env)
            out = subprocess.run([sys.executable, *flags, "-c", code], capture_output=True, text=True,
                                 env=environment, timeout=60).stdout.strip()
            self.assertEqual(out, "1" if level else "2", flags)


if __name__ == "__main__":
    unittest.main()
