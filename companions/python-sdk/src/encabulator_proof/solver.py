"""Independent finite solver replay using an explicitly selected RE2 installation.

The reviewer controls the installation, optional Lean executable and original
question. No executable, import path or command is selected from a proof.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
from typing import Any, Literal, TypedDict


class SolverCapabilities(TypedDict):
    version: int
    solver: str
    routes: int
    goals: int
    catalogue_sha256: str
    calculus_sha256: str
    composition_sha256: str
    roles_sha256: str


@dataclass(frozen=True)
class SolverReview:
    """A completed independent review. An unmet objective is a valid result."""

    request_sha256: str
    proof_sha256: str
    objective_met: bool
    scope: str
    conclusion: dict[str, Any]
    method: str
    formal: bool
    family: Literal["calculus", "composition"]
    replay_work: int | None = None


def _need(value, reason):
    if not value:
        raise ValueError(reason)


def _wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                       allow_nan=False) + "\n").encode()


def _digest(value):
    return sha256(_wire(value)).hexdigest()


def _load(root, name):
    path = Path(root).resolve(strict=True) / "verification" / (name + ".py")
    spec = importlib.util.spec_from_file_location("_encabulator_" + name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def solver_capabilities(*, root, executable=None) -> SolverCapabilities:
    """Read the selected registry and optionally require a matched native CLI."""
    data = Path(root).resolve(strict=True) / "companions/solver/data"

    def read(name):
        return json.loads((data / (name + ".json")).read_bytes())

    catalogue, calculus = read("catalogue"), read("calculus")
    registry, roles = read("composition"), read("calculus_roles")
    routes, operations = catalogue["routes"], calculus["operations"]
    _need(catalogue["version"] == 2 and calculus["format"] == "encabulator/calculus-v1"
          and len(routes) == catalogue["route_count"] == 70
          and len({row["goal"] for row in routes}) == catalogue["goal_count"] == 57
          and len(operations) == 16 and sum(len(row["variants"]) for row in operations.values()) == 62
          and len(registry["contracts"]) == 42 and len(roles) == 18
          and roles.keys() <= registry["contracts"].keys(), "incompatible solver installation")
    expected = SolverCapabilities(version=2, solver="0.3.1", routes=len(routes),
                                  goals=catalogue["goal_count"], catalogue_sha256=_digest(catalogue),
                                  calculus_sha256=_digest(calculus), composition_sha256=_digest(registry),
                                  roles_sha256=_digest(roles))
    if executable is not None:
        proc = subprocess.run([Path(executable).resolve(strict=True), "capabilities"],
                              capture_output=True, timeout=10)
        _need(proc.returncode == 0 and len(proc.stdout) <= 4096
              and _wire(json.loads(proc.stdout)) == _wire(expected), "solver capability mismatch")
    return expected


def _check_json(value, depth=0):
    _need(depth <= 64, "solver document too deep")
    if type(value) is dict:
        for key, element in value.items():
            _need(type(key) is str and key != "$serde_json::private::Number", "invalid solver key")
            _check_json(element, depth + 1)
    elif type(value) is list:
        for element in value:
            _check_json(element, depth + 1)
    else:
        _need(value is None or type(value) in (str, bool, int), "exact JSON values required")


def review_calculus(request: dict, evidence: dict, *, root) -> SolverReview:
    """Check a calculus evidence object against the caller's full goal and objective."""
    solver_capabilities(root=root)
    for obj in (request, evidence):
        _check_json(obj)
        _need(type(obj) is dict and len(_wire(obj)) <= 64 << 20, "invalid solver document")
    checker = _load(root, "check_solver")
    checker.exact(request, "goal mode objective limits")
    goal, objective, limits = request["goal"], request["objective"], request["limits"]
    checker.exact(objective, "scope conclusion allowed_assumptions")
    caps = dict(construct_work=10**9, replay_work=10**9, max_bits=131072, max_attempts=32)
    checker.exact(limits, " ".join(caps))
    _need(all(type(limits[k]) is int and 0 < limits[k] <= v for k, v in caps.items()),
          "invalid solver budget")
    _need(request["mode"] in ("auto", "direct") and type(goal) is dict
          and type(goal.get("kind")) is str and "method" not in goal, "invalid solver request")
    entry = checker.provider(goal)
    wanted = objective["conclusion"]
    _need(entry["family"] == "calculus" and entry["scope"] == objective["scope"]
          and objective["allowed_assumptions"] == [] and type(wanted) is dict and wanted,
          "invalid calculus scope or objective")
    actual, units = checker.check(goal, evidence, limits["max_bits"], max_work=limits["replay_work"])
    met = all(key in actual and _wire(value) == _wire(actual[key]) for key, value in wanted.items())
    if actual.get("type") == "spectral.flow" and actual.get("op") == "bracket":
        # A null field records the limit of the bracket test. It proves
        # neither Boolean and cannot itself satisfy a decision objective.
        for key in ("existence", "unique"):
            if key in wanted and actual.get(key) is None:
                met = False
    if actual["assessment"] in ("conditional", "unresolved"):
        met = met and wanted.get("assessment") == actual["assessment"]
        if actual["assessment"] == "conditional":
            met = met and "obligations" in wanted and "obligations" in actual
    return SolverReview(_digest(request), _digest(evidence), met, entry["scope"],
                        actual, entry["id"], False, "calculus", units)


def review_composition(request: dict, proof: dict, *, root, lean=None) -> SolverReview:
    """Replay the complete composition and any required formal children."""
    solver_capabilities(root=root)
    result = _load(root, "check_composition").check(request, proof, lean=lean)
    _need(result["status"] == "verified" and result["request_sha256"] == _digest(request)
          and result["proof_sha256"] == _digest(proof), "unbound composition review")
    return SolverReview(result["request_sha256"], result["proof_sha256"], result["objective_met"],
                        result["scope"], result["conclusion"], result["rule"], result["formal"],
                        "composition")
