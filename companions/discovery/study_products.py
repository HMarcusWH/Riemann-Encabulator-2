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


def build(problem, meter):
    """Intern identical ordered subwords while eagerly forming their products."""
    _, n, operators, _, _, _, word = inputs(problem, meter)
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
            mid = (lo + hi) // 2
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


def measure(problem):
    # Alternate the two routes and exclude one warm-up pair. Charge construction
    # separately so eager verification cannot disguise its one-use cost.
    times = {key: [] for key in ("direct", "build", "replay", "build_and_replay")}
    for cycle in range(REPEATS + 1):
        meters, ns = {}, {}

        def timed(name, fn, *args):
            meter = meters[name] = Budget(MAX_WORK, BITS)
            start = perf_counter_ns()
            result = fn(problem, *args, meter)
            ns[name] = perf_counter_ns() - start
            return result

        for route in (("direct", "graph") if cycle % 2 else ("graph", "direct")):
            if route == "direct":
                baseline = timed("direct", direct)
            else:
                data = timed("build", build)
                checked = timed("replay", replay, data)
        require(checked == baseline, "row mismatch")
        if cycle:
            ns["build_and_replay"] = ns["build"] + ns["replay"]
            for key, value in ns.items():
                times[key].append(value)

    # Full original replay is an independent control outside the timed kernels.
    import discover
    _, n, _, rows, rhs, _, word = verify.parse_problem(problem)
    cert = discover.evidence_for_observation(rows, rhs, baseline, n, discover.Work(MAX_WORK, BITS), [])
    control = verify.verify(problem, discover.pack(problem, cert))
    require(control["kind"] == "forced", "original replay failed")
    work = {key: meter.work for key, meter in meters.items()}
    work["build_and_replay"] = work["build"] + work["replay"]
    return dict(dimension=n, length=len(word), prefix=word[:4], repetitions=len(word) // 4,
                original=digest(problem), full_replay=control["kind"], graph_bytes=len(data),
                nodes=len(json.loads(data)["nodes"]), work=work,
                median_ns={key: median(series) for key, series in times.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    cases = []
    args = parser.parse_args()
    for dimension in (4, 6):
        base, _ = generate((0, 2, True, 4, 32, "original"), dimension, variant=1)
        for repeats in (1, 4, 16, 32):
            cases.append(measure(dict(base, word=base["word"] * repeats)))
    report = dict(study="repeated-word-products-v1", trials=REPEATS, warmups=1, cases=cases,
                  caps=dict(bytes=MAX_BYTES, nodes=MAX_NODES, work_per_stage=MAX_WORK, bits=BITS))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as stream:
        stream.write(wire(report) + b"\n")


if __name__ == "__main__":
    main()
