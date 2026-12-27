"""Translate the entire native Gram decision leaf and kernel-check its rational refinement."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tomllib


ROOT = Path(__file__).resolve().parents[1]
PIN = "d8b18978322de05a8f3dba51ef03cf5461676c17"
CRATE = ROOT / "companions/proof-verifier"
RUST = CRATE / "src/gram_energy.rs"
PROOF = ROOT / "verification/lean/refinement/GramEnergyProof.lean"
TOKEN = re.compile(r"\s+|::|&&|==|->|[A-Za-z_][A-Za-z_0-9]*|[(){}&.,:;]")
HEADER = """use num_bigint::Sign; use num_rational::BigRational;
pub(crate) fn accepts(energy: &BigRational, magnitude: &BigRational) -> bool {"""
LOCKED = {
    "num-bigint": ("0.4.6", "a5e44f723f1133c9deac646763579fdb3ac745e418f2a7af9cd0c431da1f20b9"),
    "num-rational": ("0.4.2", "f83d14da390562dca69fc84082e73e548e1ad308d24accdedd2720017cb37824"),
}
CALL = """require(
    crate::gram_energy::accepts(&energy, &magnitude),
    Status::Rejected,
    "Gram energy is not the claimed strict negative value",
)?;"""


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tokens(source):
    parts = TOKEN.findall(source)
    require("".join(parts) == source, "unsupported Rust token")
    return [s for s in parts if not s.isspace()]


def operands():
    # Semantics of the explicitly locked canonical BigRational component views.
    result = {"Sign::Minus": ("Sign", "(-1 : Int)"), "Sign::Plus": ("Sign", "(1 : Int)")}
    for var in ("energy", "magnitude"):
        result[var + ".numer().sign()"] = ("Sign", var + ".num.sign")
        result[var + ".numer().magnitude()"] = ("Magnitude", var + ".num.natAbs")
        result[var + ".denom()"] = ("Denominator", var + ".den")
    return result


def translate(source):
    # Closed Rust grammar: exactly the two imports, fixed function signature,
    # and a conjunction of equality comparisons between typed, pure views.
    words = tokens(source)
    prefix = tokens(HEADER)
    require(words[:len(prefix)] == prefix and words[-1:] == ["}"], "unexpected native module or signature")
    expr = "".join(words[len(prefix):-1])
    comparisons = expr.split("&&")
    require(1 <= len(comparisons) <= 16, "invalid conjunction size")
    views = operands()
    result = None
    for part in comparisons:
        pair = part.split("==")
        require(len(pair) == 2 and all(view in views for view in pair), "unsupported native expression")
        (lt, lhs), (rt, rhs) = (views[view] for view in pair)
        require(lt == rt, "native leaf compares different component domains")
        eq = f"decide ({lhs} = {rhs})"
        result = eq if result is None else f"({result} && {eq})"
    return result


def check_binding():
    rules = (CRATE / "src/rules.rs").read_text(encoding="utf-8")
    # Bind the extraction to the direct call between the actual arithmetic
    # producer and the statement constructor in the portable rule dispatch.
    start = rules.index('"negativeQuadraticForm",\n            [Fact::Gram')
    end = rules.index("(CORE, [Fact::Matrix", start)
    branch = rules[start:end]
    normalized = lambda text: "".join(text.split())
    bound = """let product = a.apply(matrix, vector)?;
        let energy = a.dot(vector, &product)?;
        let square = a.mul(determinant, determinant)?;
        let magnitude = a.mul(coefficient, &square)?;""" + CALL + "Fact::Statement("
    require(normalized(bound) in normalized(branch), "negativeQuadraticForm no longer uses the checked gate")
    lib = (CRATE / "src/lib.rs").read_text(encoding="utf-8")
    require("mod gram_energy;" in lib and 'include_bytes!("gram_energy.rs")' in lib, "unbound native source")
    packages = tomllib.loads((CRATE / "Cargo.lock").read_text(encoding="utf-8"))["package"]
    for name, pin in LOCKED.items():
        require([(p["version"], p["checksum"]) for p in packages if p["name"] == name] == [pin],
                f"review the changed component model for {name}")


def run(lean, out):
    check_binding()
    version = subprocess.check_output([lean, "--version"], encoding="utf-8").strip()
    require(PIN in version, "unexpected Lean compiler revision")
    out.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "LEAN_PATH": str(out.resolve())}

    def kernel(file, emit=False):
        args = [lean, "--trust=0", "-DwarningAsError=true"]
        if emit:
            args.extend(["-o", file.with_suffix(".olean").name])
        result = subprocess.run([*args, file.name], cwd=out, env=env, encoding="utf-8",
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        require(result.returncode == 0, f"{file.name}: {result.stdout}")
        return result.stdout.strip()

    source = RUST.read_text(encoding="utf-8")
    expression = translate(source)
    generated = out / "GramEnergyTranslated.lean"
    header = "import Std\n\nnamespace Encabulator.Native\n\n"
    signature = "(energy magnitude : Rat) : Bool :=\n  "
    generated.write_text(header + "def gramEnergyAccepts " + signature + expression + "\n\nend Encabulator.Native\n",
                         encoding="utf-8", newline="\n")
    kernel(generated, True)
    proof = out / PROOF.name
    shutil.copyfile(PROOF, proof)
    axioms = kernel(proof)
    require(axioms in (
        "'Encabulator.Native.gramEnergy_accepts_iff' does not depend on any axioms",
        "'Encabulator.Native.gramEnergy_accepts_iff' depends on axioms: [propext]",
        "'Encabulator.Native.gramEnergy_accepts_iff' depends on axioms: [propext, Quot.sound]",
        "'Encabulator.Native.gramEnergy_accepts_iff' depends on axioms: [propext, Classical.choice, Quot.sound]",
    ), f"review emitted axiom dependencies: {axioms}")

    # Each control compiles a concrete false acceptance for a translated
    # candidate with one altered primitive. Unsupported Rust syntax fails closed.
    controls = [
        ("energy.numer().sign() == Sign::Minus", "magnitude.numer().sign() == Sign::Plus", "1", "1"),
        ("magnitude.numer().sign() == Sign::Plus", "energy.numer().sign() == Sign::Minus", "(-1)", "(-1)"),
        ("magnitude.numer().magnitude()", "energy.numer().magnitude()", "(-2)", "3"),
        ("magnitude.denom()", "energy.denom()", "(-1/2)", "(1/3)"),
    ]
    examples = []
    for i, (old, new, e, m) in enumerate(controls):
        require(source.count(old) == 1, "mutation no longer refers to a unique native primitive")
        altered = translate(source.replace(old, new))
        examples.append(f"def mutant{i} {signature}{altered}\n"
                        f"example : mutant{i} {e} {m} = true ∧ ¬(({e} : Rat) < 0 ∧ ({e} : Rat) = -{m}) := by decide +kernel\n")
    negative = out / "GramEnergyControls.lean"
    negative.write_text(header + "\n".join(examples) + "\nend Encabulator.Native\n", encoding="utf-8", newline="\n")
    kernel(negative)
    for altered in [source.replace("&&", "||", 1), source + "\nconst SECRET: bool = true;"]:
        try:
            translate(altered)
        except ValueError:
            continue
        raise ValueError("unrecognized Rust was accepted")
    # Separate mathematical argument for a coordinate witness. This file
    # does not translate the Rust search, vector indexing or proof parser.
    coordinate = out / "GramCoordinate.lean"
    shutil.copyfile(PROOF.with_name(coordinate.name), coordinate)
    coordinate_axioms = kernel(coordinate)
    require(coordinate_axioms == axioms.replace("Native.gramEnergy_accepts_iff", "GramCoordinate.not_psd"),
            f"review coordinate axiom dependencies: {coordinate_axioms}")
    print(coordinate_axioms)
    record = {
        "coordinateLemma": {"axioms": coordinate_axioms, "scope": "rational quadratic form"},
        "format": "encabulator-native-gram-refinement-v1", "leanVersion": version, "trust": 0,
        "theorem": "Encabulator.Native.gramEnergy_accepts_iff", "axioms": axioms, "semanticControls": len(controls),
        "sha256": {p.name: sha(p) for p in [RUST, CRATE / "src/rules.rs", CRATE / "Cargo.lock",
                                             Path(__file__), generated, proof, negative, coordinate]},
    }
    (out / "receipt.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(axioms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--lean", default="lean")
    args = parser.parse_args()
    run(args.lean, args.out.resolve())
