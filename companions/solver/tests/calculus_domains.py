"""Cross-language contract sweep for all registered calculus operations and subjects.

Try one structural mutation at a time. A stale input hash would make every
negative control pass, so exercise the independent reconstruction before wire
comparison. Where both sides admit a changed object, replay the whole receipt.
"""
from collections import Counter
from copy import deepcopy
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculus import QA, ROOT, request, read, reviewer
from calculus_composition import v, object_of
import check_solver_calculus as calc


def mutations(value, path=()):
    if type(value) is list:
        yield path, "1"*len(value)
        yield path, {}
        if value:
            yield path, value[:-1]
            yield path, value+[value[-1]]
            yield from mutations(value[0], path+(0,))
    elif type(value) is dict:
        if path:
            yield path, list(value)
            yield path, dict(value,extra="5")
        for key,item in value.items():
            if key not in ("op","kind","format"):
                yield from mutations(item,path+(key,))
    elif type(value) is int:
        yield path, str(value)
        yield path, bool(value)
    elif type(value) is bool:
        yield path, int(value)
    elif type(value) is str:
        yield path, [value]
        if value.isdigit():
            yield path, int(value)
    elif value is None:
        yield path, False


def replace(goal, path, other):
    clone = current = deepcopy(goal)
    for k in path[:-1]:
        current = current[k]
    current[path[-1]] = other
    return clone


def native(binary, command, q, path):
    path.write_bytes(calc.raw(q))
    run = subprocess.run([binary,command,"--request",path],capture_output=True,timeout=60)
    if run.returncode == 2:
        assert "error" in json.loads(run.stderr), run.stderr[:200]
        return None
    assert run.returncode == 0, (command,run.returncode,run.stderr[:300])
    result = json.loads(run.stdout)
    assert result["status"] == ("checked" if command=="solve" else "planned"), result
    return result


def reconstruct(goal, result):
    try:
        return calc._reconstruct(goal,result,65536,max_work=10**7,limit_error=OverflowError)[0]
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,ZeroDivisionError):
        return None


def operations(binary, path):
    with (QA/"variants.csv").open(newline="",encoding="utf-8") as file:
        variants = list(csv.DictReader(file))
    cases = read(QA/"examples.json")
    assert set(cases) == {row["id"] for row in variants} and len(variants)==62
    # Exercise receiver shape on the same small window as V62. Full-size
    # V60 and V61 are still mandatory in the separate semantic plan.
    small = cases["V62"]["input"]
    for key,part in (("V60","c1"),("V61","s5")):
        cases[key]["input"] = dict(small[part],parents=small["parents"])
    stats = Counter()
    for row in variants:
        key = row["id"]
        q = request(row,cases[key])
        q["limits"].update(replay_work=10**7,construct_work=10**7)
        goal = q["goal"]
        positive = native(binary,"solve",q,path)
        assert positive, key
        reference = positive["evidence"]["result"]
        assert calc.raw(reconstruct(goal,reference))==calc.raw(reference), key
        before = stats["refused"]
        for where,change in mutations(goal):
            other = replace(goal,where,change)
            answer = native(binary,"solve",dict(q,goal=other),path)
            receipt = answer["evidence"]["result"] if answer else reference
            expected = reconstruct(other,receipt)
            assert (expected is not None)==(answer is not None), (key,where,change)
            if answer is None:
                stats["refused"] += 1
            else:
                claim,_ = reviewer.check(other,answer["evidence"],max_work=10**7)
                assert calc.raw(claim)==calc.raw(answer["conclusion"]), (key,where)
                stats["admitted_and_replayed"] += 1
        assert stats["refused"]>before,key
    return dict(variants=len(variants),**stats)


def subjects(binary, path):
    cases = read(QA/"compositions.json")
    assert {row["kind"] for row in cases.values()} == set(v.CALCULUS) and len(cases)==18
    total = 0
    for key,row in cases.items():
        req = read(ROOT/"companions/solver/examples/composition"/(row["kind"]+".json"))
        subject = object_of(req)
        v.validate(req)
        assert native(binary,"compose-plan",req,path), key
        # The native plan and verifier share the outer type contract. Deeper
        # analytic premises are checked when the Python coordinator solves.
        wrong = {"signed":True,"integer":True,"object":"{}","array":"12","string":["1"]}
        changes = [(("data",k),wrong[t]) for k,t in v.CALCULUS[row["kind"]]["fields"].items()]
        changes += [(("target","value"),None), (("version",),True), (("data",),list(subject["data"]))]
        for where,change in changes:
            other = replace(req,("objects",req["subject"],*where),change)
            assert native(binary,"compose-plan",other,path) is None,(key,where)
            try:
                v.validate(other)
            except ValueError:
                total += 1
            else:
                raise AssertionError((key,where,"reviewer accepted malformed subject"))
    return dict(compositions=len(cases),refused=total)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    binary = Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"input.json"
        report = {"subjects":subjects(binary,path),"operations":operations(binary,path)}
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
