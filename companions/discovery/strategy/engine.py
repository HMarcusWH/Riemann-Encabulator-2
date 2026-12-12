"""Bounded best-first search over exact mathematical goals and proof obligations."""
from dataclasses import dataclass
from heapq import heappop, heappush
from time import perf_counter_ns, process_time_ns

from . import check
from .catalog import RULES
from .common import Budget, BudgetStop, MAX_WORK, digest, dot, require, subject
from .exact import coordinate_blocks, dense
from .problems import block_goal, dimension, linear_leaf, polynomial_goal, shape


@dataclass(frozen=True)
class Route:
    name: str
    estimate: int
    obligations: tuple[str, ...]
    product_policy: str | None = None


MODES = ("auto", "direct", "structured", "compose", "classical", "fixed")
POLICIES = ("qualified", "cheap-first", "refine", "adaptive", "comparison")
FALLBACKS = frozenset(("fraction_free", "exact_elimination", "ambient_tangent", "cached_tangent"))


def routes(problem, mode, reusable=False, policy="qualified"):
    """Expand only type-correct next actions. Estimates impose no proof cutoff."""
    tag, n = problem["kind"], dimension(problem)

    def option(name, priority, *obligations):
        require(tag in RULES[name]["input_goal_types"], "route source type is not registered")
        return Route(name, priority, obligations)

    if tag in ("quotient", "observable"):
        return [option("inherited_exact", n, "original-coordinate certificate")]
    if tag == "polynomial":
        if mode in ("classical", "direct"):
            return [option("coefficient_matrix_lump", n * n, "closure", "polynomial identity", "minimality")]
        return [option("projected_gradient_lump", n * n, "closure", "polynomial identity", "minimality"),
                option("coefficient_matrix_lump", n * n + 1, "closure", "polynomial identity", "minimality")]
    if tag == "polynomial_blocks":
        return [option("jacobian_product", n * n, "common Jacobian reduction", "independent polynomial blocks")]
    if tag == "block_decomposition":
        exact = option("metric_commutant", n ** 3, "commuting metric projectors", "reconstruction")
        support = option("coordinate_sectors", n, "common support", "metric separation")
        if mode in ("direct", "classical", "compose"):
            return [exact]
        return [support, exact]
    if tag == "tangent_observable":
        direct = option("ambient_tangent", n * max(1, len(problem["word"])),
                        "ordered derivative product", "affine witness")
        cached = option("cached_tangent", n * n * max(1, len(set(problem["word"]))),
                        "anchor Jacobians", "affine witness")
        if mode in ("classical", "direct", "fixed"):
            return [direct, cached]
        closure = option("lump_then_differentiate", n * (len(problem["points"]) + n),
                         "polynomial quotient", "chain rule", "affine witness")
        reuse = [option("reuse_quotient", 0, "source replay", "new output decoder", "affine witness")] if reusable else []
        if mode == "compose":
            return [*reuse, closure]
        return [*reuse, closure, direct, cached]
    if tag == "linear_solve":
        ordinary = option("fraction_free", n ** 3, "unique original solve")
        general = option("exact_elimination", n ** 3 + n, "original affine disposition")
        if mode in ("direct", "classical"):
            return [ordinary, general]
        structured = [
            option("shift_toeplitz", n * n, "shift displacement", "structured recurrence", "original residual"),
            option("shift_hankel", n * n + 1, "reversal", "structured recurrence", "original residual"),
            option("reciprocal_rank", n * n + 2, "reciprocal rank", "distinct nodes", "original residual"),
            option("permuted_shift", 2 * n * n + 1, "path and matching", "shift structure", "original residual"),
        ]
        block = option("sector_solves", n * n - 1, "invertible common sectors",
                       "unique child systems", "original lift")
        if mode == "structured":
            return structured
        if mode == "compose":
            return [block]
        if mode == "fixed":
            return [*structured[:2], ordinary, general]
        if n <= 2:
            return [option("exact_elimination", 0, "original affine disposition"), *structured]
        deferred = []
        if policy != "comparison" and problem.get("operators"):
            deferred.append(option("commutant_sector_solves", 3 * n * n,
                                   "dense commuting sectors", "unique child systems", "original lift"))
        return [block, *structured, *deferred, ordinary, general]
    return []


