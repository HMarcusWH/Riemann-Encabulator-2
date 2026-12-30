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


def review(key):
    rows = json.loads(Path(__file__).with_name("reviews.json").read_bytes())
    if key not in rows:
        raise ToolFailure(Code.INVALID, "Unknown computational review. See composition.kinds.")
    return rows[key]


def condition(key):
    if key not in CONDITIONS:
        raise ToolFailure(Code.INVALID, "Unknown condition example. See composition:parametric.")
    sub = "composition" if key == "parametric" else "conditions"
    return json.loads((ROOT / "companions/solver/examples" / sub / (key+".json")).read_bytes())


def validate(book, profiles):
    """Navigation cannot create an inference or smuggle an unadvertised operation."""
    rows = book["workflows"]
    expected = {f"{prefix}{i:02}" for prefix, n in (("W",88),("F",8)) for i in range(1,n+1)}
    if set(rows) != expected or set(book["journeys"]) != {f"J{i:02}" for i in range(1,12)}:
        raise ValueError("incomplete workflow inventory")
    schema = json.loads((ROOT / "companions/solver/data/calculus_roles.json").read_bytes())
    subjects = {spec["workflow"]: name for name, spec in schema.items()}
    if set(subjects) != {f"W{i}" for i in range(71, 89)} or len(subjects) != len(schema):
        raise ValueError("unbound calculus guide")
    if rows["W68"].get("selector") != "linked:J07":
        raise ValueError("W68 must select ordered LP support")
    for key, row in rows.items():
        if key in subjects:
            kind = subjects[key]
            if (row.get("selector") != "composition:" + kind or not row["links"].get("compositions")
                    or row["links"]["compositions"][0] != kind
                    or set(row["tools"]) != {"composition_solve", "composition_plan"}
                    or "composition" not in row["stages"]):
                raise ValueError("misdirected composition selector " + key)
        if (row["status"] not in ("ready", "offline", "blocked", "check_only")
                or not all(row.get(field) for field in ("tools", "inputs", "review", "actions", "aliases"))
                or any(not alias.strip() for alias in row["aliases"])
                or not set(row["stages"]) <= book["protocols"].keys()
                or not any(names.issuperset(row["tools"]) for names in profiles.values())):
            raise ValueError("unbound workflow " + key)
        for stage in row["stages"]:
            calls = book["protocols"][stage]["calls"]
            if not calls or not any(names.issuperset(calls) for names in profiles.values()):
                raise ValueError("unreachable proof protocol " + key)
        for branch in row.get("branches", []):
            if not branch.get("selector") or not any(names.issuperset(branch["tools"]) for names in profiles.values()):
                raise ValueError("unreachable branch " + key)
    for key, destination in (("J09","W76"), ("J10","W74"), ("J11","W75")):
        path = book["journeys"][key]
        if path["guides"][-1:] != [destination] or path["contract"] != subjects[destination] + "_v1":
            raise ValueError("misdirected linked workflow " + key)
    for key, journey in book["journeys"].items():
        order = journey["guides"]
        if not order or len(order) != len(set(order)) or not set(order) <= rows.keys():
            raise ValueError("unknown or repeated guide " + key)
        for e in journey["edges"]:
            if (set(e) != {"source","target","role"} or e["role"] not in ("hint","schedule")
                    or order.index(e["source"]) >= order.index(e["target"])):
                raise ValueError("unauthorized inference or cycle " + key)


def _unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate workflow member")
    return result


@lru_cache(maxsize=1)
def _book():
    book = json.loads(Path(__file__).with_suffix(".json").read_bytes(), object_pairs_hook=_unique)
    if set(ORDER) != set(PROFILES) or book["format"] != "encabulator/workflows-v1":
        raise RuntimeError("workflow registry or profile mismatch")
    profiles = {p: set(advertised(p)) for p in ORDER}
    validate(book, profiles)
    for key, row in book["workflows"].items():
        row["profiles"] = [p for p, names in profiles.items() if names.issuperset(row["tools"])]
        if not row["profiles"]:
            raise RuntimeError("workflow with no valid profile " + key)
    return book


def catalogue():
    data = deepcopy(_book())
    data["sequences"] = {"S"+k[1:]:deepcopy(row) for k,row in data["journeys"].items()}
    return data


def _index(profile, book):
    def rows(local):
        return {key: row["title"] for key, row in book["workflows"].items()
                if (profile in row["profiles"]) == local}
    return dict(profile=profile, format=book["format"], workflows=rows(True),
                other_profiles=rows(False),
                journeys={k: s["title"] for k, s in book["journeys"].items()},
                lookup="Pass workflow:W01 or journey:J01 as guide. Each task gives live actions or a profile handoff. "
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
    if prefix == "sequence" and key.startswith("S"):
        prefix, key = "journey", "J"+key[1:]
    if prefix == "journey" and key in book["journeys"]:
        sequence = deepcopy(book["journeys"][key])
        return dict(profile=profile, id=key, **sequence,
                    handoffs={k: _handoff(profile, book["workflows"][k]) for k in sequence["guides"]})
    if prefix != "workflow" or key not in book["workflows"]:
        raise ToolFailure(Code.INVALID, "Unknown workflow. Use guide='workflows' to list task IDs.")
    row = deepcopy(book["workflows"][key])
    handoff = _handoff(profile, row)
    row.pop("aliases")
    for branch in row.get("branches", []):
        if not set(branch["tools"]) <= set(advertised(profile)):
            branch["profile"] = next(p for p in ORDER if set(branch["tools"]) <= set(advertised(p)))
            branch.pop("tools")
    row["example_guide"] = ("condition:" + row.pop("example")) if "example" in row else None
    tools = row.pop("tools")
    body = dict(profile=profile, id=key, handoff=handoff, **row)
    if handoff["profile"] != profile:
        # Never suggest an unadvertised call in the current session.
        return dict(body, tools=[], availability="other_profile", next_guide=guide)
    subject = row["links"].get("compositions", [None])[0]
    caps = capabilities(profile, tools, subject=subject)
    live = caps["tools"]
    entry = row["example_guide"] or tools[0]
    if subject and "composition_plan" in tools and not row["example_guide"]:
        entry = "composition:" + subject
    elif "goal_plan" in tools and row["links"].get("methods") and not row["example_guide"]:
        entry = "solver:" + row["links"]["methods"][0]
    entry = row.get("selector", entry)
    if row["status"] == "offline":
        availability = "offline"
        entry = "companions/boardman/lean/GradedAdapter.lean"
    elif all(item["available"] for item in live.values()):
        availability = "ready"
    elif live.get("composition_solve", {}).get("actions", {}).get("check"):
        availability = "checker_only"
        entry = "review:" + subject if subject else "composition_solve"
    elif any(item["available"] for item in live.values()):
        availability = "partial"
        backend = {"solver":"goal_plan", "graph":"compose_analysis", "analysis":"prove_analysis",
                   "adapter":"case_adapters", "domain":"domain_call"}.get(entry.split(":")[0], entry)
        if not live.get(backend, {}).get("available"):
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
    # The exact tool guide supplies schemas, deadlines and executable arguments.
    calls = {name:{k:r[k] for k in ("requires", "available", "actions") if k in r}
             for name,r in live.items()}
    return dict(body, tools=tools, entry=entry, availability=availability, limits=caps["limits"],
                calls=calls, protocols=protocols,
                review_policy="Keep original inputs and assumptions. Verify evidence before interpreting "
                              "objective satisfaction. Failed checks are terminal. An unavailable backend, "
                              "missing premise or exhausted allowance leaves the question open.")
