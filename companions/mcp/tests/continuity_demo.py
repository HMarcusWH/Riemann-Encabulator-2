"""End-to-end installed handoff. Optionally select a separate base-only reviewer Python."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from encabulator_mcp.backends import configure
from encabulator_mcp.worker import execute


def expect(ok, reason):
    if not ok:
        raise ValueError(reason)


def demo(reviewer):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        # Bind the question independently, before the first search.
        original = dict(matrix=[["2", "0"], ["0", "3"]], initial=["1", "1"], output=["1", "1"])
        question = dict(format="encabulator/recurrence-route-problem-v1", model=original,
                        degree_cap=2, scope="given_initial_state")
        data = (json.dumps(question, sort_keys=True, separators=(",", ":")) + "\n").encode()
        objective = dict(scope="given_initial_state", allowed_assumptions=[],
                         conclusion={"status": "verified", "minimal": True})
        expected = dict(format="encabulator/research-case-expected-v1", requested=["orbit"],
                        nodes=dict(orbit=dict(adapter="recurrence_route", allowed_assumptions=[], parents=[],
                                              goal_sha256=hashlib.sha256(data).hexdigest(), objective=objective)))
        (root / "expected.json").write_text(json.dumps(expected), encoding="utf-8")
        source = dict(id="doubling", model=dict(matrix=[["2"]], initial=["1"], output=["1"]),
                      taps=["-2", "1"], transform="filter")

        def plan(target, count, **kw):
            return asyncio.run(execute("native_plan_recurrence",
                                       dict(target=target, count=count, degree_cap=2, fit_budget=5, **kw)))

        first = plan(original, 3, source=source, compare=True)
        expect(first["comparison"]["outcome"] == "planner_only", "expected a transfer win")
        result = root / "reply.json"
        result.write_text(json.dumps(first), encoding="utf-8")

        def base(*args):
            cmd = [reviewer, "-IB", "-m", "encabulator_mcp._engine.companions.discovery.research_case", *args]
            env = {k: v for k, v in os.environ.items() if not k.startswith("ENCABULATOR_")}
            return json.loads(subprocess.check_output(cmd, cwd=root, env=env, timeout=60))

        base("handoff", "--request", "reply.json", "--expect", "expected.json",
             "--source-revision", "demonstration-v1", "--out", "original")
        (root / "original").rename(root / "moved")
        result.unlink()
        check = base("check", "--case", "moved", "--expect", "expected.json", "--require-objectives")
        expect(check["objectives"]["complete"], "independent replay failed")
        base("method", "--case", "moved", "--id", "orbit", "--out", "method.json")
        hint = json.loads((root / "method.json").read_bytes())
        changed = dict(original, initial=["0", "1"])
        automatic = plan(changed, 8, handoff=hint)
        expect(automatic["route"] == "hankel" and automatic["taps"] == ["-3", "1"],
               "expected direct fitting to resolve a sufficient sample")
        # Force the transfer path to exercise the stored miss and its fallback.
        second = plan(changed, 8, handoff=hint, routing="transfer_first")
        expect(second["attempts"][0]["outcome"] == "nonminimal", "expected a nonminimal product")
        expect(second["taps"] == ["-3", "1"], "expected the shorter law")
        expect(second["goal"] == dict(question, model=changed), "target changed")
        replay = asyncio.run(execute("case_replay", {"nodes": [dict(second["node"], objective=objective)]}))
        expect(replay["objectives"]["complete"], "changed law did not replay")
        third = plan(changed, 8, handoff=second["handoff"], routing="transfer_first")
        expect(third["selection"] == "prior_miss_on_same_input" and third["taps"] == second["taps"],
               "failed to reuse the negative result")
        return {"three_terms": first["comparison"]["outcome"], "method": first["route"],
                "moved_case": check["objectives"], "changed_initial_state": second["attempts"][0]["outcome"],
                "recovered_law": second["taps"], "repeat": third["selection"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer", default=sys.executable)
    configure()
    print(json.dumps(demo(parser.parse_args().reviewer), indent=2))
