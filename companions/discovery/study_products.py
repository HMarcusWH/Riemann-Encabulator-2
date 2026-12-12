"""Opt-in repeated-word study. The private graph never enters admission."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from campaign_cases import BITS, digest, generate, require, wire
from strategy.common import Budget, BudgetStop, plain, rows_times
import verify

MAX_BYTES, MAX_NODES, MAX_WORK = 128 * 1024, 64, 100_000
REPEATS = 5


def inputs(problem, meter):
    require(meter.max_work <= MAX_WORK and meter.max_bits <= BITS, "study limits exceeded")
    parsed = verify.parse_problem(problem, meter)
    require(parsed[0] == "observable" and parsed[-1], "expected a nonempty observable word")
    require(len(wire(problem)) <= verify.MAX_PROBLEM_BYTES, "oversized original")
    return parsed


def direct(problem, meter):
    _, _, operators, _, _, row, word = inputs(problem, meter)
    for symbol in word:
        row = verify.right_action(row, operators[symbol], meter)
    return row


def motif_cuts(word):
    """Propose cuts by repeatedly merging a frequent adjacent, ordered token pair."""
    require(0 < len(word) <= verify.MAX_WORD, "invalid motif length")
    # A token is a half-open interval. Ties use first occurrence. Count only
    # disjoint matches for each pair, including runs of identical tokens.
    tokens = [(i, i + 1) for i in range(len(word))]
    cuts = {}
    while len(tokens) > 1:
        keys = [tuple(word[lo:hi]) for lo, hi in tokens]
        hits = {}
        for i, pair in enumerate(zip(keys, keys[1:])):
            matches = hits.setdefault(pair, [])
            if not matches or matches[-1] + 1 < i:
                matches.append(i)
        starts = set(max(hits.values(), key=len))
        if len(starts) < 2:
            break
        merged = []
        for i, (lo, hi) in enumerate(tokens):
            if i in starts:
                end = tokens[i + 1][1]
                cuts[lo, end] = hi
                merged.append((lo, end))
            elif i - 1 not in starts:
                merged.append((lo, hi))
        tokens = merged

    def finish(lo, hi):
        if hi - lo > 1:
            mid = (lo + hi) // 2
            cuts[tokens[lo][0], tokens[hi - 1][1]] = tokens[mid][0]
            finish(lo, mid)
            finish(mid, hi)

    finish(0, len(tokens))
    return cuts


def product_count(word, cuts):
    """Count exactly the distinct composite nodes the interning builder would visit."""
    seen = set()

    def visit(lo, hi):
        key = tuple(word[lo:hi])
        if hi - lo > 1 and key not in seen:
            seen.add(key)
            mid = cuts.get((lo, hi), (lo + hi) // 2)
            visit(lo, mid)
            visit(mid, hi)

    visit(0, len(word))
    return len(seen)


def plan(word, n, uses):
    """Compare dense rational operation bounds, charging a full replay per use."""
    require(type(uses) is int and 1 <= uses <= 4, "invalid use count")
    candidate = motif_cuts(word)
    balanced, motif = product_count(word, {}), product_count(word, candidate)
    products = min(balanced, motif)
    direct_work = 2 * n**2 * len(word) * uses
    build_work = 2 * n**3 * products
    replay_work = build_work + 2 * n**2
    graph_work = build_work + replay_work * uses
    policy = "motif" if motif < balanced else "balanced"
    fits = products + len(set(word)) <= MAX_NODES and replay_work <= MAX_WORK
    return dict(balanced_products=balanced, motif_products=motif, proposal=policy,
                direct_work=direct_work, graph_work_bound=graph_work,
                prefer=policy if fits and graph_work < direct_work else "direct")


def build(problem, meter, *, motifs=False):
    """Intern identical ordered subwords while eagerly forming their products."""
    _, n, operators, _, _, _, word = inputs(problem, meter)
    cuts = {}
    if motifs:
        candidate = motif_cuts(word)
        if product_count(word, candidate) < product_count(word, {}):
            cuts = candidate
    nodes, products, known = [], [], {}
    size = 0

    def visit(lo, hi):
        nonlocal size
        key = tuple(word[lo:hi])
        if key in known:
            return known[key]
        node = [lo, hi]
        if hi - lo == 1:
            product = operators[word[lo]]
        else:
            mid = cuts.get((lo, hi), (lo + hi) // 2)
            left, right = visit(lo, mid), visit(mid, hi)
            product = rows_times(products[left], products[right], n, meter)
            node.extend((left, right, plain(product)))
        size += len(wire(node)) + 1
        if size > MAX_BYTES or len(nodes) >= MAX_NODES:
            raise BudgetStop("product graph size cap")
        known[key] = len(nodes)
        nodes.append(node)
        products.append(product)
        return known[key]

    visit(0, len(word))
    data = wire(dict(original=digest(problem), nodes=nodes))
    if len(data) > MAX_BYTES:
        raise BudgetStop("product graph byte cap")
    return data


def replay(problem, data, meter):
    """Reconstruct every interval and check its matrix from verified predecessors."""
    require(type(data) is bytes and len(data) <= MAX_BYTES, "oversized or invalid graph")
    try:
        graph = json.loads(data)
        require(wire(graph) == data, "noncanonical graph")
    except RecursionError as exc:
        raise ValueError("graph nesting exceeded") from exc
    verify.fields(graph, "original", "nodes")
    nodes = graph["nodes"]
    require(type(nodes) is list and 0 < len(nodes) <= MAX_NODES, "invalid node count")
    _, n, operators, _, _, target, word = inputs(problem, meter)
    require(graph["original"] == digest(problem), "stale graph")
    words, products, used = [], [], set()
    for i, node in enumerate(nodes):
        require(type(node) is list and len(node) in (2, 5), "invalid node")
        lo = verify.index(node[0], 0, len(word), "start")
        hi = verify.index(node[1], lo + 1, len(word) + 1, "stop")
        if len(node) == 2:
            part = [word[lo]]
            product = operators[word[lo]]
        else:
            left, right = (verify.index(ref, 0, i, "predecessor") for ref in node[2:4])
            used.update((left, right))
            part = words[left] + words[right]
            product = verify.matrix(node[4], n, n, verify.EVIDENCE_DIGITS, meter)
            for row, claimed in zip(products[left], product, strict=True):
                require(verify.right_action(row, products[right], meter) == claimed, "wrong product")
        require(part == word[lo:hi], "wrong ordered interval")
        words.append(part)
        products.append(product)
    require(words[-1] == word, "wrong root word")
    require(used == set(range(len(nodes) - 1)), "unused node")
    return verify.right_action(target, products[-1], meter)


def measure(problem, *, motifs=False, uses=1):
    # Alternate the two routes and exclude one warm-up pair. Charge construction
    # separately so eager verification cannot disguise its one-use cost.
    require(type(uses) is int and 1 <= uses <= 4, "invalid use count")
    times = {key: [] for key in ("direct", "build", "replay", "build_and_replay")}
    for cycle in range(REPEATS + 1):
        work, ns = {}, {}

        def timed(name, fn, *args, **kwargs):
            meter = Budget(MAX_WORK, BITS)
            start = perf_counter_ns()
            result = fn(problem, *args, meter, **kwargs)
            elapsed = perf_counter_ns() - start
            ns[name] = ns.get(name, 0) + elapsed
            work[name] = work.get(name, 0) + meter.work
            return result

        for route in (("direct", "graph") if cycle % 2 else ("graph", "direct")):
            if route == "direct":
                baselines = [timed("direct", direct) for _ in range(uses)]
            else:
                data = timed("build", build, motifs=motifs)
                checked = [timed("replay", replay, data) for _ in range(uses)]
        require(checked == baselines, "row mismatch")
        if cycle:
            ns["build_and_replay"] = ns["build"] + ns["replay"]
            for key, value in ns.items():
                times[key].append(value)

    # Full original replay is an independent control outside the timed kernels.
    import discover
    _, n, _, rows, rhs, _, word = verify.parse_problem(problem)
    cert = discover.evidence_for_observation(rows, rhs, baselines[0], n, discover.Work(MAX_WORK, BITS), [])
    control = verify.verify(problem, discover.pack(problem, cert))
    require(control["kind"] == "forced", "original replay failed")
    work["build_and_replay"] = work["build"] + work["replay"]
    return dict(dimension=n, length=len(word), prefix=word[:4], repetitions=len(word) // 4,
                original=digest(problem), full_replay=control["kind"], graph_bytes=len(data),
                nodes=len(json.loads(data)["nodes"]), work=work,
                median_ns={key: median(series) for key, series in times.items()})


def motif_comparison(problem, family, uses):
    """Measure both graph shapes, even when the arithmetic estimate prefers direct action."""
    word, n = problem["word"], problem["dimension"]
    prediction = plan(word, n, uses)
    rows = {}
    for label, motifs in (("balanced", False), ("proposed", True)):
        row = measure(problem, motifs=motifs, uses=uses)
        # A partial motif at either boundary need not be a four-symbol repetition.
        del row["prefix"], row["repetitions"]
        rows[label] = row
    selected = rows["proposed"]
    require(selected["nodes"] == min(prediction["balanced_products"], prediction["motif_products"])
            + len(set(word)) and selected["work"]["direct"] == prediction["direct_work"]
            and selected["work"]["build_and_replay"] <= prediction["graph_work_bound"],
            "proposed work or node count differs")
    return dict(family=family, uses=uses, word=word, plan=prediction, **rows)


def motif_study():
    cases = []
    for n in (4, 6):
        base, _ = generate((0, 2, True, 128, 32, "original"), n, variant=1)
        patterns = {"shifted": [1] + [0, 1, 0, 0, 1] * 25 + [1, 0],
                    "generated": base["word"], "alternating": [0, 1] * 64}
        for family, word in patterns.items():
            for uses in (1, 4):
                cases.append(motif_comparison(dict(base, word=word), family, uses))
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--motifs", action="store_true", help="compare nonaligned repeated subwords")
    cases = []
    args = parser.parse_args()
    if args.motifs:
        cases = motif_study()
    else:
        for dimension in (4, 6):
            base, _ = generate((0, 2, True, 4, 32, "original"), dimension, variant=1)
            for repeats in (1, 4, 16, 32):
                cases.append(measure(dict(base, word=base["word"] * repeats)))
    name = "ordered-motif-products-v1" if args.motifs else "repeated-word-products-v1"
    report = dict(study=name, trials=REPEATS, warmups=1, cases=cases,
                  caps=dict(bytes=MAX_BYTES, nodes=MAX_NODES, work_per_stage=MAX_WORK, bits=BITS))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as stream:
        stream.write(wire(report) + b"\n")


if __name__ == "__main__":
    main()
