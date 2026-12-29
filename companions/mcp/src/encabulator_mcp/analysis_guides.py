"""Executable analytical examples selected only by installed profile and rule IDs."""

from copy import deepcopy
from typing import get_args

from .failures import Code, ToolFailure

ALIASES = {"positivity": "inertia-to-positivity", "moment": "energy-to-literal-moment",
           "weil": "weil-spectrum-bracket"}


def _leaf(kind):
    from .analytic import Profile, analytical_examples

    if kind not in get_args(Profile):
        raise ToolFailure(Code.INVALID, "Unknown analytical leaf. Inspect analytical_examples.")
    return deepcopy(analytical_examples(kind)["goals"][0])


def _graph(rule):
    from .composition import EXAMPLES

    if rule in ("join-literal-energy", "energy-to-literal-moment"):
        graph = deepcopy(EXAMPLES["compose_analysis"]["graph"])
        if rule == "join-literal-energy":
            graph["nodes"].pop()
            graph["target"] = graph["nodes"][-1]["id"]
        return graph
    if rule == "compare-literal-energy":
        import json
        from .registry import ROOT
        path = ROOT / "companions/discovery/examples/compare-literal-energy.json"
        parameters = json.loads(path.read_bytes())
        source = dict(kind="literal-ramp-energy", lower=9, upper=27)
    elif rule == "inertia-to-positivity":
        # The pencil crosses zero. Only the chosen subinterval is strictly positive.
        source = dict(kind="spectral-inertia", interval=["-1", "1"], coefficients=[[["0"]], [["1"]]])
        parameters = dict(interval=["1/2", "1"], strict=True)
    elif rule == "positive-weil-direction":
        source = dict(_leaf("weil-direction"), shift="-100")
        parameters = {}
    elif rule in ("weil-spectrum-bracket", "weil-spectrum-lower", "weil-spectrum-upper",
                  "canonical-weil-direction"):
        source = _leaf("canonical-weil-source")
        # Same finite aperture and strict bounds as graph-weil.goal.json.
        lower = "277429/100000000000000000000000000000000"
        upper = "27743/10000000000000000000000000000000"
        parameters = {
            "weil-spectrum-bracket": dict(lower=lower, upper=upper),
            "weil-spectrum-lower": dict(lower=lower),
            "weil-spectrum-upper": dict(upper=upper),
            "canonical-weil-direction": dict(vector=["1"] + ["0"] * 8, sign="positive"),
        }[rule]
    else:
        raise ToolFailure(Code.INVALID, "Unknown analytical implication. See workflows W31, W37 and W40.")
    return {"format": "encabulator/analysis-graph/1", "target": "derived", "nodes": [
        {"id": "source", "goal": source},
        {"id": "derived", "rule": rule, "parents": ["source"], "parameters": parameters},
    ]}


def select(guide, names):
    prefix, _, key = guide.partition(":")
    if prefix == "analysis" and {"prove_analysis", "verify_analysis"} <= set(names):
        return "prove_analysis", {"goal": _leaf(key)}, {
            "follow_up": "Keep the original goal and use verify_analysis with its evidence. Inspect results "
                         "and preserve every conditional premise. An open search supplies no conclusion."}
    if prefix == "graph" and {"compose_analysis", "check_analysis_graph"} <= set(names):
        rule = ALIASES.get(key, key)
        detail = {
            "implication": rule,
            "follow_up": "Retain the graph and ordered parent IDs. Call check_analysis_graph with graph, "
                         "evidence and scope=true. Check conclusion and unresolved on the target.",
        }
        if rule in ("weil-spectrum-bracket", "weil-spectrum-lower"):
            detail["portable_child"] = {
                "slack": "1/" + "1" + "0"*33,
                "scope": "Optional check_analysis_graph export proves positivity of the rational shifted "
                         "matrix only. Keep the finite source and bound witnesses for the original claim.",
            }
        return "compose_analysis", {"graph": _graph(rule)}, detail
    raise ToolFailure(Code.INVALID, "Reconnect with --profile analysis for these analytical examples.")
