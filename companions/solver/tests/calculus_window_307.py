"""Bind the 307 arithmetic window to the checked finite direct-source action.

Production and both reviews are separate invocations. The two objectives differ.
A valid matrix-vector product cannot close the physical parity obligations.
"""
import argparse
from copy import deepcopy
import csv
from fractions import Fraction as Q
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import calculus as tests
from weil_contract import digest, example, raw, read, require


def original(loose):
    examples = tests.read(tests.QA/"examples.json")
    scale = dict(level=307,Y=94249,X=28934443)
    c = deepcopy(examples["V60"]["input"])
    s = deepcopy(examples["V61"]["input"])
    require(c["scale"] == s["scale"] == scale and c["delta"]=="1/3" and c["n"]==8 and s["epsilon"]=="1/16",
            "wrong arithmetic source")
    c["pair"]["kind"] = "canonical_unproved"
    require(c["pair"]["cutoff"]==17211 and c["energy"] == "positive_part"
            and s["quotient"] == dict(method="finite_bernoulli",order=1,energy="full",upper="2"),"wrong formula")
    if not loose:
        s["quotient"]["upper"] = "97/500"
    sel = dict(origin=307,stride=1,suppliers=[dict(origin=307,stride=1)],
               thresholds=[dict(variable="r",relation=">=",threshold=307)])
    parents = c.pop("parents")
    require(s.pop("parents") == parents,"unlinked windows")
    item = dict(input=dict(scale=scale,selection=sel,c1=c,s5=s,parents=parents),
                want=dict(hit=307,assessment="unresolved",source_kind="canonical_unproved",qualified=False),
                limits=dict(construct_work=1_000_000_000,replay_work=1_000_000_000))
    with (tests.QA/"variants.csv").open(newline="",encoding="utf-8") as file:
        variant, = [v for v in csv.DictReader(file) if v["id"]=="V62"]
    return tests.request(variant,item)


def campaign(args):
    q = original(args.loose)
    if args.produce:
        start = time.perf_counter()
        result = tests.invoke(args.produce.resolve(strict=True),"solve",q)
        require(result["objective_met"] is True and result["status"]=="checked", "incomplete window")
        with args.window.open("xb") as file:
            file.write(raw(result["evidence"]))
        return dict(producer_seconds=time.perf_counter()-start, window_bytes=args.window.stat().st_size,
                    window_sha256=digest(result["evidence"]))
    from check_weil_action import verify
    require(args.action is not None, "supply the finite action proof")
    start = time.perf_counter()
    evidence = read(args.window,4_000_000)
    actual,cost = tests.reviewer.check(q["goal"],evidence,max_work=q["limits"]["replay_work"])
    arithmetic_seconds = time.perf_counter()-start
    require(actual["source_kind"]=="canonical_unproved" and actual["hit"]==307 and not actual["qualified"]
            and actual["assessment"]=="unresolved" and actual["checks"]==dict(c1=False,s5=not args.loose,common_energy=True)
            and actual["open_obligations"]==["complete_physical_slices"]+(["sharper_quotient_upper"] if args.loose else []),
            "unsupported receiver was promoted")
    witness = evidence["result"]["proof"]["witness"]
    scale = q["goal"]["scale"]
    c,s = witness["c1"],witness["s5"]
    require(witness["window"] == scale and witness["cells"] == 1787533 and c["t"]==witness["eta"]=="1/36"
            and c["delta_minus_3t"]=="1/4" and c["physical_dimensions"]==[17211,17209]
            and c["cutoff"]==17211 and c["Y"]==scale["Y"], "unbound spectral inputs")
    require(witness["full"]==s["full"]==c["full"] and c["positive"]==witness["positive"]
            and Q(c["positive"][1]) < Q(c["full"][0]) and Q(c["tolerance"][1]) < Q(6771,10**9)
            and Q(s["certified_upper"]) <= Q(97,500) and (1+Q(97,500))**16 < 2**16 <= scale["X"] < 3**16,"energy or quotient comparison")
    question = example(c["cutoff"],dict(log_integer=scale["Y"]))
    action = read(args.action,80_000_000)
    reviewed = verify(question,action,verbose=True)
    require(reviewed["positivity"] == "unresolved" and reviewed["verified"] is True,"action status")
    met = args.review=="finite_action"
    # The second objective requires strictly positive margins on both complete physical slices.
    if not met:
        require("complete_physical_slices" in actual["open_obligations"] and not actual["checks"]["c1"],
                "unexpected spectral witness")
    return dict(level=307,scope="direct-4.4 finite centered action",request=args.review,verified=True,
                objective_met=met,arithmetic_seconds=arithmetic_seconds,work=cost,cells=witness["cells"],
                full=witness["full"],positive=witness["positive"],tolerance=c["tolerance"],
                quotient_upper=s["certified_upper"],requested_upper=q["goal"]["s5"]["quotient"]["upper"],
                checks=actual["checks"],open_obligations=actual["open_obligations"],
                action=reviewed,window_sha256=digest(evidence))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--produce",type=Path)
    mode.add_argument("--review",choices=("finite_action","complete_spectral_positivity"))
    parser.add_argument("--loose",action="store_true",help="exercise the original upper of 2")
    parser.add_argument("--window",required=True,type=Path)
    parser.add_argument("--action",type=Path)
    print(raw(campaign(parser.parse_args())).decode(),end="")


if __name__=="__main__":
    main()
