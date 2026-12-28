"""Reproducible COMP12 microbenchmark. Print one JSON document.

python3 -IB companions/solver/tests/composition_campaign.py /path/to/encabulator-solver

A separate process per (subject, arm) measures the first and subsequent
calls. A checker-only process gets the original question and evidence. It
gets neither the solver path nor an import of the planner.
"""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "companions/solver/examples"
ARMS = ("direct", "hand", "automatic", "history")
CASES = ("panels", "panels_conflict", "grid", "grid_obstruction")
RUNS = 4
LIMITS = dict(max_nodes=16, max_depth=8, max_attempts=24, construct_work=1000000,
              replay_work=100000, max_bits=65536, max_request_bytes=262144,
              max_result_bytes=524288)


def load(name):
    spec = spec_from_file_location("campaign_" + Path(name).stem, ROOT / name)
    obj = module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def need(test, message):
    if not test:
        raise ValueError(message)


def raw(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()


def digest(obj):
    return sha256(raw(obj)).hexdigest()


def question(case):
    panels = case.startswith("panels")
    path = "composition.json" if panels else "composition/indexed_couple.json"
    req = json.loads((EXAMPLES / path).read_bytes())
    req["limits"] = dict(LIMITS)
    s = req["objects"][req["subject"]]
    if case == "panels_conflict":
        # Each panel still has a solution. The two equations now disagree.
        s["rows"][1].update(coefficients=["1", "1"], rhs="2")
    elif case == "grid_obstruction":
        # One coefficient turns a nilpotent vertical shift into a persistent tail.
        s["couple"]["bars"][0]["v"][1] = 1
    return req


def elapsed(start):
    return round((perf_counter_ns() - start) / 1e6, 3)


def peak(children=False):
    try:
        import resource
    except ImportError:
        return None
    who = resource.RUSAGE_CHILDREN if children else resource.RUSAGE_SELF
    value = resource.getrusage(who).ru_maxrss
    return value // 1024 if sys.platform == "darwin" else value


def fixed_goals(v, s, hand):
    """Fixed reference graph and standalone baseline. Do not invoke search."""
    if s["kind"] == "rational_panels":
        root = v.panels(s)
        rows = {f"row_{i}": dict(root, blocks=[b]) for i, b in enumerate(root["blocks"])}
        return {**(rows if hand else {}), "root": root}
    subject, target = s["couple"], s["target"]
    def goal(kind, method, data):
        return dict(format="encabulator/solver-goal-v1", kind=kind, method=method, data=data)
    args = dict(couple=subject, target=target)
    graph = {}
    if hand:
        graph["exact"] = goal("couple.unrolled", "exact_couple_verify", subject)
        graph["target"] = goal("convergence.conditional", "convergence_conditional", args)
        graph["cycles"] = goal("convergence.re_infinity", "convergence_re_infinity", subject)
        graph["w"] = goal("convergence.crossing", "convergence_crossing", subject)
    graph["root"] = goal("convergence.strong", "convergence_boardman",
                         dict(args, theorem="8.2", obstruction="crossing" if hand else "direct"))
    return graph


def claim_key(method):
    return dict(q_sparse="member", relation_member="member", exact_couple_verify="exact", convergence_conditional="conditional",
                convergence_re_infinity="RE_zero", convergence_crossing="W_zero_by_crossing",
                convergence_boardman="strong_convergence")[method]


def hand_proof(v, req, s, goals, evidence):
    # The planner does not choose this graph. Bind its declared template
    # only after the fixed provider calls have produced the witnesses.
    rational = s["kind"] == "rational_panels"
    rule, strategy = ("same_coefficients_v1", "joint") if rational else ("boardman_8_2_v1", "crossing")
    choice = v.selected(req, s, rule, strategy)
    nodes, edges = [], []
    rebindings = 0
    for key, g in goals.items():
        ev = evidence[digest(g)]
        if rational and key != "root":
            solution = evidence[digest(goals["root"])]["leaf"]["certificate"]["solution"]
            local = ev["leaf"]["certificate"]
            if local["solution"] != solution:
                rebindings += 1
                local["solution"] = solution
        node = dict(id=key, method=g["method"], parents=edges if key == "root" else [],
                    goal_sha256=digest(g), evidence=ev)
        nodes.append(node)
        if key != "root":
            edges.append(dict(id=key, role="inference", receipt_sha256=digest(node)))
    proof = dict(format="encabulator/composition-proof-v1", request_sha256=digest(req),
                 subject_sha256=digest(s), registry_sha256=digest(v.REGISTRY),
                 checker_sha256=v.checker_identity(s["kind"]), plan_sha256=digest(choice),
                 candidate=dict(rule=rule, strategy=strategy, nodes=nodes), formal_receipt=None)
    return proof, rebindings


def fixed(v, native, req, hand):
    s = v.validate(req)
    goals = fixed_goals(v, s, hand)
    solver = v.load("check_solver")
    scopes = {r["id"]: r["scope"] for r in solver.ROUTES}
    # The standalone API does not expose a native work counter. Divide
    # aggregate quotas across calls before starting the reference graph.
    n = len(goals)
    budget = dict(max_bits=LIMITS["max_bits"], max_attempts=1,
                  construct_work=LIMITS["construct_work"] // n, replay_work=LIMITS["replay_work"] // n)
    need(n <= LIMITS["max_nodes"] and n <= LIMITS["max_attempts"], "reference graph extent")
    need((2 if hand else 1) <= LIMITS["max_depth"], "reference graph depth")
    leaves = {}
    rebindings = 0
    met = True
    for key, g in goals.items():
        method = g["method"]
        expected = {claim_key(method): True}
        if method == "q_sparse":
            expected["decided"] = True
        if method == "convergence_boardman":
            expected["boardman_applied"] = True
        objective = dict(conclusion=expected, allowed_assumptions=[], scope=scopes[method])
        a = native("solver", "solve", dict(goal=g, objective=objective, mode="auto", limits=budget))
        need(a["status"] == "checked", "standalone provider exhausted")
        leaves[digest(g)] = a["evidence"]
        if not a["objective_met"]:
            met = False
            break
    if hand and met:
        proof, rebindings = hand_proof(v, req, s, goals, leaves)
        met = v.check(req, proof)["objective_met"]
        evidence = dict(type="graph", proof=proof)
    else:
        evidence = dict(type="partial" if hand else "standalone", leaves=leaves)
        need(replay(v, req, evidence) == met, "reference outcome mismatch")
    strategy = ("joint" if s["kind"] == "rational_panels" else "crossing") if hand else "direct"
    work = dict(attempts=len(leaves)+rebindings,
                construct_reserved=len(leaves)*budget["construct_work"],
                replay_reserved=len(leaves)*budget["replay_work"])
    return evidence, met, dict(strategies=[strategy], rebindings=rebindings, reused=[], work=work)


def search(c, native, req):
    answer, checkpoint = c.run(req, native, None)
    if answer["proof"]:
        evidence = dict(type="graph", proof=answer["proof"])
    else:
        need(checkpoint is not None, "no diagnostic evidence")
        evidence = dict(type="partial", leaves=checkpoint["leaves"])
        need(not replay(c.v, req, evidence), "unsupported refusal")
    trace = answer["trace"]
    info = dict(strategies=[e["strategy"] for e in trace if e["event"] in ("selected", "blocked")],
                reused=[e["slot"] for e in trace if e["event"] == "reuse"],
                reused_goals=[e["goal_sha256"] for e in trace if e["event"] == "reuse"],
                blockers=answer["missing"],
                rebindings=sum(e["event"] == "rebind" for e in trace), work=answer["work"])
    return evidence, answer["objective_met"], info


def material(v, req, evidence):
    s = v.validate(req)
    if evidence["type"] == "graph":
        x = evidence["proof"]["candidate"]
        goals = v.questions(req, s, v.selected(req, s, x["rule"], x["strategy"]))
        return [(goals[n["id"]], n["evidence"]) for n in x["nodes"]]
    # Reconstruct each question independently. A partial set of obligations
    # may explain a refusal. It cannot certify the requested theorem.
    wanted = {digest(g): g for g in fixed_goals(v, s, evidence["type"] == "partial").values()}
    return [(wanted[k], ev) for k, ev in evidence["leaves"].items()]


def leaf_costs(v, req, evidence):
    solver = v.load("check_solver")
    return [solver.check(g, ev, LIMITS["max_bits"]) for g, ev in material(v, req, evidence)]


def replay(v, req, evidence):
    if evidence["type"] == "graph":
        return v.check(req, evidence["proof"])["objective_met"]
    rows = leaf_costs(v, req, evidence)
    need(rows and sum(w for _, w in rows) <= LIMITS["replay_work"], "leaf replay budget")
    flags = [claim[claim_key(claim["type"])] is True for claim, _ in rows]
    if evidence["type"] == "partial":
        need(not all(flags), "unsubstantiated failure")
        return False
    need(len(flags) == 1, "standalone extent")
    if rows[0][0]["type"] == "convergence_boardman":
        claim = rows[0][0]
        need(claim["theorem"] == "8.2" and claim["target"] == "colimit" and
             claim["boardman_applied"] == flags[0], "wrong direct theorem")
    return flags[0]


def check_worker(data):
    v = load("verification/check_composition.py")
    req, evidence = data["request"], data["evidence"]
    times = []
    for _ in range(RUNS):
        start = perf_counter_ns()
        met = replay(v, req, evidence)
        times.append(elapsed(start))
        need(met == data["met"], "independent replay disagreement")
    rows = leaf_costs(v, req, evidence)
    work = sum(w for _, w in rows)
    structural = len(rows) + len(raw(evidence["proof"])) // 64 if evidence["type"] == "graph" else 0
    need(work + structural <= LIMITS["replay_work"], "aggregate replay budget")
    costs = {digest(g): units for (g, _), (_, units) in
             zip(material(v, req, evidence), rows, strict=True)}
    return dict(cold_ms=times[0], warm_ms=median(times[1:]), peak_kib=peak(), costs=costs,
                leaf_work=work, structural_work=structural, nodes=len(rows), objective_met=met,
                checked_claims=[claim["type"] for claim, _ in rows])


def child(args, payload):
    proc = subprocess.run([sys.executable, "-IB", str(Path(__file__).resolve()), *args],
                          input=raw(payload), capture_output=True, timeout=30)
    if proc.returncode:
        raise RuntimeError(f"{args[0]} {args[2:]}: {proc.stderr.decode()}")
    return json.loads(proc.stdout)


def measure(binary, case, arm, hint):
    c = load("companions/discovery/composition.py")
    backend = c.backend(binary)
    req = question(case)
    if arm == "history":
        req["policy"]["preferred_strategies"] = hint
    times, signatures = [], []
    for _ in range(RUNS):
        calls = []
        def native(provider, action, arg):
            result = backend(provider, action, arg)
            calls.append((len(raw(arg)), len(raw(result))))
            return result
        start = perf_counter_ns()
        if arm in ("direct", "hand"):
            evidence, met, stats = fixed(c.v, native, req, arm == "hand")
        else:
            evidence, met, stats = search(c, native, req)
        times.append(elapsed(start))
        signatures.append(digest([evidence, met, stats, calls]))
    need(len(set(signatures)) == 1, "nondeterministic proof or work")
    proof_bytes = len(raw(evidence))
    need(proof_bytes <= LIMITS["max_result_bytes"], "evidence too large")
    need(stats["work"]["attempts"] <= LIMITS["max_attempts"], "attempt budget")
    for key, value in stats["work"].items():
        if key not in ("attempts", "structural_replay"):
            need(value <= LIMITS[key.split("_")[0] + "_work"], "work budget")
    need(len(raw(req)) <= LIMITS["max_request_bytes"], "request too large")
    payload = dict(request=req, evidence=evidence, met=met)
    stats.update(request_sha256=digest(req), evidence_sha256=digest(evidence),
                 evidence_type=evidence["type"], deterministic=True, branches=len(stats["strategies"]),
                 cold_ms=times[0], warm_ms=median(times[1:]), peak_kib=peak(), child_peak_kib=peak(True),
                 evidence_bytes=proof_bytes, replay_bytes=len(raw(payload)),
                 provider_calls=len(calls), provider_bytes=sum(a+b for a, b in calls))
    stats["replay"] = child(["--check"], payload)
    # Charge references to verified, reused artifacts by their actual leaf
    # replay units. This is a subset of replay work, not an estimated saving.
    costs = stats["replay"].pop("costs")
    stats["shared_leaf_work"] = sum(costs[key] for key in set(stats.pop("reused_goals", [])))
    stats["scope"] = (req["objective"]["scope"] if evidence["type"] == "graph" else
                      "standalone_" + req["objective"]["scope"] if evidence["type"] == "standalone"
                      else "diagnostic_leaves_only")
    return stats


def precedent(c, binary, case):
    req = question(case)
    s = req["objects"][req["subject"]]
    if case == "panels":
        s["rows"][0]["rhs"] = "3"
        req["policy"]["allowed_operations"] = ["q_sparse"]
    else:
        s["couple"]["bars"][0]["seed"] = [[2, 3]]
        req["policy"]["allowed_operations"].remove("whole_w_crossing_v1")
    start = perf_counter_ns()
    result = c.solve(req, c.backend(binary))
    hints = c.history(req, result["proof"])
    return dict(ms=elapsed(start), method_hint=hints, subject_sha256=digest(req["objects"]),
                request_sha256=digest(req),
                proof_sha256=digest(result["proof"]), work=result["work"])


def environment(binary):
    def git(*args):
        p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
        return p.stdout.strip() if not p.returncode else None
    model = platform.processor()
    if Path("/proc/cpuinfo").exists():
        model = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                      if s.startswith("model name")), model)
    return dict(platform=platform.platform(), cpu=model, logical_cpus=os.cpu_count(),
                python=platform.python_version(), implementation=platform.python_implementation(),
                revision=git("rev-parse", "HEAD"), dirty=bool(git("status", "--porcelain")),
                solver_sha256=sha256(Path(binary).read_bytes()).hexdigest(),
                campaign_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


def campaign(binary):
    c = load("companions/discovery/composition.py")
    binary = str(Path(binary).resolve(strict=True))
    training = {key: precedent(c, binary, key) for key in ("panels", "grid")}
    results = {}
    totals = {arm: dict(positive_cases=0, closed=0, negative_cases=0, correct_refusals=0,
                        false_closures=0) for arm in ARMS}
    for case in CASES:
        family = case.split("_")[0]
        expected = case == family
        req = question(case)
        hint = training[family]["method_hint"]
        need(digest(req["objects"]) != training[family]["subject_sha256"], "repeated training subject")
        measurements = {}
        for arm in ARMS:
            row = child(["--measure", binary, case, arm], hint if arm == "history" else [])
            met = row["replay"]["objective_met"]
            score = totals[arm]
            if expected:
                score["positive_cases"] += 1
                score["closed"] += int(met)
            else:
                score["negative_cases"] += 1
                score["correct_refusals"] += int(not met)
                score["false_closures"] += int(met)
            measurements[arm] = row
        results[case] = dict(expected=expected, subject_sha256=digest(req["objects"]),
                             objective=req["objective"], arms=measurements)
    return dict(format="encabulator/composition-campaign-v1", environment=environment(binary),
                registry_sha256=digest(c.v.REGISTRY), limits=LIMITS,
                checker_sha256={k: c.v.checker_identity(k) for k in ("rational_panels", "indexed_couple")},
                methodology=dict(
                    samples=RUNS, cold="First call in a fresh Python worker after driver import.",
                    warm="Median of the remaining calls in that worker. Each native CLI call starts a process.",
                    replay="Separate Python process with verifier only. Timings exclude worker startup. Bytes include question and evidence.",
                    memory="High-water RSS KiB per process. Child peak is the largest CLI child, not a simultaneous sum. Null when unavailable.",
                    direct="Standalone joint rational membership or one 8.2 provider with direct W. No composed parent graph or formal instance.",
                    hand="Fixed local rows plus a shared witness, or a fixed 8.2 tuple using crossing. No route search.",
                    history="One separately verified subject per domain. Only the successful strategy order is reused. Training is reported separately.",
                    work="Standalone calls report reserved quotas. Search reports measured native work and cached slot names. Python leaf replay units use a separate ledger.",
                    sharing="All arms share subjects, provider implementations and checker code. W routes use the same presentation. These are correlated checks.",
                    shared_leaf_work="Python leaf replay units for distinct cached goals reused across branches. Already included in replay cost.",
                    negatives="Conflicting rational rows and one changed grid coefficient. Partial replay validates blocking facts only."),
                training=training, results=results, totals=totals)


if __name__ == "__main__":
    if sys.argv[1] == "--measure":
        answer = measure(*sys.argv[2:], json.load(sys.stdin))
    elif sys.argv[1] == "--check":
        answer = check_worker(json.load(sys.stdin))
    else:
        answer = campaign(sys.argv[1])
    sys.stdout.buffer.write(raw(answer))
    if "totals" in answer and any(t["closed"] != t["positive_cases"] or t["false_closures"]
                                 for t in answer["totals"].values()):
        sys.exit(1)
