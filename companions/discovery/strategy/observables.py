"""Experimental search routes. Admission is always against the original goal."""
import discover
from . import check, research_budget
from .common import BudgetStop, digest, fields, require

PIVOTS = {"quotient-auto": "first", "quotient-span": "first", "quotient-ordered": "ordered",
          "quotient-growth": "growth"}
CACHE_SCHEMA = "encabulator/observable-quotient/1"
# Bump this namespace on incompatible closure, action or replay changes.
CACHE_VERSION = ("ordered-action/1", "exact-span/1", check.FORMAT)


def quotient_key(problem):
    return digest([CACHE_SCHEMA, CACHE_VERSION, discover.quotient_goal(problem)])


def quotient_knowledge(problem, evidence):
    """Package, never authorize, an explicit quotient for a family of words."""
    return {"schema": CACHE_SCHEMA, "key": quotient_key(problem),
            "sha256": digest(evidence), "evidence": evidence}


def cached_evidence(problem, entry):
    fields(entry, ("schema", "key", "sha256", "evidence"))
    require(entry["schema"] == CACHE_SCHEMA and entry["key"] == quotient_key(problem),
            "stale quotient source or implementation")
    evidence = entry["evidence"]
    require(type(evidence) is dict and entry["sha256"] == digest(evidence),
            "corrupt quotient entry")
    return evidence


def checked_quotient(search, problem, h, operators, n):
    """Return a checked reduced action or decline it, without refunding work."""
    work, trace = search.meter, search.stages
    goal = discover.quotient_goal(problem)
    if search.knowledge is None:
        q = discover.quotient([h], operators, n, work, trace)
        if len(q["basis"]) == n:
            raise ValueError("quotient retains full dimension")
        evidence = check.envelope(goal, {"rule": "inherited_exact", "certificate": q})
    else:
        with discover.measured(trace, "review_reuse", work):
            evidence = cached_evidence(problem, search.knowledge)
    with discover.measured(trace, "check_quotient", search.auxiliary_meter, meter="auxiliary"):
        claim = check.admit(goal, evidence, search.auxiliary_meter)
        require(claim["result"]["rank"] < n, "quotient retains full dimension")
    if search.knowledge is not None:
        with discover.measured(trace, "restore_quotient", work):
            q = discover.restore_quotient(evidence["proof"]["certificate"], work)
    return q, evidence


def action_bound(operators, word):
    """Two rational operations per possible contributing matrix entry."""
    costs = {i: 2 * sum(bool(x) for row in operators[i] for x in row) for i in set(word)}
    return sum(costs[i] for i in word)


def terminal_bound(factor):
    rank = len(factor.pivots)
    return 2 * (rank * (factor.n - rank) + len(factor.operations) + factor.m)


def initial_span_work(h, operators):
    """Lower bound for closing one output under *all* operators."""
    if not any(h):
        return 0
    # Span.insert_with_coordinates normalizes n entries and one coordinate.
    # Each nonzero pair in the first images costs one multiply and one add,
    # even when those terms cancel. Later reductions can only add work.
    pairs = sum(bool(x) for op in operators for weight, row in zip(h, op, strict=True)
                if weight for x in row)
    return len(h) + 1 + 2 * pairs


def quotient_reserve(search, factor, h, operators, word):
    """None selects direct evaluation. Zero permits a probe without a reserve."""
    if search.mode != "auto" or search.policy not in PIVOTS:
        return None
    n = factor.n
    threshold = len(operators) * n
    if search.knowledge is None and len(word) < threshold:
        return None
    boundary = search.knowledge is None and len(word) == threshold
    if boundary and (search.policy != "quotient-span" or 2 * len(factor.pivots) >= n or not any(h)):
        return None
    work = search.meter
    with discover.measured(search.stages, "reserve_direct", work) as plan:
        direct = action_bound(operators, word)
        remaining = work.max_work - work.work
        if boundary:
            # At equality only explore dense words when direct propagation
            # may exceed the cap and the first span expansion can still fit.
            floor = initial_span_work(h, operators)
            probe = (direct > max(remaining, 3 * n * n * len(word) // 2)
                     and floor <= research_budget.remaining(work))
            plan.update(direct_bound=direct, initial_span_work=floor,
                        remaining=remaining, probe=probe, reserved=0)
            if not probe:
                return None
        reserve = direct + terminal_bound(factor)
        plan["reserved"] = reserve if reserve <= remaining else 0
        return plan["reserved"]


def observe(search, problem, parsed):
    _, n, operators, rows, rhs, h, word = parsed
    work, trace = search.meter, search.stages
    candidate = search.policy in PIVOTS
    factor = discover.ObservationFactor(rows, rhs, n, work, trace,
                                        pivot=PIVOTS.get(search.policy, "first"),
                                        free_columns=candidate)
    # Contradictions require no operator actions, even with cached evidence.
    if factor.obstruction is not None or not word:
        return factor.observe(h)
    reserve = quotient_reserve(search, factor, h, operators, word)
    if reserve is not None:
        limit = work.max_work
        # The same meter records failed closure, reduced propagation and
        # partial terminal work. Only the local ceiling is restored.
        try:
            work.max_work = limit - reserve
            q, evidence = checked_quotient(search, problem, h, operators, n)
            # Once a proper quotient checks, release the direct reserve if
            # even the upper bound for the reduced continuation fits it.
            if reserve:
                bound = (action_bound(q["actions"], word) + action_bound([q["basis"]], [0])
                         + terminal_bound(factor))
                if bound <= reserve:
                    work.max_work = limit
            target = discover.lift_word(q, word, n, work, trace, prepared=True)
            result = factor.observe(target)
            search.auxiliary = evidence
            return result
        except (ValueError, BudgetStop) as error:
            if work.work >= limit:
                raise BudgetStop("work cap reached") from error
            with discover.measured(trace, "fallback_to_direct", work, reason=str(error),
                                   reserved=reserve):
                work.max_work = limit
        finally:
            work.max_work = limit
    with discover.measured(trace, "evaluate_original_word", work, length=len(word), dimension=n):
        target = discover.propagate(h, operators, word, n, work, prepared=candidate)
    return factor.observe(target)
