"""Cross-check raw observations, coverage, clocks and the public inventory."""
import argparse
import ast
from collections import Counter
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from statistics import median

from panel import panel, canonical, expect
from run import ROOT, sources

LAYERS = {
    "B07":["b07/peer.py"],
    "B11":["b11/peer.py"],
    "C06":["c06/peer.py","c06/green.py","c06/window.py"],
    "Z3":["z3bridge.py"],
    "server":["peer_server.py"],
    "tests":["c06/tests.py","c06/green_tests.py","b07/tests.py","b11/tests.py"],
    "measurement":["run.py","panel.py","replay.py","wire.py","routes.py","audit.py","sweep.py"]
}


def need(cond,msg):
    if not cond:
        raise ValueError(msg)


def counts():
    by_group = {}
    for group,names in LAYERS.items():
        total = nonempty = controls = 0
        for path in names:
            text = (ROOT/path).read_text(encoding="utf-8")
            total += len(text.splitlines())
            nonempty += sum(bool(line.strip()) and not line.lstrip().startswith("#")
                            for line in text.splitlines())
            controls += sum(f.end_lineno-f.lineno+1 for f in ast.parse(text).body
                            if isinstance(f,ast.FunctionDef) and f.name=="controls")
        by_group[group] = dict(physical=total,nonblank_noncomment=nonempty,control_spans=controls)
    return by_group


def read(name):
    with (ROOT/"catalogue"/name).open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def inventory():
    data = read("software.csv")
    ids = {x["id"] for x in data}
    need(len(ids)==len(data)==60,"software")
    links = {s for x in data for s in x["sources"].split(" | ")}
    need(len(links)==88 and all(s.startswith("https://") for s in links),"links")
    tasks = read("tasks.csv")
    need(len(tasks)==len({x["id"] for x in tasks})==34,"tasks")
    need(all(set(x["ids"].split(" | "))<=ids for x in tasks),"unknown comparator")
    routes = json.loads((ROOT/"catalogue/routes.json").read_bytes())
    need(set(routes)=={"W"+str(i) for i in range(71,89)},"routes")
    planned = read("targets.csv")
    names = {r["case_id"] for r in planned}
    expected = {p+str(i).zfill(2)+c for p,n in [("V",62),("C",6),("B",12)]
                for i in range(1,n+1) for c in "ABCDEF"}
    need(len(planned)==len(names) and names==expected,"planned controls")
    variants = read("variants.csv")
    need({r["id"] for r in variants}=={f"V{i:02}" for i in range(1,63)} and
         len(variants)==62 and len({r["kind"] for r in variants})==16,"variants")
    for row in routes.values():
        sub = [v for v in planned if v["case_id"][:-1]==row["id"]]
        need(len(sub)==6 and all(v["target"]==row["contract"] and
                                v["variant"]==row["rule"] for v in sub),"route parity")
    return dict(entries=len(ids),sources=len(links),tasks=len(tasks),planned=len(names))


def audit(data,wire,routes,sweep):
    need([r["r"] for r in sweep["rows"]]==list(range(5,29)),"level inventory")
    need(sweep["source"]=="synthetic" and sweep["denominator"]==10**12 and
         sweep["epsilon"]=="1/4" and sweep["rejected"]=="underpaid full energy","sweep")
    for x in sweep["rows"]:
        need(0 < x["q"] and (1+Fraction(x["q"],10**12))**4<=x["r"]**3,"sweep quotient")
        need(x["distinct"]==(x["positive"][1]<x["full"][0])==(x["r"]==28),"energy sign")
    need(data["sha256"]==sources(),"changed benchmark implementation")
    mcp = wire["competitor"]["cases"]
    cases = data["cases"]
    need(set(cases)==set(mcp)=={key for key,*_ in panel()},"panel")
    observations = {}
    total = 0
    for key,peer,q in panel():
        r,w = cases[key],mcp[key]
        expect(key,q,r["review"])
        need(canonical(r["question"])==canonical(q),"substituted question")
        raw = canonical(r["proof"])
        need(len(raw)==r["payload_bytes"] and hashlib.sha256(raw).hexdigest()==w["proof_sha256"],"proof")
        need(canonical(r["review"])==canonical(w["review"]) and
             r["rejected"]==w.get("rejected",[]),"transport changed verdict")
        total += len(r["rejected"])
        trials = r["ns_produce_json_review"]
        need(len(trials)==data["samples"]>0 and all(len(t)==3 and
             all(type(n) is int and n>0 for n in t) for t in trials),"timing")
        medians = [round(median(t)/1e6,4) for t in zip(*trials)]
        observations[key] = dict(proof_bytes=len(raw),median_ms=medians)
    need(total==44,"substitution count")
    g = cases["C06-split"]["proof"]
    need(g["energy"]["full"][0]>g["energy"]["positive"][1],"sign separation")
    need(Fraction(g["root"]["q"])<=Fraction(272,1000),"level 28 comparison")
    if routes:
        need(len(routes)==7,"profile count")
        c = Counter(x for p in routes.values() for x in p["workflows"].values())
        need(c=={"absent":126,"handoff":6,"wrong selector":1},"pinned baseline")
        need(wire["alpha12"]["W68"]["observed"]=="J06","W68 observation")
    return dict(line_counts=counts(),catalogue=inventory(),samples=data["samples"],
                observations=observations,substitutions=total)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    folder = parser.parse_args().folder
    load = lambda name:json.loads((folder/(name+".json")).read_bytes())
    print(json.dumps(audit(load("peer"),load("wire"),
                           load("routes") if (folder/"routes.json").exists() else None,load("sweep")),
                     indent=2,sort_keys=True))
