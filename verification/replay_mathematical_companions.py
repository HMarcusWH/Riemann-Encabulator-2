"""Reproduce the published G7 → G8 → held-out chain with the three standalone Rust libraries."""

import gzip
import hashlib
import json
import os
import re
import tomllib
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
COMPANIONS = {
    ROOT / "companions/discovery/rust/Cargo.toml": "discovery",
    ROOT / "companions/theorems/Cargo.toml": "theorems",
    ROOT / "companions/accumulation/Cargo.toml": "accumulation",
}
BANK = ROOT / "research/accumulation/bank"
CASES = (
    ("07.json", "9816f2782ce5ba026f3d4dcc"),
    ("08.json", "9cdeeeb393ddcdd0a48b70b8"),
    ("final.json", "4439d495135cd7110e23d0fb"),
)


def vector(values, length):
    """Only integer literals from the bank may enter generated Rust source."""
    if (not isinstance(values, list) or len(values) != length
            or any(type(x) is not int or not -(2**127) <= x < 2**127 for x in values)):
        raise ValueError("invalid mathematical replay vector")
    return "vec![" + ",".join(map(str, values)) + "]"


def load_cases(bank, filename):
    expected, = [line.split()[0] for line in (bank / "BANK.sha256").read_text(encoding="ascii").splitlines()
                 if line.split()[1] == filename]
    raw = (bank / "data" / filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"research bank drift in {filename}")
    return json.loads(raw)


def model(case):
    matrix = case["A"]
    n = len(matrix)
    if not 1 <= n <= 64 or not 2 <= len(case["reference"]) <= n + 1:
        raise ValueError("invalid mathematical replay model")
    rows = "vec![" + ",".join(vector(row, n) for row in matrix) + "]"
    return rows, vector(case["c"], n), vector(case["x"], n), vector(case["reference"], len(case["reference"]))


def fixture(bank, filename, identifier):
    case, = [row for row in load_cases(bank, filename) if row["id"] == identifier]
    matrix, output, initial, law = model(case)
    fields = [json.dumps(identifier), matrix, output, initial, vector(case["train"], 32), law]
    return "Case::new(" + ",".join(fields) + ")"


def reference_source():
    # Several training prefixes exceed i128. Only the models and laws are
    # needed to certify the supplied results, independently of any prefix.
    cases = load_cases(BANK, "final.json")
    if len(cases) != 50 or len({row["id"] for row in cases}) != 50:
        raise ValueError("expected 50 distinct final systems")
    calls = ["check(" + ",".join(model(row)) + ");" for row in cases]
    return """use riemann_encabulator_theorems::verify_minimal;
fn check(a: Vec<Vec<i128>>, c: Vec<i128>, x: Vec<i128>, mut p: Vec<i128>) {
    assert!(verify_minimal(&a, &c, &x, &p).unwrap());
    p[0] += 1;
    assert!(!verify_minimal(&a, &c, &x, &p).unwrap());
}
fn main() {
""" + "\n".join(calls) + "\n}\n"


def guide_source(version):
    guide = (ROOT / "docs/MATHEMATICAL_COMPANIONS.md").read_text(encoding="utf-8")
    manifest, = re.findall(r"^`{3}toml\n(.*?)^`{3}$", guide, re.S | re.M)
    source, = re.findall(r"^`{3}rust\n(.*?)^`{3}$", guide, re.S | re.M)
    expected = {"riemann-encabulator-2-" + suffix: {
        "path": "../Riemann-Encabulator-2/" + path.parent.relative_to(ROOT).as_posix(), "version": "=" + version
    } for path, suffix in COMPANIONS.items()}
    if tomllib.loads(manifest) != {"dependencies": expected}:
        raise ValueError("mathematical companion guide dependency drift")
    return source


RATIO_BANK = ROOT / "research/recurrence-benchmarks/poly/results/inputs.json.gz"
RATIO_SHA256 = "a9d3699c14dfa00830d9decd71946ce21464881ae559678e84ba9ba2b3033a6b"


