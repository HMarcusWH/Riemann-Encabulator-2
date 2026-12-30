"""Six semantic controls per calculus composition, including isolated replay."""
import argparse
from copy import deepcopy
import csv
import json
from pathlib import Path
import shutil
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
QA = ROOT / "qa/calculus"
sys.path.insert(0,str(ROOT/"companions/discovery"))
import composition as api
sys.path.insert(0,str(ROOT/"verification"))
from alpha13_acceptance import Journal

v = api.v
outputs = runpy.run_path(str(Path(__file__).with_name("calculus_outputs.py")))
inspect_applications = outputs["applications"]


def read(path):
    return json.loads(path.read_bytes())


def object_of(req):
    return req["objects"][req["subject"]]


def unmet(key, req, data):
    other = deepcopy(req)
    s = object_of(other)
    if key == "B07":
        s["data"]["assignment"] = [2,0]
    elif key == "B10":
        s["data"]["nodes"] = [1,1,4]
    elif key == "B12":
        s["data"]["left"] = "1/8"
        rows = s["data"]["presentation"]["panels"]
        rows.pop()
        rows[0]["rhs"] = "1"
    else:
        s["target"] = data["unmet"]
    return other


def repin(req, proof):
    s = object_of(req)
    candidate = proof["candidate"]
    choice = v.selected(req,s,candidate["rule"],candidate["strategy"])
    inputs = v.questions(req,s,choice)
    proof.update(request_sha256=v.digest(req), subject_sha256=v.digest(s),plan_sha256=v.digest(choice))
    pins = {}
    for slot,n in zip(choice["slots"], candidate["nodes"], strict=True):
        n["parents"] = v.expected_parents(slot,pins)
        n["goal_sha256"] = v.digest(inputs[n["id"]])
        pins[n["id"]] = v.digest(n)


def mutate(tag, proof):
    nodes = {n["id"]:n["evidence"] for n in proof["candidate"]["nodes"]}

    def change(name):
        return nodes[name]["translation"]

    if tag == "C01":
        nodes["moment"]["question"]["goal"]["measure"] = "dx"
    elif tag == "C02":
        z = nodes["lift"]["evidence"]["result"]["conclusion"]
        z["even"], z["odd"] = z["odd"], z["even"]
    elif tag == "C03":
        nodes["long"]["question"]["goal"]["split"]["energy"] = "positive_part"
    elif tag == "C04":
        nodes["shift"]["question"]["goal"]["integrand"]["kernel"] = "s(s+1)"
    elif tag == "C05":
        nodes["pole"]["evidence"]["result"]["conclusion"]["witness"]["residue"][0] = "-1"
    elif tag == "C06":
        object_of(nodes["green"]["request"])["data"]["level"] += 1
    elif tag == "B01":
        change("masks")["masks"][2][2] = "0"
    elif tag == "B02":
        z = change("series")
        z["derivatives"][3] = z["coefficients"][3]
    elif tag == "B03":
        change("bound")["rows"].append(2)
    elif tag == "B04":
        change("identity")["jacobian"] = "dx=-dt"
    elif tag == "B05":
        change("pick")["matrix"][0][0] = "1"
    elif tag == "B06":
        change("joint")["joint"] = change("batch")["application"]
    elif tag == "B07":
        object_of(nodes["family"]["request"])["assembly"] = "product"
    elif tag == "B08":
        change("coverage")["cells"].pop(1)
    elif tag == "B09":
        change("orbit")["proof"]["law"]["taps"][0] = "1"
    elif tag == "B10":
        change("observation")["question"]["data"]["center"] += 1
    elif tag == "B11":
        object_of(nodes["inverse"]["request"])["diagonal"] = "1"
    elif tag == "B12":
        change("panels")["signs"][-1] = 1
    else:
        raise AssertionError(tag)


def isolate(path):
    repo = path/"review"
    directory = repo/"verification"
    directory.mkdir(parents=True)
    for p in (ROOT/"verification").glob("*.py"):
        if p.name.startswith("check_") or p.name == "calculus_roles.py":
            shutil.copyfile(p,directory/p.name)
    for base in ("companions/solver/data", "companions/solver/lean", "companions/boardman/lean"):
        dst = repo/base
        dst.mkdir(parents=True)
        for p in (ROOT/base).rglob("*"):
            if p.suffix in (".json",".lean"):
                target = dst/p.relative_to(ROOT/base)
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(p,target)
    assert not (repo/"companions/discovery").exists()
    (repo/"replay.py").write_text("""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/"verification"))
import check_composition_handoff as handoff
read=lambda key:json.loads((Path(sys.argv[1])/(key+".json")).read_bytes())
receipt=handoff.check(read("request"), read("proof"), read("files"),
                      lean=sys.argv[2] or None, expected=read("expectation"))
assert handoff.v.raw(receipt)==handoff.v.raw(read("verification"))
assert not any("composition_calculus" in name and "check" not in name for name in sys.modules)
print(receipt["proof_sha256"])
""", encoding="utf-8")
    return repo


def expect_error(error, func, *args, **kw):
    try:
        func(*args, **kw)
    except error:
        return
    raise AssertionError("incorrectly accepted altered or over-budget evidence")


