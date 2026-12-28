"""Profile-aware discovery. Guides describe routes, never supply inference edges."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

from .failures import Code, ToolFailure
from .registry import ROOT, PROFILES, advertised

CONDITIONS = ("parametric", "whole_limit", "transient", "torsion", "block_n",
              "block_nn", "shear_squares", "shear_finite", "affine", "crossing")
ORDER = ("linear", "laws", "analysis", "formal", "solver", "solver-composition", "full")
PRESERVE = ["source", "scope", "objective", "quantifiers", "allowed_assumptions",
            "expected_parents", "limits", "required_evidence"]


def condition(key):
    if key not in CONDITIONS:
        raise ToolFailure(Code.INVALID, "Unknown condition example. See composition:parametric.")
    sub = "composition" if key == "parametric" else "conditions"
    return json.loads((ROOT / "companions/solver/examples" / sub / (key+".json")).read_bytes())


@lru_cache(maxsize=1)
def _book():
    book = json.loads(Path(__file__).with_suffix(".json").read_bytes())
    if set(ORDER) != set(PROFILES) or book["format"] != "encabulator/workflows-v1":
        raise RuntimeError("workflow registry or profile mismatch")
    profiles = {p: set(advertised(p)) for p in ORDER}
    for key, row in book["workflows"].items():
        row["profiles"] = [p for p, names in profiles.items() if names.issuperset(row["tools"])]
        if not row["profiles"]:
            raise RuntimeError("workflow with no valid profile " + key)
    return book


def catalogue():
    return deepcopy(_book())


def _index(profile, book):
    def rows(local):
        return {key: row["title"] for key, row in book["workflows"].items()
                if (profile in row["profiles"]) == local}
    return dict(profile=profile, format=book["format"], workflows=rows(True),
                other_profiles=rows(False),
                sequences={k: s["title"] for k, s in book["sequences"].items()},
                lookup="Pass workflow:W01 or sequence:S01 as guide. Each task gives live actions or a profile handoff. "
                       "Use condition:crossing in solver-composition for a graph bound. "
                       "Guides are navigation. Only registered checkers can establish conclusions.")


def _handoff(profile, row):
    return dict(profile=profile if profile in row["profiles"] else row["profiles"][0],
                preserve=list(PRESERVE), offline=row["status"] == "offline")


def lookup(profile, guide):
    from .service import capabilities
    book = _book()
    if guide == "workflows":
        return _index(profile, book)
    prefix, _, key = guide.partition(":")
    if prefix == "sequence" and key in book["sequences"]:
        sequence = deepcopy(book["sequences"][key])
        return dict(profile=profile, id=key, **sequence,
                    handoffs={k: _handoff(profile, book["workflows"][k]) for k in sequence["guides"]})
    if prefix != "workflow" or key not in book["workflows"]:
        raise ToolFailure(Code.INVALID, "Unknown workflow. Use guide='workflows' to list task IDs.")
    row = deepcopy(book["workflows"][key])
    handoff = _handoff(profile, row)
    tools = row.pop("tools")
    body = dict(profile=profile, id=key, handoff=handoff, **row)
    if handoff["profile"] != profile:
        # Never suggest an unadvertised call in the current session.
        return dict(body, tools=[], availability="other_profile", next_guide=guide)
    subject = row["links"].get("compositions", [None])[0]
    caps = capabilities(profile, tools, subject=subject)
    live = caps["tools"]
    entry = "condition:" + row["example"] if row.get("example") else tools[0]
    if subject and "composition_plan" in tools and not row.get("example"):
        entry = "composition:" + subject
    elif "goal_plan" in tools and row["links"].get("methods") and not row.get("example"):
        entry = "solver:" + row["links"]["methods"][0]
    if row["status"] == "offline":
        availability = "offline"
        entry = "companions/boardman/lean/GradedAdapter.lean"
    elif all(item["available"] for item in live.values()):
        availability = "ready"
    elif live.get("composition_solve", {}).get("actions", {}).get("check"):
        availability = "checker_only"
        entry = "composition_solve"
    elif any(item["available"] for item in live.values()):
        availability = "partial"
        entry = next(name for name in tools if live[name]["available"])
    else:
        availability = "unavailable"
        entry = None
    protocols = {}
    for stage in row["stages"]:
        contract = book["protocols"][stage]
        if set(contract["calls"]) <= set(advertised(profile)):
            protocols[stage] = deepcopy(contract)
        else:
            protocols[stage] = dict(handoff=next(p for p in ORDER
                if set(contract["calls"]) <= set(advertised(p))), preserve=list(PRESERVE))
    return dict(body, tools=tools, entry=entry, availability=availability, limits=caps["limits"],
                calls=live, protocols=protocols,
                review_policy="Keep original inputs and assumptions. Verify evidence before interpreting "
                              "objective satisfaction. Failed checks are terminal. An unavailable backend, "
                              "missing premise or exhausted allowance leaves the question open.")
