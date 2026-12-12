"""Experimental search routes. Admission is always against the original goal."""
import discover
from . import check
from .common import BudgetStop, digest, fields, require

PIVOTS = {"quotient-auto": "first", "quotient-ordered": "ordered",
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
    if (candidate and search.mode == "auto"
            and (search.knowledge is not None or len(word) > len(operators) * n)):
        limit = work.max_work
        with discover.measured(trace, "reserve_direct", work) as plan:
            reserve = action_bound(operators, word) + terminal_bound(factor)
            if reserve > limit - work.work:
                reserve = 0
            plan["reserved"] = reserve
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
