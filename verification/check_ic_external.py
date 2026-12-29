"""Reviewed all-index external adapter. Rebuild only allowlisted source files."""
from hashlib import sha256
from pathlib import Path
import json
import tempfile

PINS = {
    "Boardman": "e8a6f3a13a7c9e078d793952485d511af56cb69e27564cbd3b9a2ba6fcb348c5",
    "QuotientLayers": "3fd3d0e1dce43c71faee8e65f3febf60dd40389eae642a0348e244f060130d5f",
    "ObstructionTransport": "8e37536add740d56fc5dbf6fe40523ff4917204375ccfff44ff5a929899d98e1",
    "ObstructionIso": "3fc4473f02c05e5f58f3e1b390e16e75914427b13014666cd64f721fd2d1974c",
    "FilteredContraction": "9f44b66687a537317042aca2a2d86e68579da6adcdcc262027d6fb13ab95ef98",
    "Stabilization": "c0319945e41cc3303f7fb0dab0f05923ea01014923c473ba4998ada4d4c1ffd3",
    "Nonperiodic": "8629c1dc1ef053d89c145c7b6052a9c2a6637b3f38f162f9872bef530c7082eb",
    "GradedAdapter": "9f33a9479239baea371e9910ba7d9658271b292e1d2e40338840162d400843b6",
    "GradedExample": "8174542848d5ba6266b53605d5042e759840778dafdafb7cadfe1f15b53c9005"
}


def raw(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))


def validate(s):
    if type(s) is not dict:
        raise ValueError("adapter subject")
    r=s.get("radius")
    if type(r) is not dict:
        raise ValueError("missing radius")
    if r != {"law":"diagonal"}:
        b=r.get("base")
        if type(b) is not int or not 2<=b<=64 or r!={"law":"exponential","base":b}:
            raise ValueError("unqualified radius law")
    expected = dict(kind="graded_adapter",adapter="external_symmetric_v1",coefficients="Z",
                    assembly="direct_sum",grading="total",target="limit",radius=r)
    if raw(s)!=raw(expected):
        raise ValueError("unregistered adapter or comparison")


def check(s,certificate):
    validate(s)
    r=s["radius"]
    w=dict(source_pin=PINS["GradedExample"],radius=r,alive="-radius(n)<=s<=radius(n)",
           cycles="2*abs(s)+2",threads="zero",colimit="zero",comparison="whole_limit")
    out=dict(status="certified",target="limit",strong_convergence=True,
             W_zero=False if r["law"]=="diagonal" else None,coefficients="Z",grading="total")
    if raw(certificate)!=raw(dict(witness=w,conclusion=out)):
        raise ValueError("changed all-index witness")
    return out


def render(s):
    validate(s)
    diagonal=s["radius"]["law"]=="diagonal"
    radius="id" if diagonal else "(fun n : Nat => "+str(s["radius"]["base"])+"^n)"
    goal="∀ m : Int, (C radius).total.pages.Strong m ((target radius).F (C radius))"
    proof="fun m => ((C _).strong_pages m _).mp (strong _)"
    if diagonal:
        goal="("+goal+") ∧ ¬ (C radius).WZero"
        proof="⟨"+proof+", symmetric.2⟩"
    text="""import GradedExample
namespace RE2.Submitted
open RE2.Boardman RE2.Boardman.External
local instance : Group Int where
  diff := by intros; omega
  sub0 := by intros; omega
  swap := by intros; omega
  exch := by intros; omega

local instance : Group Unit where
  zero := ()
  sub _ _ := ()
  diff _ _ := ⟨fun _ => rfl, fun _ => rfl⟩
  sub0 _ := rfl
  swap _ _ := rfl
  exch _ _ _ _ := rfl
""" + f"""def radius : Nat → Nat := {radius}
theorem result : {goal} := {proof}
end RE2.Submitted
"""
    return text,goal


def certify(s,candidate,lean,load,digest):
    sc=load("check_composition_schur")
    compiler=sc.formal._compiler(lean)
    text,goal=render(s)
    sources=[]
    for name,pin in PINS.items():
        data=(sc.formal.ROOT/(name+".lean")).read_bytes()
        if sha256(data).hexdigest()!=pin:
            raise ValueError("unqualified adapter source")
        sources.append((name,data))
    deps=sc._dependencies(compiler,sha256(Path(compiler).read_bytes()).digest(),tuple(sources))
    with tempfile.TemporaryDirectory() as work:
        reports={}
        for name,data,info in deps:
            (Path(work)/(name+".olean")).write_bytes(data)
            reports[name]=info
        reports["Submitted"]=sc.audit(compiler,Path(work),"Submitted",text)
    return dict(format="encabulator/graded-adapter-lean-v1",declaration="RE2.Submitted.result",
                statement=goal,source_sha256=digest(s),candidate_sha256=digest(candidate),
                modules=dict(PINS),compiler=dict(version=sc.formal.VERSION,commit=sc.formal.COMMIT),
                checked={k:dict(declarations=n,theorems=t,axioms=list(a)) for k,(n,t,a) in reports.items()},
                proof_sha256=sha256(text.encode()).hexdigest())