def bareiss_estimate(n):
    """Iteration count for the common nonsingular, dominant Bareiss path."""
    return 4 * n * (n * n - 1) // 3 + 7 * n * (n + 1) + n * (n - 1) + 1


def order_tight_linear_routes(problem, choices, work):
    """Recognize cheap original shifts and favor the appropriate exact fallback."""
    a = problem["matrix"]
    n = len(a)

    def has_shift(reverse):
        for i in range(1, n):
            for j in range(1, n):
                work.tick()
                left, right = (n - j - 1, n - j) if reverse else (j, j - 1)
                if a[i][left] != a[i - 1][right]:
                    return False
        return True

    shift = "shift_toeplitz" if has_shift(False) else "shift_hankel" if has_shift(True) else None
    repeated_row = False
    if shift is None:
        work.tick(n * n)
        repeated_row = len({tuple(row) for row in a}) < n
    exact_first = "exact_elimination" if repeated_row else "fraction_free"
    # Retain every route. These meter-dependent ranks only change order and
    # the reserve for attempts that have yet to enter construction.
    precedence = {"shift_toeplitz": 7, "shift_hankel": 7, "reciprocal_rank": 1,
                  exact_first: 2, "permuted_shift": 4, "sector_solves": 5,
                  "commutant_sector_solves": 6}
    if shift is not None:
        precedence[shift] = 0
    return [Route(choice.name, precedence.get(choice.name, 3), choice.obligations,
                  choice.product_policy) for choice in choices], shift



