"""Opt-in aggregate accounting and versioned reuse for the two research goal types."""
from .common import Budget, BudgetStop, MAX_WORK, digest, fields, require

KINDS = ("positiveRealHingeV1", "orderedWordSumV1")
SCHEMA = "encabulator/research-knowledge/1"
# Advance each namespace when its checking conventions or arithmetic change.
CONVENTIONS = {
    "positiveRealHingeV1": ("row-major-global-sign/1", "positive-real-optimum/1"),
    "orderedWordSumV1": ("column-vector-left-application/1", "weighted-word-sum/1"),
}


class StreamBudget(Budget):
    # Only the caller-supplied dense file interface can request this additional work.
    work_limit = 100_000_000


class Total:
    """Search + auxiliary + logical admission. Fresh verification rolls into admission."""

    def __init__(self, maximum, *, stream=False):
        ceiling = StreamBudget.work_limit if stream else MAX_WORK
        require(type(maximum) is int and 0 <= maximum <= 3*ceiling, "aggregate work cap")
        self.remaining = maximum


class SharedBudget(Budget):
    def __init__(self, limit, bits, total):
        super().__init__(limit, bits)
        self.total = total

    def tick(self, units=1):
        if units > self.total.remaining:
            raise BudgetStop("aggregate work exhausted")
        super().tick(units)
        self.total.remaining -= units


class SharedStreamBudget(SharedBudget):
    work_limit = StreamBudget.work_limit


def budget(work, bits, total, *, stream=False):
    if stream:
        return StreamBudget(work, bits) if total is None else SharedStreamBudget(work, bits, total)
    return Budget(work, bits) if total is None else SharedBudget(work, bits, total)


def is_stream(problem):
    return type(problem) is dict and problem.get("kind") == "orderedWordSumV1" and "weightStream" in problem


def remaining(meter):
    left = meter.max_work - meter.work
    return min(left, meter.total.remaining) if isinstance(meter, SharedBudget) else left


def knowledge(problem, evidence, policy):
    convention, checker = CONVENTIONS[problem["kind"]]
    if is_stream(problem):
        checker = "streamed-word-sum/1"
    elif problem["kind"] == "orderedWordSumV1" and "weightTrain" in problem:
        checker = "state-word-sum/1"
    return {"schema": SCHEMA, "source": digest(problem), "problem": problem,
            "method": evidence["proof"]["rule"], "policy": policy, "assumptions": [],
            "convention": convention, "checker": checker, "evidence": evidence,
            "evidenceSha256": digest(evidence)}


def retained(problem, entry, policy, work):
    """Match the exact original. The caller must still independently admit the proof."""
    work.tick()
    require(type(entry) is dict and type(entry.get("evidence")) is dict, "malformed retained record")
    evidence = entry["evidence"]
    fields(evidence, ("format", "subject", "proof"))
    fields(evidence["proof"], ("rule", "certificate"))
    require(entry == knowledge(problem, evidence, policy) and
            digest(entry["problem"]) == digest(problem), "stale retained record")
    return evidence
