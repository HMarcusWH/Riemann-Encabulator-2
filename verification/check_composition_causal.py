"""Generate a kernel replay for a chosen invertible causal pivot.

This certifies the filtered contraction and transport, independently of
the optional arithmetic analysis of the resulting cohomology.
"""
from hashlib import sha256
import importlib.util
from pathlib import Path
import tempfile

spec = importlib.util.spec_from_file_location("_schur", Path(__file__).with_name("check_composition_schur.py"))
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)
MODULES = sc.MODULES + ("CausalSchur",)
PINS = dict(sc.PINS, CausalSchur="637556c7a231819f49cbc7a42b5e766a6d4a9c5cd60b4efa09779a64b5a0120e")


def render(subject, candidate):
    """Call only after checking all dimensions, the assembly and the identities."""
    p, x, y = map(sum, zip(*subject["cells"]))
    if not p or subject["assembly"] == "direct_sum" or subject["objective"] != "compression":
        raise ValueError("causal formal replay needs a selected product or completion pivot")
    proof = candidate["nodes"][0]["evidence"]
    d = int(proof["det"][0])
    if abs(d) != 1:
        raise ValueError("causal pivot is not invertible")
    inverse = [[int(v)*d for v in row] for row in proof["adj"][0]]
    text = """import CausalSchur
namespace RE2.Compression.CausalInstance
open RE2.Boardman RE2.Boardman.QuotientLayers RE2.Compression.Coordinates RE2.Compression.CausalSchur
set_option linter.unusedVariables false
set_option linter.unusedSimpArgs false
set_option maxHeartbeats 8000000
set_option maxRecDepth 8192
"""
    widths = dict(X=p, Y=x, Z=y)
    for name, n in widths.items():
        text += f"abbrev {name} := {sc.space(n)}\n"

    def equation(definitions, n):
        return sc.equation(["Z", *definitions], n)

    def coeff(name, rows, src, dst):
        nonlocal text
        text += sc.values(name, rows, src, dst, widths[src])
        linear = equation([name], widths[dst])
        text += f"def c{name} : Coeff {src} {dst} := ⟨{name}, ⟨rfl, fun x y => {linear}⟩⟩\n"

    coeff("inv0", inverse, "X", "X")
    for j, band in enumerate(subject["bands"]):
        coeff(f"a{j}", [r[:p] for r in band[:p]], "X", "X")
        coeff(f"b{j}", [r[p:] for r in band[:p]], "Y", "X")
        coeff(f"g{j}", [r[:p] for r in band[p:]], "X", "Z")
        coeff(f"f{j}", [r[p:] for r in band[p:]], "Y", "Z")

    def word(letter, start=0):
        return "[" + ",".join("c"+letter+str(j) for j in range(start,len(subject["bands"]))) + "]"

    law = equation(["ca0","cinv0","a0","inv0"], p)
    text += f"""
def pivot : UnitCoeff X where
  a := ca0
  u := cinv0
  left x := {law}
  right x := {law}

def tailA : List (Coeff X X) := {word("a",1)}
def inputs : List (Coeff Y X) := {word("b")}
def outputs : List (Coeff X Z) := {word("g")}
def direct : List (Coeff Y Z) := {word("f")}
def reduction := Bands.contract pivot tailA inputs outputs direct
def transport := Bands.transport pivot tailA inputs outputs direct
theorem prefix_compatible (k : Nat) (x : Nat → Y) :
    Agree k ((Blocks.schur (invert pivot tailA) (word inputs) (word outputs) (word direct)).f x)
      ((word direct).f x - (word outputs).f ((iterate (correction pivot.u tailA) k).f
        ((point pivot.u).f ((word inputs).f x)))) :=
  Bands.finite_schur pivot tailA inputs outputs direct k x
end RE2.Compression.CausalInstance
"""
    return text


def certify(subject, candidate, lean):
    compiler = sc.formal._compiler(lean)
    sources = []
    for name in MODULES:
        source = (sc.formal.ROOT / (name + ".lean")).read_bytes()
        if sha256(source).hexdigest() != PINS[name]:
            raise ValueError(f"unqualified theorem source {name}")
        sources.append((name, source))
    instance = render(subject, candidate)
    deps = sc._dependencies(compiler, sha256(Path(compiler).read_bytes()).digest(), tuple(sources))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        reports = {}
        for name, data, report in deps:
            (work / (name + ".olean")).write_bytes(data)
            reports[name] = report
        reports["Submitted"] = sc.audit(compiler, work, "Submitted", instance)
    return dict(format="encabulator/causal-schur-lean-v1",
                scope="filtered_contraction_prefix_compatibility_and_transport",
                formal_convergence=False,
                compiler=dict(version=sc.formal.VERSION, commit=sc.formal.COMMIT),
                source_sha256=sc.formal._digest(subject), candidate_sha256=sc.formal._digest(candidate),
                modules=dict(PINS),
                checked={k: dict(declarations=n, theorems=t, axioms=list(a)) for k, (n,t,a) in reports.items()},
                declaration="RE2.Compression.CausalInstance.transport",
                proof=instance, proof_sha256=sha256(instance.encode()).hexdigest())
