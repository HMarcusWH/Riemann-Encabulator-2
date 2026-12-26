"""Generate and independently replay pinned binary and general W3 descent groups."""
import argparse
from collections import defaultdict
from fractions import Fraction
from heapq import heappop, heappush
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "verification"))
from check_w3_trace import check_w3_trace, require  # noqa: E402

PIN = "e639d12716cb8626b615a9c94b430b1246593dbd"
WIDTHS = {2:9, 3:29, 4:73, 6:257, 8:625, 10:1241}


def encode(v):
    return [[label, str(value)] for label, value in sorted(v.items()) if value]


def binary(z, f, lo):
    rem = {key: Fraction(v) for key,v in f.items()}
    steps = []
    heap = []
    def queue(e):
        heappush(heap, (tuple(-x for x in z.key(e)), e))
    for e in rem:
        queue(e)
    while rem:
        _, e = heappop(heap)
        if e not in rem:
            continue
        w, col, divisor = z.get_pivot(e, lo)
        scale = rem[e] / divisor
        steps.append(dict(phase="pivot", key=list(z.key(e)),
                          terms=encode({q: c*scale for q,c in w.items()})))
        for row in col:
            if row not in rem:
                queue(row)
        z.axpy(rem, col, -scale)
    return steps


def window(z, width):
    edges = z.all_edges(width)
    require(width != 10 or len(edges) == 1662, "wrong size")
    columns = [z.boundary({e:1}) for e in edges]
    count = 0
    for target in z.cycles(columns):
        f = {edges[j]:v for j,v in target.items()}
        case = dict(goal=dict(mods=[0,2], target=encode(f), window=[0,width]),
                    evidence=dict(steps=binary(z, f, 0)))
        check_w3_trace(**case)
        count += 1
        if count == 1:
            yield case
    require(count == WIDTHS[width], f"width {width}, wrong count")
    print(width, len(edges), count, flush=True)


def general(u, z, G, source):
    """Call all reducer phases directly, bypassing small_witness."""
    if G.mods == (0,2):
        return binary(z, source, min(z.key(e)[3] for e in source))
    if not G.mods.count(0) or G.mods == (0,):
        return [dict(phase="base", terms=encode(u.reduce_closed(G, source)))]
    B = u.Group(G.mods[1:])
    steps = []
    rem = dict(source)

    def use(phase, witness):
        if witness:
            steps.append(dict(phase=phase, terms=encode(witness)))
            for q,c in witness.items():
                u.axpy(rem, u.eps(G, q), -c)

    use("high", u.reduce_high(G, rem)[1])
    use("two", u.reduce_two(G, rem)[1])
    group = {}
    for (i, triple), c in u.wedge(B, rem).items():
        u.axpy(group, u.wedge_lift(B, i, triple, c))
    use("wedge", group)
    for i in sorted({X[0][0] for X,Y in rem if u.span((X,Y))}):
        def interval():
            return {e:v for e,v in rem.items() if u.span(e) and e[0][0][0] == i}
        use("total", u.lift_total(B, i, u.total(B, interval())))
        use("unit", u.unit_lift(G, i, interval()))
    slices = defaultdict(dict)
    for e,v in rem.items():
        slices[e[0][0][0]][tuple(tuple(a[1:] for a in p) for p in e)] = v
    children = []
    for i, sub in sorted(slices.items()):
        if B.mods == (3,):
            scale = sub[(((0,), (0,)), ((1,), (2,)))]
            part = encode({q:scale*c for q,c in u.rescue_three(i).items()})
        else:
            part = general(u, z, B, sub)
        children.append(dict(slice=i, steps=part))
    if children:
        steps.append(dict(phase="slices", children=children))
    return steps


def cases(z, u):
    for lo in (-1,0):
        f = z.sample()
        yield dict(goal=dict(mods=[0,2], target=encode(f), window=[lo,lo+2]),
                   evidence=dict(steps=binary(z, f, lo)))
    for mods, widths in [([0,4], (2,4)), ([0,6], (2,6))]:
        G = u.Group(mods)
        points = defaultdict(list)
        for X in combinations_with_replacement(product(*(range(n) for n in widths)), 2):
            points[G.add(*X)].append(X)
        edges = sorted((X,Y) for line in points.values() for X,Y in product(line,repeat=2) if X != Y)
        last = list(z.cycles(map(u.boundary,edges)))[-1]
        f = {edges[j]: Fraction(v) for j,v in last.items()}
        yield dict(goal=dict(mods=mods, target=encode(f), window=[]),
                   evidence=dict(steps=general(u,z,G,f)))
    from w3_rank import V
    from w3_skew import six
    for mods, witness in (
        ([0,4], {V(u.Group([4]), -2, 4, (1,), (2,), (0,), (1,)):1}),
        ([0,4], six(u.Group([4]), 1, (1,), (2,))),
        ([0,0,0,0], u.wedge_lift(u.Group([0,0,0]), 3, (0,1,2), 2)),
    ):
        f = {}
        G = u.Group(mods)
        for q,c in witness.items():
            u.axpy(f, u.eps(G,q), c)
        trace = general(u,z,G,f)
        if mods == [0,4] and len(witness) == 6:
            # Exercise the actual six-column grouping too.
            yield dict(goal=dict(mods=mods, target=encode(f), window=[]),
                       evidence=dict(steps=[dict(phase="two", terms=encode(witness))]))
        yield dict(goal=dict(mods=mods, target=encode(f), window=[]),
                   evidence=dict(steps=trace))
    f = {tuple(tuple((4,*a) for a in p) for p in edge): c for edge,c in z.sample().items()}
    yield dict(goal=dict(mods=[0,0,2], target=encode(f), window=[]),
               evidence=dict(steps=general(u,z,u.Group([0,0,2]),f)))
    A = u.Group([0,3])
    f = {}
    for q,c in u.rescue_three(0).items():
        u.axpy(f, u.eps(A,q), c)
    yield dict(goal=dict(mods=[0,3], target=encode(f), window=[-1,0]),
               evidence=dict(steps=general(u,z,A,f)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bs", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--widths", type=int, nargs="+", choices=WIDTHS, default=[])
    args = parser.parse_args()
    require(__debug__, "upstream needs assertions enabled")
    root = args.bs.resolve()
    require(subprocess.check_output(["git","-C",root,"rev-parse","HEAD"], text=True).strip() == PIN,
            "wrong BS commit")
    require(not subprocess.check_output(["git","-C",root,"status","--porcelain","--","roadmap"]),
            "expected clean BS roadmap")
    sys.path.insert(0, str(root/"roadmap"))
    import w3_z_c2 as z
    for width in args.widths:
        list(window(z, width))
    if args.out:
        import w3_unit as u
        samples = []
        for case in cases(z,u):
            check_w3_trace(**case)
            samples.append(case)
        with args.out.open("x") as out:
            print(json.dumps(samples, sort_keys=True, separators=(",",":")), file=out)
