"""Replay all level and energy references on the unmodified solver wire."""
import argparse
import csv
from fractions import Fraction as Q
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculus import invoke, reviewer, read, QA, FORMAT


def units(pair):
    return [int(Q(x)*10**15) for x in pair]


def run(exe, only_energy=False):
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    with (QA/"a13windows.csv").open(newline="", encoding="utf-8") as f:
        rows = {int(r["level"]):r for r in csv.DictReader(f)}
    assert list(rows) == list(range(2,333))
    energies = [r for r,d in rows.items() if d["cells"]]
    report = {}
    if not only_energy:
        for i, d in rows.items():
            req = read(QA/"scale.request.json")
            req["goal"]["level"] = i
            expect = dict(Y=i*i,X=i**3,dimension=int(d["dimension"]),cutoff=int(d["K"]),
                          contained=bool(int(d["contained"])), aperture_ok=bool(int(d["aperture_ok_n8"])),
                          green_ok=bool(int(d["green_scale_ok"])),
                          raw_cutoff=int(d["raw_for_aperture_ge_2"]) if i>2 else None)
            req["objective"]["conclusion"] = expect
            r = invoke(exe, "solve", req)
            assert r["objective_met"], i
            c, _ = reviewer.check(req["goal"], r["evidence"])
            assert c == r["conclusion"] and all(c[k]==v for k,v in expect.items())
            for key in ("aperture", "A"):
                a,b = map(Q, c[key])
                assert Q(int(d[key+"_lo"]),10**15) <= a <= b <= Q(int(d[key+"_hi"]),10**15)
            if i % 20 == 0:
                print("Scale through", i, flush=True)
        print("PASS 331 scales",flush=True)
    for i in [*energies,28,307]:
        d = rows[i]
        req = read(QA/"scale.request.json")
        req["limits"].update(replay_work=10**9, construct_work=10**9)
        req["goal"] = dict(format=FORMAT,kind="energy.literal_window",op="both",
                           formula="literalG-v1", window=dict(level=i,Y=i*i,X=i**3),precision_bits=96)
        req["objective"].update(scope="finite_window",conclusion=dict(assessment="enclosed"))
        start = perf_counter()
        r = invoke(exe, "solve", req)
        elapsed = perf_counter()-start
        assert r["objective_met"], r
        ev = r["evidence"]
        start = perf_counter()
        c, cost = reviewer.check(req["goal"], ev, max_work=10**9)
        review = perf_counter()-start
        w = ev["result"]["proof"]["witness"]
        for a,b in (("through_X","events_through_X"),("through_Y","events_through_Y"),("event_at_X","event_at_X")):
            assert w[a] == int(d[b])
        for k,v in c["cell_counts"].items():
            assert v == int(d[k]), (k, v, d[k])
        for key,pair in (("full",c["full"]),("pos",w["coarse_positive"]),("refined_pos",c["positive"])):
            assert units(pair) == [int(d[key+"_lo"]), int(d[key+"_hi"])], (key, pair)
        if i in (28,289,307):
            assert Q(c["positive"][1]) < Q(c["full"][0])
        digest = reviewer.digest(ev)
        if i in report:
            assert digest==report[i]["sha256"], "repeated evidence changed"
        report[i] = dict(sha256=digest, construction_and_replay=elapsed, independent=review,
                         work=cost, proof_bytes=len(reviewer.raw(ev)), result=c, witness=w)
        print("PASS energy", i, cost, round(elapsed,3), round(review,3), flush=True)
    assert len(report)==15
    return report


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("binary",type=Path)
    ap.add_argument("--energy-only",action="store_true")
    ap.add_argument("--out",type=Path)
    args = ap.parse_args()
    result = run(args.binary.resolve(), args.energy_only)
    if args.out:
        args.out.write_text(json.dumps(result,indent=2)+"\n", encoding="utf-8",newline="\n")
