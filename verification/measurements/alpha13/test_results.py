"""Negative controls for release measurements. No worker, network or filesystem mutation."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_results as verify


class Results(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ids = verify.verify_files()

    def altered(self, checker, name, mutate, *args):
        original = verify.read
        def read(key):
            row = original(key)
            if name == key:
                mutate(row)
            return row
        with patch.object(verify,"read",read),redirect_stdout(StringIO()):
            with self.assertRaises((ValueError, KeyError)):
                checker(*args)

    def test_reject_incomplete_frames_and_platform_mix(self):
        self.altered(verify.controls, "controls/frames", lambda x: x["rows"].pop())
        self.altered(verify.platforms, "providers/windows-latest/test-report",
                     lambda x: x.update(attempt="2"))
        self.altered(verify.platforms, "providers/macos-15/coverage-change",
                     lambda x: x["skipped"].popitem())

    def test_rejects_substituted_surface_evidence(self):
        for name, mutation in (
                ("prior", lambda v: v["rust"].__setitem__(0, v["rust"][1])),
                ("tests", lambda v: v["rust"].pop()),
                ("python-api", lambda v: v["review_calculus"].update(returns=0)),
                ("node-api", lambda v: v["testpaths"].pop()),
                ("modulus", lambda v: v.update(checkOutFileCreated=True)),
                ("builds", lambda v: v["wheel_diff"].popitem())):
            with self.subTest(sample=name):
                self.altered(verify.public_surface, "surface/" + name, mutation)

    def test_every_added_cli_fixture_requires_its_exit_and_semantic_result(self):
        expected = verify.cli_expectations()
        verify.check_cli_additions(expected)
        with patch.object(verify,"cli_expectations",return_value=expected):
            for key, (code,status) in expected.items():
                for verdict in (("9",status), (code,"FAIL"), (code,"ok" if status!="ok" else "open")):
                    with self.subTest(key=key, verdict=verdict), self.assertRaisesRegex(ValueError,"CLI outcome"):
                        verify.check_cli_additions({**expected,key:verdict})
            changed = dict(expected)
            key, verdict = changed.popitem()
            changed[(*key[:2],"wrong fixture",key[3])] = verdict
            with self.assertRaisesRegex(ValueError,"fixture identity"):
                verify.check_cli_additions(changed)

    def test_linux_repeat_rejects_mixed_inputs(self):
        for mutate in (lambda x: x.update(attempt=2),
                       lambda x: x["paired"].reverse(),
                       lambda x: x["paired"][1]["wide_batch"].update(a12=0),
                       lambda x: x["groups"]["fresh"].popitem(),
                       lambda x: x["groups"]["peer"]["sweep.json"].update(new_sha256="0"*64),
                       lambda x: x["groups"]["native"]["research.json"]["changes"].update(answer=1)):
            self.altered(verify.linux_repeat, "linux-repeat/join", mutate)

    def test_incomplete_or_foreign_campaign(self):
        for key,value in (("commit","1"*40),("tree","2"*40),("full",False),("first_failure","V01A")):
            with self.subTest(key=key):
                self.altered(verify.semantic,"semantic/campaign",lambda x:x.update({key:value}),self.ids)
        original = verify.lines
        def repeated(name):
            records = original(name)
            return [records[0],*records[:-1]]
        with patch.object(verify,"lines",repeated),self.assertRaises(ValueError):
            verify.semantic(self.ids)

    def test_comparison(self):
        for mutate in (lambda x:x["rounds"][2].update(order=["re2","peer"]),
                       lambda x:x["rounds"][1]["sides"]["re2"]["cases"]["C06-split"].update(proof_sha256="0"*64),
                       lambda x:x["summary"]["peer"]["B11-default"]["construct_ns"].update(median=1),
                       lambda x:x.update(inputs="0"*64)):
            self.altered(verify.comparisons,"competition/report",mutate,self.ids)
        self.altered(verify.comparisons,"semantic/projected",lambda x:x[-1].update(q="1/2"),self.ids)
        self.altered(verify.comparisons,"hosted/peer/sweep",lambda x:x["rows"][3].update(full=[0,1]),self.ids)
        self.altered(verify.comparisons,"semantic/compositions",
                     lambda x:x["B11"]["conclusion"].update(worst_case=["0","1/72"]),self.ids)

    def test_causal(self):
        self.altered(verify.causal,"causal/original",lambda x:x.reverse())
        self.altered(verify.causal,"causal/before-optimization",lambda x:x[1].update(proof_sha256="f"*64))
        self.altered(verify.causal,"semantic/direct-sum",lambda x:x[23].update(mutations_refused=-1))

    def test_reject_centered_substitutions(self):
        for name,change in (("initial",lambda x:x.update(complete=False)),
                            ("heap",lambda x:x.update(implementation_sha256="0"*64)),
                            ("a-prior",lambda x:x["rows"]["34423"].update(work=1)),
                            ("a-revised",lambda x:x["rows"]["257"].update(rows_sha256="0"*64)),
                            ("b-prior",lambda x:x["rows"]["1025"].update(max_width="0")),
                            ("b-revised",lambda x:x["rows"]["4097"]["warm_action_ns"].pop())):
            self.altered(verify.actions,"centered/"+name,change,self.ids)

    def test_action_and_claim(self):
        self.altered(verify.actions,"structured/summary",lambda x:x["rows"]["34423"]["warm_action_ns"].pop(),self.ids)
        self.altered(verify.actions,"window/replay",lambda x:x.update(blocks=134),self.ids)
        self.altered(verify.actions,"window/complete_spectral_positivity",lambda x:x.update(objective_met=True),self.ids)

    def test_handler_and_concurrency(self):
        self.altered(verify.handlers,"handler/control-first",lambda x:x["rounds"][2]["a13"].update(calls=7))
        self.altered(verify.handlers,"handler/optimized-first",lambda x:x["rounds"][0]["a12"].update(response_sha256="b"*64))
        self.altered(verify.load_test,"queue/index",lambda x:x["report"]["rows"].pop())
        self.altered(verify.load_test,"queue/00-arithmetic-separate-1-0",lambda x:x["attempts"].pop())
        self.altered(verify.load_test,"queue/00-arithmetic-separate-1-0",lambda x:x["attempts"][0].update(timeout=True))

    def test_installation(self):
        self.altered(verify.installations,"compatibility/installed",lambda x:x["tools"].update(distinct=159),self.ids)
        self.altered(verify.installations,"installed/index",lambda x:x["panels"]["worker"].update(verified=False),self.ids)
        self.altered(verify.installations,"archives/holdout",lambda x:x.update(mutations=383),self.ids)
        self.altered(verify.arithmetic,"analytic/arb",lambda x:x.update(rustc="rustc 1.85.1"))


if __name__=="__main__":
    unittest.main()