def exercise(key, info, native, lean, root, repo, audit, validate=None):
    req = read(ROOT/"companions/solver/examples/composition"/(info["kind"]+".json"))
    original = deepcopy(req)
    plan = api.plan(req,native)
    choice, = plan["alternatives"]
    assert not choice["missing"]
    result = api.solve(req,native,lean=lean)
    assert req == original and result["status"] == "checked" and result["objective_met"] is True, result["missing"]
    work, proof, receipt = result["work"],result["proof"],result["verification"]
    assert choice["estimate"]["min_attempts"] == work["attempts"]
    handoff = v.load("check_composition_handoff")
    doc = handoff.documents(req,proof,receipt)
    assert not doc["handoff"]["case_projection"] and not receipt["formal"]
    spent = work["replay"] + work["structural_replay"]
    audit.done("A","replay_and_match",req,proof,spent,objective_met=result["objective_met"],
               conclusion_sha256=v.digest(receipt["conclusion"]))
    wrong = unmet(key,req,info)
    alt = api.solve(wrong,native,lean=lean)
    assert alt["status"] == "checked" and alt["objective_met"] is False
    inspect_applications(proof)
    inspect_applications(alt["proof"])
    if validate:
        counts = [validate(p) for p in (proof,alt["proof"])]
        assert all(counts), (key,counts)
        print("Installed schema checks",key,*counts,flush=True)
    assert v.check(wrong,alt["proof"],lean=lean)["objective_met"] is False
    expect_error(ValueError,v.check,req,alt["proof"],lean=lean)
    audit.done("B","replay_objective_false",wrong,alt["proof"],alt["work"]["replay"]+alt["work"]["structural_replay"],
               objective_met=alt["objective_met"])
    changed = deepcopy(proof)
    mutate(key,changed)
    repin(req,changed)
    expect_error(ValueError,v.check,req,changed,lean=lean)
    for mode in ("missing","extra","swap","method","cycle","root"):
        bad = deepcopy(proof)
        nodes = bad["candidate"]["nodes"]
        if mode == "missing":
            nodes.pop(0)
        elif mode == "extra":
            nodes.append(nodes[-1])
        elif mode == "swap":
            nodes[0],nodes[1] = nodes[1],nodes[0]
        elif mode == "method":
            nodes[0]["method"] = next(n["method"] for n in nodes[1:] if n["method"] != nodes[0]["method"])
            repin(req,bad)
        elif mode == "cycle":
            nodes[0]["parents"] = [dict(id="root",role="inference",receipt_sha256=v.digest(nodes[-1]))]
        else:
            nodes[-1]["evidence"][info["goal"]["field"]] = None
        assert v.digest(bad) != v.digest(proof), (mode,key)
        expect_error(ValueError,v.check,req,bad,lean=lean)
    audit.done("C","reject_evidence",req,changed,spent,rejected=True)
    missing = deepcopy(req)
    object_of(missing)["data"][info["missing"]] = None
    opened = api.solve(missing,native,lean=lean)
    assert opened["status"] == "open" and not opened["objective_met"] and opened["proof"] is None
    assert info["missing"] in opened["missing"]
    formal = deepcopy(req)
    formal["objective"]["formal"] = True
    assert "formal_instance" in api.plan(formal,native)["missing"]
    for field,n in (("max_nodes",work["nodes"]),("max_depth",choice["depth"])):
        short = deepcopy(req)
        short["limits"][field] = n-1
        assert field in api.plan(short,native)["missing"]
    audit.done("D","refuse_stronger_claim",missing,None,0,objective_met=opened["objective_met"],
               missing=opened["missing"])
    for limit in (spent-1,spent,spent+1):
        cap = deepcopy(req)
        cap["limits"]["replay_work"] = limit
        bounded = deepcopy(proof)
        repin(cap,bounded)
        if limit<spent:
            limited, altered = cap, bounded
            expect_error(OverflowError,v.check,cap,bounded,lean=lean)
            expect_error(OverflowError,api.solve,cap,native,lean=lean)
        else:
            assert v.check(cap,bounded,lean=lean)["objective_met"] is True
    audit.done("E","resource_limit",limited,altered,spent,limit=spent-1,equality_passed=True)
    package = root/key
    package.mkdir()
    for name,obj in dict(request=req,proof=proof,verification=receipt,files=doc,expectation=doc["expectation"]).items():
        (package/(name+".json")).write_bytes(v.raw(obj))
    moved = package.rename(repo/key)
    out = subprocess.run([sys.executable,"-IBS",repo/"replay.py",moved,lean or ""],
                         cwd=repo, capture_output=True,timeout=240)
    assert out.returncode == 0, out.stderr.decode("utf-8","replace")
    assert out.stdout.strip().decode("ascii")==v.digest(proof)
    audit.done("F","replay_and_match",req,proof,spent,producer_removed=True)
    return dict(cases=[key+x for x in "ABCDEF"], positive=v.digest(proof), unmet=v.digest(alt["proof"]),
                work=work, bytes=len(v.raw(proof)), missing=opened["missing"], conclusion=receipt["conclusion"])


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("--lean", required=True)
    p.add_argument("--out",type=Path)
    p.add_argument("--observations",type=Path)
    p.add_argument("--only",nargs="+")
    p.add_argument("--installed-schemas",action="store_true")
    args = p.parse_args()
    native = api.backend(args.binary.resolve())
    validate = outputs["discovery"]() if args.installed_schemas else None
    examples = read(QA/"compositions.json")
    report = {}
    audit = Journal(args.observations,args.binary)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        repo = isolate(root)
        for key, info in examples.items():
            if args.only and key not in args.only:
                continue
            with audit.start(key):
                report[key] = exercise(key,info,native,args.lean,root,repo,audit,validate)
            print("PASS",key,info["kind"],report[key]["work"]["nodes"],flush=True)
    assert set(report)==set(args.only or examples)
    if not args.only:
        expected = [r["case_id"] for r in csv.DictReader((QA/"test-plan.csv").open(encoding="utf-8"))
                    if r["stage"]=="7"]
        assert sorted(expected) == sorted(i for row in report.values() for i in row["cases"])
    if args.out:
        args.out.write_bytes(v.raw(report))


if __name__ == "__main__":
    main()
