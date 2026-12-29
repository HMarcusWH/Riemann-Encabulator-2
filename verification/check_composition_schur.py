"""Translate checked row-major cochains to explicit integer maps in Lean.

The only terms originating outside the checker are parsed integers, converted
back to decimal literals. Names, operations, tactics and imports are fixed.
"""

from functools import lru_cache
from hashlib import sha256
import importlib.util
import os
import re
import subprocess
from pathlib import Path
import tempfile

MODULES = (
    "Boardman",
    "QuotientLayers",
    "ObstructionTransport",
    "ObstructionIso",
    "FilteredContraction",
    "CompressionLayers",
    "IndexedCompression",
    "Completion",
    "IntegralCoordinates",
)
HERE = Path(__file__).resolve().parent


def module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


formal = module("check_composition_formal")


def tree(items, join, empty):
    if not items:
        return empty
    if len(items) == 1:
        return items[0]
    m = len(items) // 2
    return join(tree(items[:m], join, empty), tree(items[m:], join, empty))


def pair(items, empty="⟨⟩"):
    return tree(items, lambda x, y: f"⟨{x}, {y}⟩", empty)


def space(n):
    return tree(["Int"] * n, lambda x, y: f"(Pair {x} {y})", "Coordinates.Empty")


def coords(n, name="x", paths=(".a", ".b")):
    if n < 2:
        return [name] * n
    return coords(n // 2, name + paths[0], paths) + coords(n - n // 2, name + paths[1], paths)


def num(v):
    x = int(v)
    return f"({x})" if x < 0 else str(x)


def dot(row, variables):
    terms = [v if int(k) == 1 else f"{num(k)}*{v}" for k, v in zip(row, variables, strict=True) if int(k)]
    return " + ".join(terms) or "0"


def flatten(obj, which):
    return [x for row in obj[which] for x in row]


def matrix(blocks, x, y, shift):
    """Expand diagonal and degree-shifted blocks to maps on total groups."""
    widths = list(map(len, x["weights"]))
    width = sum(widths)
    result = []
    for j, weights in enumerate(y["weights"]):
        k = j - shift
        if not (0 <= k < len(widths)):
            result.extend([[0] * width for _ in weights])
            continue
        for row in blocks[min(k, j)]:
            before = sum(widths[:k])
            result.append([0] * before + list(map(int, row)) + [0] * (width - before - len(row)))
    return result



def piece_model(idx):
    """Emit the actual integer-valued weight and a proof for both rays.

    Each basis function lands in Nat. One literal inequality per coefficient
    therefore implies the filtered-map premise for every integer index.
    """
    r=len(idx["head"])//2
    basis=["if n = 0 then 1 else 0"]
    for i in range(1,r+1):
        for j in (i,-i):
            basis.append(f"if n = {num(j)} then 1 else 0")
    for direction,key in (("n","positive"),("(-n)","negative")):
        for i in range(len(idx[key])):
            basis.append(f"if {direction} > {r} then ({direction} - {r+1}).toNat ^ {i} else 0")
    a,b=[[k+str(i) for i in range(len(basis))] for k in ("a","b")]
    terms=[f"{x} * (({expr} : Nat) : Int)" for x,expr in zip(a,basis)]
    inequality=" ∧ ".join(x+" ≤ "+y for x,y in zip(a,b))
    hints=["h"+".2"*i+(".1" if i<len(basis)-1 else "") for i in range(len(basis))]
    proof=[f"(Int.mul_le_mul_of_nonneg_right {p} (Int.natCast_nonneg _))" for p in hints]
    le=proof[0]
    for more in proof[1:]:
        le=f"(Int.add_le_add {le} {more})"
    return f"""
def piece ({" ".join(a)} n : Int) : Int := {" + ".join(terms)}

theorem keepPiece {{{" ".join(a+b)} n s x : Int}}
    (mem : piece {" ".join(a)} n < s → x = 0)
    (out : piece {" ".join(b)} n < s) (h : {inequality}) : x = 0 := by
  apply mem
  apply Int.lt_of_le_of_lt _ out
  unfold piece
  exact {le}
"""



def weight(obj):
    a = flatten(obj, "weights")
    idx = obj["index"]
    if idx and "head" in idx:
        terms=[a]+[[v for row in block for v in row] for key in ("head","positive","negative") for block in idx[key]]
        return ["piece "+" ".join(map(num,t))+" n" for t in zip(*terms,strict=True)]
    b, c = (
        ([0] * len(a), [0] * len(a)) if idx is None else (flatten(idx, "linear"), flatten(idx, "absolute"))
    )
    return ["level " + " ".join(map(num, t)) + " n" for t in zip(a, b, c, strict=True)]


def values(name, rows, x, y, n):
    var = coords(n)
    vector = pair([dot(row, var) for row in rows])
    return f"def {name} (x : {x}) : {y} := {vector}\n"


def equation(defs, n):
    if not n:
        return "rfl"
    # All coefficients are literal integers. No ring normalization oracle.
    simp = ", ".join([*defs, "X", "Y", "pairEq", "a_sub", "b_sub", "a_zero", "b_zero"])
    return "(by simp only [" + simp + "] <;> (repeat' apply And.intro) <;> (first | rfl | trivial | omega))"


def flag(x, w):
    n = len(w)
    var = coords(n)
    prop = tree([f"({a} < s → {v} = 0)" for a, v in zip(w, var)], lambda a, b: f"({a} ∧ {b})", "True")
    u, v = (coords(n, k, (".1", ".2")) for k in ("hu", "hv"))
    zero = pair(["fun _ => rfl"] * n, "trivial")
    sub = pair(
        [
            f"fun e => show {a} - {a.replace('x','y')} = 0 from " f"by rw [{b} e, {c} e]; rfl"
            for a, b, c in zip(var, u, v)
        ],
        "trivial",
    )
    mono = pair([f"fun e => {a} (Int.lt_of_lt_of_le e h)" for a in u], "trivial")
    bound = tree(w, lambda a, b: f"(max ({a}) ({b}))", "0")
    top = (
        (
            "by\n  intro x hx\n  try simp only [pairEq, a_zero, b_zero]\n  exact "
            + pair([v + " (by omega)" for v in coords(n, "hx", (".1", ".2"))])
        )
        if n
        else "fun _ _ => rfl"
    )
    return f"""
def F{x} (n s : Int) : Subgroup {x} where
  mem x := {prop}
  closed := ⟨{zero},fun {{x y}} hu hv => {sub}⟩

theorem mono{x} (n : Int) {{s t : Int}} {{x : {x}}} (h : s ≤ t) (hu : (F{x} n t).mem x) :
    (F{x} n s).mem x := {mono}

theorem top{x} (n : Int) : ∀ x, (F{x} n ({bound} + 1)).mem x → x = 0 := {top}
"""


def filtered(name, rows, x, y, n, lemma="keep"):
    hints = coords(n, "hx", (".1", ".2"))
    variables = coords(n)
    proofs = []
    for row in rows:
        rewrites = [f"{lemma} {h} e (by decide)" for k, h in zip(row, hints) if k]
        if rewrites:
            proofs.append(
                "fun e => show "
                + dot(row, variables)
                + " = 0 from by rw ["
                + ", ".join(rewrites)
                + "] <;> rfl"
            )
        else:
            proofs.append("fun _ => rfl")
    return f"""
theorem filt_{name} (n : Int) {{s : Int}} {{x : {x}}} (hx : (F{x} n s).mem x) :
    (F{y} n s).mem ({name} x) := {pair(proofs,"trivial")}
"""


def image_statement(s, resp, smith):
    j = s["degree"]
    d = s["differentials"][j]
    m, n = len(d), len(s["weights"][j])
    text = values("original", d, space(n), space(m), n)
    for key, name, dim in (("u", "u", m), ("v", "v", n), ("u_inverse", "ui", m), ("v_inverse", "vi", n)):
        text += values(name, smith[key], space(dim), space(dim), dim)
    diag = [[0] * n for _ in range(m)]
    for i, k in enumerate(smith["diagonal"]):
        diag[i][i] = int(k)
    text += values("diagonal", diag, space(n), space(m), n)
    for name, inv, dim in (("u", "ui", m), ("ui", "u", m), ("v", "vi", n), ("vi", "v", n)):
        text += (
            f"theorem inv_{name} (x : {space(dim)}) : {name} ({inv} x) = x := {equation([name,inv],dim)}\n"
        )
    text += f"theorem smithForm (x : {space(n)}) : u (original (v x)) = diagonal x := {equation(['u','v','original','diagonal'],m)}\n"
    if resp is None:
        return text
    rhs = pair(list(map(num, s["rhs"])))
    if "solution" in resp:
        return (
            text + f"theorem response : original {pair(list(map(num,resp['solution'])))} = {rhs} := rfl\n"
        )
    row = list(map(int, resp["obstruction"]))
    mod = int(resp["modulus"])
    projected = [sum(a * int(r[k]) for a, r in zip(row, d)) for k in range(n)]
    div = [k // mod if mod else 0 for k in projected]
    return text + f"""
def separate (x : {space(m)}) : Int := {dot(row,coords(m))}
theorem obstruction (x : {space(n)}) : original x ≠ {rhs} := by
  intro h
  have t : separate (original x) = {num(mod)} * ({dot(div,coords(n))}) := by
    simp only [separate, original] <;> (first | rfl | omega)
  rw [h] at t
  simp only [separate] at t
  omega
"""


def render(s, candidate):
    response, c, root = (node["evidence"] for node in candidate["nodes"])
    reduced = root["reduced"]
    x, y = weight(s), weight(reduced)
    nx, ny = len(x), len(y)
    text = """import IntegralCoordinates
import CompressionLayers
import Completion
namespace RE2.Compression.Submitted
open RE2.Boardman RE2.Boardman.QuotientLayers RE2.Compression.Coordinates
set_option linter.unusedVariables false
set_option linter.unusedSimpArgs false
set_option maxHeartbeats 8000000
set_option maxRecDepth 8192
"""
    piecewise = s["index"] and "head" in s["index"]
    if piecewise:
        text += piece_model(s["index"])
    text += f"abbrev X := {space(nx)}\nabbrev Y := {space(ny)}\n"
    text += flag("X", x) + flag("Y", y)
    for name, obj, key, src, dst, k in [
        ("dX", s, "differentials", "X", "X", 1),
        ("dY", reduced, "differentials", "Y", "Y", 1),
        ("project", c, "projection", "X", "Y", 0),
        ("embed", c, "inclusion", "Y", "X", 0),
        ("hom", c, "homotopy", "X", "X", -1),
    ]:
        source, target = [s if z == "X" else reduced for z in (src, dst)]
        rows = matrix(obj[key], source, target, k)
        n = len(weight(source))
        text += values(name, rows, src, dst, n)
        text += filtered(name, rows, src, dst, n, "keepPiece" if piecewise else "keep")
        text += f"theorem lin_{name} : Linear {name} := ⟨rfl,fun x y => {equation([name],len(rows))}⟩\n"
    for z, dim in (("X", nx), ("Y", ny)):
        text += f"""
def C{z} (n : Int) : FilteredComplex {z} where
  d := d{z}
  F := F{z} n
  linear := lin_d{z}
  mono := @mono{z} n
  filtered := @filt_d{z} n
  square x := {equation(["d"+z],dim)}
"""
    text += f"""
def contract (n : Int) : FilteredContraction (CX n) (CY n) where
  p := ⟨project, lin_project, @filt_project n, fun x =>
    {equation(["CX","CY","project","dX","dY"],ny)}⟩
  i := ⟨embed, lin_embed, @filt_embed n, fun x =>
    {equation(["CX","CY","embed","dX","dY"],nx)}⟩
  h := hom
  linear := lin_hom
  filtered := @filt_hom n
  split y := {equation(["project","embed"],ny)}
  homotopy x := {equation(["CX","project","embed","dX","hom"],nx)}
"""
    if s["index"] is None:
        source, target, proof = "(CX 0)", "(CY 0)", "(contract 0)"
    else:
        mode = {"completion": "completion", "product": "product", "direct_sum": "directSum"}[
            s["index"]["assembly"]
        ]
        source, target = [f"(Indexed.assemble .{mode} C{z})" for z in "XY"]
        proof = f"(Indexed.contract .{mode} contract)"
    if s["index"] and mode == "completion":
        for z in "XY":
            text += f"""
theorem completed{z} : Nonempty (AddIso (Indexed.Family .completion C{z})
    (Indexed.Completion.System C{z})) :=
  ⟨Indexed.completionIso (fun n => ⟨_, top{z} n⟩)⟩
"""
    text += f"""
def reduction : FilteredContraction {source} {target} := {proof}
theorem marked (s t : Int) (a b : Multiplier reduction.p.f) :
    let L := reduction.leftLayer s t b
    let T := reduction.rightLayer s t b
    ∃ e : AddIso L.Mod T.Mod, (∀ x, e.toFun (L.cls x) = T.cls (reduction.p.f x)) ∧
      image (image (image ({source}.F t).mem a.src) L.cls) e.toFun =
        image (image (image ({source}.F t).mem reduction.p.f) a.dst) T.cls :=
  reduction.layers s t a b

def transport : CoupleIso {source}.couple {target}.couple := reduction.iso
theorem pageIso (s : Int) (r : Nat) :
    Nonempty (AddIso (Page {source}.couple s r).Class (Page {target}.couple s r).Class) :=
  ⟨transport.page s r⟩
theorem derivedIso (s : Int) :
    Nonempty (AddIso (RE {source}.couple s).Class (RE {target}.couple s).Class) :=
  ⟨transport.derived s⟩
theorem wholeIso :
    Nonempty (AddIso (Whole.W {source}.couple) (Whole.W {target}.couple)) :=
  ⟨transport.whole⟩
theorem receive {{T : Type}} [Group T] (G : {target}.couple.Target T)
    (cond : {target}.couple.Conditional G)
    (re : {target}.couple.REZero) (w : {target}.couple.WZero) :
    {source}.couple.Strong ({target}.couple.Filtration G) :=
  transport.symm.transferStrong G cond re w

"""
    return (
        text
        + image_statement(s, response["response"], response["smith"])
        + "end RE2.Compression.Submitted\n"
    )


def inventory(source):
    """Public and private named declarations, including nested namespaces."""
    stack, found = [], {}
    source = re.sub(r"/-.*?-/", "", source, flags=re.S)
    for line in source.splitlines():
        line = line.partition("--")[0].strip()
        if re.search(r"\b(axiom|admit|sorry|unsafe|partial)\b|^#print", line):
            raise ValueError(f"unexpected source construct: {line}")
        if line.startswith("namespace "):
            stack.append(line.split()[1])
        elif line.startswith("end "):
            if not stack or stack.pop() != line.split()[1]:
                raise ValueError(f"unmatched namespace: {line}")
        else:
            m = re.match(
                r"(?:@\[[^]]+\]\s*)?(private )?(?:noncomputable )?"
                r"(theorem|abbrev|def|structure|inductive|class) ([\w.']+)",
                line,
            )
            if m:
                name = ".".join([*stack, m[3]])
                if name in found:
                    raise ValueError(f"duplicate declaration {name}")
                found[name] = m[2], bool(m[1])
    if stack or not any(kind == "theorem" for kind, _ in found.values()):
        raise ValueError("unclosed namespace or empty theorem inventory")
    return found


def audit(compiler, work, name, source):
    decls = inventory(source)
    prints = "".join(f"#print axioms {n}\n" for n in decls)
    path = work / (name + ".lean")
    path.write_bytes((source + "\n" + prints).encode())
    env = dict(os.environ, LEAN_PATH=str(work))
    env.pop("LEAN_SYSROOT", None)
    run = subprocess.run(
        [compiler, "-j1", "-s32768", "-DwarningAsError=true", "-o", name + ".olean", path.name],
        cwd=work,
        env=env,
        encoding="utf-8",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=120,
    )
    if run.returncode:
        if run.returncode < 0 or any(reason in run.stdout for reason in
                ("failed to create thread", "out of memory", "Stack overflow", "Resource temporarily unavailable")):
            raise OverflowError(f"{name} exceeded the Lean worker allocation")
        raise ValueError(f"{name} rejected by Lean\n{run.stdout[:4096]}")
    checked, axioms = set(), set()
    for line in run.stdout.splitlines():
        m = re.fullmatch(
            r"'([\w.']+)' (?:does not depend on any axioms|depends on axioms: \[(.*?)\])", line
        )
        if m is None:
            raise ValueError(f"unexpected Lean output: {line}")
        label = re.sub(rf"^_private\.{name}\.\d+\.", "", m[1])
        if label not in decls or label in checked or decls[label][1] != (label != m[1]):
            raise ValueError(f"unexpected declaration: {line}")
        if m[2] and set(m[2].split(", ")) - formal.TRUSTED:
            raise ValueError(f"unexpected dependency: {line}")
        if m[2]:
            axioms.update(m[2].split(", "))
        checked.add(label)
    if checked != decls.keys():
        raise ValueError(f"missing checks for {decls.keys() - checked}")
    n = sum(kind == "theorem" for kind, _ in decls.values())
    return len(checked), n, sorted(axioms)


PINS = {
    "CompressionLayers": "a75f3cfb7d83bea4d34b6904d1c9c27a02d468edfc30bb021d4920375948978f",
    "Boardman": "e8a6f3a13a7c9e078d793952485d511af56cb69e27564cbd3b9a2ba6fcb348c5",
    "QuotientLayers": "3fd3d0e1dce43c71faee8e65f3febf60dd40389eae642a0348e244f060130d5f",
    "ObstructionTransport": "8e37536add740d56fc5dbf6fe40523ff4917204375ccfff44ff5a929899d98e1",
    "ObstructionIso": "3fc4473f02c05e5f58f3e1b390e16e75914427b13014666cd64f721fd2d1974c",
    "FilteredContraction": "9f44b66687a537317042aca2a2d86e68579da6adcdcc262027d6fb13ab95ef98",
    "IndexedCompression": "7dcb9c7b1a0cb272513e80126cf937f0519a9c78494fd162891757fc4a1b443d",
    "Completion": "8db12ed12f49d934b6eca7d242a52bf9bf88ecda4c6017b748df57a2c1d369ee",
    "IntegralCoordinates": "3f90995be2cab32ccf726542d413c144ced7a00f7415cf37ffd3c114e75c2d5d",
}


@lru_cache(maxsize=40)
def _dependencies(compiler, compiler_sha256, sources):
    """Reuse exact audited prefixes within one checker process.

    Every entry binds the compiler bytes and all preceding source bytes.
    A prefix miss rebuilds its last module from the locally checked imports.
    Client-provided objects and external caches are never loaded.
    """
    if not sources:
        return ()
    built = _dependencies(compiler, compiler_sha256, sources[:-1])
    name, raw = sources[-1]
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for key,data,_ in built:
            (work / (key+".olean")).write_bytes(data)
        report = audit(compiler, work, name, raw.decode("utf-8"))
        return built+((name, (work/(name+".olean")).read_bytes(), report),)


def certify(subject, candidate, lean):
    """Called after exact replay. Generated source never comes from a receipt."""
    compiler = formal._compiler(lean)
    sources = []
    for name in MODULES:
        source = (formal.ROOT / (name + ".lean")).read_bytes()
        if sha256(source).hexdigest() != PINS[name]:
            raise ValueError(f"unqualified theorem source {name}")
        sources.append((name, source))
    instance = render(subject, candidate)
    deps = _dependencies(compiler, sha256(Path(compiler).read_bytes()).digest(), tuple(sources))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        reports = {}
        for name, data, report in deps:
            (work / (name + ".olean")).write_bytes(data)
            reports[name] = report
        reports["Submitted"] = audit(compiler, work, "Submitted", instance)
    return dict(
        format="encabulator/integral-schur-lean-v1",
        compiler=dict(version=formal.VERSION, commit=formal.COMMIT),
        source_sha256=formal._digest(subject),
        candidate_sha256=formal._digest(candidate),
        modules=dict(PINS),
        checked={k: dict(declarations=n, theorems=t, axioms=list(a)) for k, (n, t, a) in reports.items()},
        declaration="RE2.Compression.Submitted.transport",
        proof=instance,
        proof_sha256=sha256(instance.encode()).hexdigest(),
    )