class Search:
    def __init__(self, meter, mode="auto", knowledge=None, max_attempts=120, policy="qualified"):
        self.meter = meter
        self.mode = mode
        self.knowledge = knowledge
        self.max_attempts = max_attempts
        self.policy = policy
        self.attempts = 0
        self.trace = []
        self.verified = {}
        self.visiting = set()
        self.represented = 0
        self.verify_ns = 0
        self.execution_ns = 0
        self.discovery_ns = 0
        self.discovery_work = 0
        self.execution_work = 0
        self.verify_work = 0
        self.verify_peak_bits = 0
        self.admission_meter = Budget(MAX_WORK, meter.max_bits)
        self.replay_cache = check.ReplayCache(self.admission_meter)
        self.fresh_replay_saved_work = 0
        self.fresh_replay_hits = 0
        self.start = perf_counter_ns()
        self.cpu_start = process_time_ns()
        self.first_representation_ns = None
        self.first_verified_ns = None

    def track(self, route, phase, subject_key, operation):
        before, ops = perf_counter_ns(), self.meter.work
        state = "complete"
        reason = None
        try:
            return operation()
        except BudgetStop as error:
            state, reason = "open", str(error)
            raise
        except (ValueError, ArithmeticError) as error:
            state, reason = "rejected", str(error)
            raise
        finally:
            elapsed = perf_counter_ns() - before
            delta = self.meter.work - ops
            if phase == "discovery":
                self.discovery_ns += elapsed
                self.discovery_work += delta
            if phase == "execution":
                self.execution_ns += elapsed
                self.execution_work += delta
            entry = {"route": route, "phase": phase, "status": state,
                     "subject": subject_key, "work": delta, "wall_ns": elapsed}
            if reason:
                entry["reason"] = reason
            self.trace.append(entry)

    def representation(self):
        self.represented += 1
        if self.first_representation_ns is None:
            self.first_representation_ns = perf_counter_ns() - self.start

    def metric(self):
        return {**self.meter.metrics(), "wall_ns": perf_counter_ns() - self.start,
                "cpu_ns": process_time_ns() - self.cpu_start,
                "discovery_ns": self.discovery_ns, "execution_ns": self.execution_ns,
                "verification_ns": self.verify_ns, "attempts": self.attempts,
                "discovery_work": self.discovery_work, "execution_work": self.execution_work,
                "verified_work": self.verify_work,
                "verification_physical_work": (self.verify_work - self.replay_cache.saved_work
                                               - self.fresh_replay_saved_work),
                "verification_cache_hits": self.replay_cache.hits + self.fresh_replay_hits,
                "verified_peak_bits": self.verify_peak_bits,
                "representations_constructed": self.represented,
                "first_representation_ns": self.first_representation_ns,
                "first_verified_ns": self.first_verified_ns}

    def verified_claim(self, problem, evidence, depth):
        meter = self.admission_meter
        start = perf_counter_ns()
        # A final admission independently checks the original and uses a
        # fresh cache. It never trusts the search's prechecked subgoals.
        cache = self.replay_cache if depth else check.ReplayCache(meter)
        try:
            if depth:
                return check.check_envelope(problem, evidence, meter, depth, cache=cache)
            return check.validate_bound_envelope(problem, evidence, meter, depth, subject(problem), cache)
        finally:
            if depth == 0:
                self.fresh_replay_saved_work += cache.saved_work
                self.fresh_replay_hits += cache.hits
            self.verify_ns += perf_counter_ns() - start
            self.verify_work = meter.work
            self.verify_peak_bits = meter.peak_bits

    def visit(self, problem, mode=None, depth=0):
        mode = self.mode if mode is None else mode
        require(depth <= 4, "search depth")
        before = perf_counter_ns()
        key = digest(problem), mode
        self.discovery_ns += perf_counter_ns() - before
        if key in self.visiting:
            raise ValueError("cyclic route")
        if key in self.verified:
            self.trace.append({"route": "memoized", "phase": "discovery", "status": "verified",
                               "subject": key[0], "work": 0, "wall_ns": 0})
            return self.verified[key]
        choices = routes(problem, mode, bool(self.knowledge and depth == 0), self.policy)
        if self.policy == "adaptive" and problem["kind"] == "polynomial_blocks":
            from .product import support_policy
            preferred = self.track("polynomial_support", "discovery", key[0],
                                   lambda: support_policy(problem, self.meter))
            alternative = "refine" if preferred == "qualified" else "qualified"
            original, = choices
            choices = [Route(original.name, original.estimate + i, original.obligations, method)
                       for i, method in enumerate((preferred, alternative))]
        open_budget = self.meter.max_work
        available = open_budget - self.meter.work
        n = problem["dimension"]
        tight_linear = (mode == "auto" and self.policy not in ("comparison", "cheap-first")
                        and problem["kind"] == "linear_solve" and n > 2
                        and available < 2 * bareiss_estimate(n))
        confirmed_shift = None
        if tight_linear:
            choices, confirmed_shift = self.track(
                "linear_structure", "discovery", key[0],
                lambda: order_tight_linear_routes(problem, choices, self.meter))

        options = []
        for i, choice in enumerate(choices):
            heappush(options, (choice.estimate, i, choice))
        # Reserve one plausible conventional route after cheap structural
        # screening. If even that estimate does not fit, keep room for an
        # original-coordinate structured attempt as well.
        reserve = 0
        if tight_linear and (confirmed_shift is not None or available < bareiss_estimate(n)):
            reserve = available // 4
        elif tight_linear:
            reserve = min(available, bareiss_estimate(n))
        elif mode == "auto" and any(choice.name in FALLBACKS for _, _, choice in options):
            reserve = min(available // 2, 4 * n ** 3 + 1024)
        elif choices and choices[0].product_policy is not None:
            reserve = available // 4
        self.visiting.add(key)
        reservation_limited = False
        try:
            while options:
                if self.attempts >= self.max_attempts:
                    raise BudgetStop("strategy attempt cap")
                self.meter.tick()
                self.attempts += 1
                _, index, choice = heappop(options)
                r = choice.name
                header = {"route": r, "phase": "strategy", "subject": key[0],
                          "open_obligations": list(choice.obligations),
                          "heuristic_score": choice.estimate, "depth": depth}
                if choice.product_policy is not None:
                    header["product_policy"] = choice.product_policy
                speculative = reserve and r not in FALLBACKS and (choice.product_policy is None or index == 0)
                try:
                    if speculative:
                        speculative_limit = open_budget - reserve
                        if self.meter.work >= speculative_limit:
                            raise BudgetStop("remaining work reserved for conventional routes")
                        self.meter.max_work = speculative_limit
                    try:
                        evidence = self.construct(problem, r, depth, key[0], choice.product_policy)
                    except BudgetStop as error:
                        if speculative and str(error) == "work cap reached":
                            raise BudgetStop("remaining work reserved for conventional routes") from error
                        raise
                    finally:
                        self.meter.max_work = open_budget
                    if len(check.wire(evidence)) > check.EVIDENCE_BYTES:
                        raise BudgetStop("candidate wire size")
                    result = self.verified_claim(problem, evidence, depth)
                except BudgetStop as error:
                    reservation_limited |= str(error) == "remaining work reserved for conventional routes"
                    self.trace.append({**header, "status": "open", "reason": str(error)})
                    if self.meter.work >= self.meter.max_work:
                        raise
                    continue
                except (ValueError, ArithmeticError) as error:
                    self.trace.append({**header, "status": "rejected", "reason": str(error)})
                    continue
                self.trace.append({**header, "status": "verified", "open_obligations": []})
                if depth == 0:
                    self.first_verified_ns = perf_counter_ns() - self.start
                self.verified[key] = (evidence, result)
                return evidence, result
            if reservation_limited:
                raise BudgetStop("all applicable routes exhausted, declined or limited by the search reserve")
            raise BudgetStop("all applicable routes exhausted or declined")
        finally:
            self.visiting.remove(key)

    def construct(self, problem, r, depth, subject_key, product_policy=None):
        def wrap(rule, cert):
            return check.envelope(problem, {"rule": rule, "certificate": cert})

        def stage(phase, fn):
            return self.track(r, phase, subject_key, fn)

        def rank_stage(fn):
            value = stage("discovery", fn)
            self.representation()
            return value

        work = self.meter
        if r == "inherited_exact":
            import discover as prior
            import verify as legacy_check
            parsed = legacy_check.parse_problem(problem)
            if problem["kind"] == "quotient":
                _, n, operators, outputs = parsed
                value = rank_stage(lambda: prior.quotient(outputs, operators, n, work, []))
            else:
                _, n, operators, rows, b, h, word = parsed

                def infer():
                    from .exact import Factor
                    fact = Factor(rows, b, n, work)
                    if fact.obstruction is None:
                        target = h
                        for i in word:
                            target = work.action(target, operators[i], n)
                        return fact.observe(target)
                    return fact.observe(h)

                value = stage("execution", infer)
            return wrap("inherited_exact", value)
        if r in ("projected_gradient_lump", "coefficient_matrix_lump"):
            from . import poly
            dense_mode = r == "coefficient_matrix_lump"
            cert = rank_stage(lambda: poly.propose(problem, work,
                                                   closure="dense" if dense_mode else "streamed",
                                                   reduction="substitute" if dense_mode else "combine"))
            return wrap("polynomial_lump", cert)
        if r == "jacobian_product":
            from . import product
            refinements = self.trace if (product_policy or self.policy) == "refine" else None
            return wrap("polynomial_product", rank_stage(
                lambda: product.propose(problem, work, refinement_trace=refinements)))
        if r in ("coordinate_sectors", "metric_commutant"):
            from . import blocks
            constructor = coordinate_blocks if r == "coordinate_sectors" else blocks.propose
            return wrap("block_projector", rank_stage(lambda: constructor(problem, work)))
        if r in ("ambient_tangent", "cached_tangent", "lump_then_differentiate", "reuse_quotient"):
            from . import tangent
            q = None
            if r == "lump_then_differentiate":
                p = polynomial_goal(problem)
                e, res = self.visit(p, "auto", depth + 1)
                require(res["rank"] < problem["dimension"], "certified quotient retains full dimension")
                q = p, e
            if r == "reuse_quotient":
                fields_known = type(self.knowledge) is dict and set(self.knowledge) == {"problem", "evidence"}
                require(fields_known, "invalid reusable evidence record")
                p, e = (self.knowledge[key] for key in ("problem", "evidence"))
                require(type(p) is dict and p.get("kind") == "polynomial"
                        and p.get("dimension") == problem["dimension"]
                        and p.get("vector_field") == problem["vector_field"],
                        "stale quotient belongs to a different vector field")
                shape(p, self.meter)
                self.verified_claim(p, e, depth + 1)
                q = p, e
            cert = stage("execution", lambda: tangent.evaluate(problem, work, q, cached=r == "cached_tangent"))
            return wrap("tangent_quotient" if "quotient_evidence" in cert else "tangent_direct", cert)
        if r == "exact_elimination":
            return wrap("dense", stage("execution", lambda: dense(problem, work)))
        if r == "fraction_free":
            from . import displacement
            cert = stage("execution", lambda: displacement.fraction_free(linear_leaf(problem), work))
            return wrap("fraction_free", cert)
        families = {"shift_toeplitz": "toeplitz", "shift_hankel": "hankel",
                    "reciprocal_rank": "scaled-cauchy", "permuted_shift": "permuted-toeplitz"}
        if r in families:
            from . import displacement
            p = linear_leaf(problem)
            rep = rank_stage(lambda: displacement.discover(p, work, family=families[r]))
            cert = stage("execution", lambda: displacement.execute(p, rep, work))
            return wrap("structured", cert)
        if r in ("sector_solves", "commutant_sector_solves"):
            p = block_goal(problem)
            if (self.mode == "auto" and r == "sector_solves"
                    and (self.policy != "comparison" or not problem.get("operators"))):
                # Connected coordinate support is enough to skip this cheap
                # candidate. It is not a certificate of irreducibility.
                block = rank_stage(lambda: coordinate_blocks(p, work))
                chart = check.envelope(p, {"rule": "block_projector", "certificate": block})
                proof = self.verified_claim(p, chart, depth + 1)
            else:
                scope = "compose" if r == "commutant_sector_solves" else "auto"
                chart, proof = self.visit(p, scope, depth + 1)
            require(proof.get("proper_reduction"), "no smaller certified common sectors")
            cert = chart["proof"]["certificate"]
            parts, basis = stage("discovery", lambda: check.block_children(problem, cert, work))
            children, joined = [], []
            for part in parts:
                child, result = self.visit(part, "auto", depth + 1)
                require(result["kind"] == "unique", "sector is not uniquely solvable")
                from .common import vector
                joined.extend(vector(result["solution"], part["dimension"], work, 4096))
                children.append(child)
            solution = stage("execution", lambda: [dot(row, joined, work) for row in basis])
            return wrap("block_solve", {"decomposition": chart, "children": children, "solution": solution})
        raise ValueError("unsupported route")


def solve(problem, mode, max_work, max_bits, knowledge=None, max_attempts=120, policy="qualified"):
    require(policy in POLICIES, "unsupported scheduling policy")
    engine = Search(Budget(max_work, max_bits), mode, knowledge, max_attempts, policy)
    try:
        shape(problem, engine.meter)
    except BudgetStop as error:
        return {"status": "open", "reason": str(error), "trace": engine.trace, "metrics": engine.metric()}
    except ValueError as error:
        return {"status": "unsupported", "reason": str(error), "trace": engine.trace, "metrics": engine.metric()}
    try:
        evidence, result = engine.visit(problem)
        return {"status": "verified", "result": result, "evidence": evidence,
                "trace": engine.trace, "metrics": engine.metric()}
    except BudgetStop as error:
        return {"status": "open", "reason": str(error), "trace": engine.trace, "metrics": engine.metric()}