def ratio_source(path):
    """Embed only signed decimal observations, never the recorded answers or model labels."""
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != RATIO_SHA256:
        raise ValueError("ratio benchmark drift")
    rows = json.loads(gzip.decompress(raw))
    if len(rows) != 107 or len({row["id"] for row in rows}) != 107:
        raise ValueError("expected 107 distinct ratio cases")
    lines = []
    for row in rows:
        terms = row["terms"]
        if len(terms) != 80 or any(type(x) is not int for x in terms):
            raise ValueError("expected 80 integer observations")
        lines.append(" ".join(map(str, terms)))
    return ('\nconst RATIO_INPUTS: &str = "' + "\n".join(lines) + '";\n').encode("ascii")


def consumer_source(*, standalone=False):
    """Bind the compiled probe and the selected evidence to one cross-host source digest."""
    folder = ROOT / "verification"
    entry = (b"fn main() { mathematical_consumer::replay(); }\n" if standalone else
             (folder / "profile_package_consumer.rs").read_bytes())
    if not standalone:
        entry += ratio_source(RATIO_BANK)
    probe = (folder / "mathematical_consumer.rs").read_bytes()
    cases = ",\n".join(fixture(BANK, *item) for item in CASES).encode("ascii")
    return (entry + b"\nmod mathematical_consumer {\n" + probe
            + b"\nfn cases() -> [Case; 3] { [\n" + cases + b"\n] }\n}\n")


def replay():
    from replay_profile_packages import PINNED, release_members

    version, members = release_members()
    with tempfile.TemporaryDirectory(prefix="encab-math-") as directory:
        app = Path(directory)
        env = dict(os.environ, CARGO_TARGET_DIR=str(app / "target"), CARGO_NET_OFFLINE="true")

        def cargo(*args):
            subprocess.run(["cargo", "+" + PINNED, *args, "--offline"], check=True, cwd=app, env=env)

        manifest = ['[package]', 'name = "math-consumer"', 'edition = "2021"', 'version = "0.0.0"',
                    'publish = false', '[dependencies]']
        for path, name, _ in members:
            if path in COMPANIONS:
                manifest.append(f'{name} = {{ version = "={version}", path = {json.dumps(path.parent.as_posix())} }}')
        (app / "src").mkdir()
        (app / "Cargo.toml").write_text("\n".join(manifest) + "\n", encoding="utf-8")
        (app / "src/main.rs").write_bytes(consumer_source(standalone=True))
        (app / "src/bin").mkdir()
        (app / "src/bin/laws.rs").write_text(guide_source(version), encoding="utf-8")
        (app / "src/bin/references.rs").write_text(reference_source(), encoding="utf-8")
        cargo("generate-lockfile")
        for flags in ([], ["--release"]):
            for path in COMPANIONS:
                cargo("test", "--manifest-path", str(path), "--locked", *flags)
            cargo("run", "--locked", "--bin", "math-consumer", *flags)
            cargo("run", "--locked", "--bin", "references", *flags)
            snapshot = app / ("release.bin" if flags else "debug.bin")
            cargo("build", "--locked", "--bin", "laws", *flags)
            binary = app / "target" / snapshot.stem / ("laws.exe" if os.name == "nt" else "laws")
            for _ in range(2):
                result = subprocess.run([binary, snapshot], cwd=app, text=True, capture_output=True, check=True)
                if result.stdout.strip() != "Verified [6, -5, 1]" or not snapshot.is_file():
                    raise ValueError("mathematical guide replay failed")
            snapshot.write_bytes(snapshot.read_bytes()[:-1])
            if subprocess.run([binary, snapshot], cwd=app, capture_output=True).returncode == 0:
                raise ValueError("guide accepted a truncated snapshot")
        print("Debug and release passed: G7/G8/held-out transfer, 50 minimal laws, 50 altered laws rejected, "
              "on-disk reload and corruption check.")


if __name__ == "__main__":
    replay()
