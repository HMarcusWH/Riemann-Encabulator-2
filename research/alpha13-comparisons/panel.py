"""Named, finite comparators for the three proposed Alpha 13 workflows."""
import json
from fractions import Fraction
from b07 import peer as shift
from b11 import peer as lag
from c06 import peer as common


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def panel():
    for assembly in ("sum","product"):
        for i,point in enumerate(((0,7),(1,0),(2,0),(1,1))):
            q = shift.request()
            q["family"]["assembly"] = assembly
            q["assignment"] = list(point)
            yield f"B07-{assembly}-{i}", shift, q
    for name,args in [("default",{}),("later",{"start":9}),("missing",{"input_base":None})]:
        yield "B11-"+name, lag, dict(lag.request(),**args)
    for name,args in [
            ("default",{}), ("left",dict(after_X=124,shift_100=-2)),
            ("right",dict(shift_100=-2)), ("upgrade",dict(source="canonical")),
            ("no-hit",dict(cap=5)), ("split",dict(origin=28,epsilon_den=32))]:
        yield "C06-"+name, common, dict(common.request(),**args)


def expect(name, q, result):
    if name.startswith("B07"):
        a,b = q["assignment"]
        ok = q["family"]["assembly"]=="product" or a*b==0
        if (result["admissible"],result["within"],result["objective_met"]) != (
                ok,abs(a)<=1,ok and abs(a)<=1):
            raise ValueError(name)
    elif name.startswith("B11"):
        if name=="B11-missing":
            if result.get("reason")!="missing_envelope" or "upper" in result:
                raise ValueError(name)
        else:
            lo,hi = map(Fraction,result["worst_case_interval"])
            if not (0 < lo < hi < Fraction(result["upper"]) ==
                    Fraction(32,9*2**q["start"]) and hi-lo==Fraction(32,9*2**64)):
                raise ValueError(name)
    elif name=="C06-no-hit":
        if result.get("conclusion")!="no_admissible_level_in_range" or result["objective_met"]:
            raise ValueError(name)
    else:
        expected = {"default":(8,True,True,True),"left":(5,True,False,False),
                    "right":(8,False,True,False),"upgrade":(8,None,True,False),
                    "split":(28,True,True,True)}[name[4:]]
        if (result["level"],result["C1"],result["S5_one_plus_q"],result["objective_met"]) != expected:
            raise ValueError(name)
        if not result["S5_q"] or result["source"]!="synthetic":
            raise ValueError(name)


def challenge_rows():
    return ["B07-sum-0","B11-default","C06-default"]
