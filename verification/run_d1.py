"""Build and check the D1 comparison on pinned Rust. Reports contain no timings."""

import argparse
import csv
from fractions import Fraction
import hashlib
import io
import json
from math import prod
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = ROOT / "verification"
DRIVER = VERIFICATION / "d1/main.rs"
PROTOCOL = VERIFICATION / "d1_protocol.json"
WIDTHS = ("input", "stored", "product", "update", "quotient", "output", "verification")
BAREISS_FIELDS = WIDTHS + (
    "determinant_scale", "reduced_determinant", "determinant_folded_peak", "reduced_solution", "reserved_cell_bytes", "peak_cell_payload_bytes",
    "packed_moved_words",
)
DIXON_FIELDS = ("prime", "skipped_bad_primes", "lifts", "reconstruction_attempts", "modulus") + WIDTHS
LAYOUTS = ("fixed", "strided", "packed")


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def command(*args, **kwargs):
    try:
        return subprocess.run(args, cwd=ROOT, check=True, **kwargs).stdout
    except subprocess.CalledProcessError as error:
        if error.stderr:
            detail = error.stderr.decode(errors="replace") if isinstance(error.stderr, bytes) else error.stderr
            print(detail, end="", file=sys.stderr)
        raise


def fixture_stream(protocol, name, args):
    generator = str(VERIFICATION / "d1_fixtures.py")
    normal = command(sys.executable, "-B", generator, *args, capture_output=True)
    optimized = command(sys.executable, "-B", "-O", generator, *args, capture_output=True)
    require(normal == optimized, f"Python fixture mode changed {name}")
    require(hashlib.sha256(normal).hexdigest() == protocol[name]["sha256"], f"{name} fixture identity changed")
    rows = list(csv.DictReader(io.StringIO(normal.decode()), delimiter="\t"))
    require(len(rows) == protocol[name]["count"], f"{name} fixture count changed")
    return normal, rows


def scalar_rows(raw):
    result = {}
    for kind, workload, value, bound, retained, scratch in raw:
        require(kind == "scalar" and workload not in result, f"invalid scalar report row {workload}")
        result[workload] = dict(value=value, bound=bound, retained_bits=int(retained), scratch_bits=int(scratch))
    return result


def check_runtime_limits(row, protocol):
    kind, *limits, bad_primes, standard_primes = row
    dimensions = protocol["input_limits"]
    storage = protocol["storage"]
    expected = [
        protocol["limb_bits"], protocol["arithmetic_capacity_bits"],
        dimensions["rows"], dimensions["columns"], dimensions["rhs_columns"],
        storage["strided_words_per_cell"], storage["packed_words_per_cell_budget"], protocol["max_lifts"],
    ]
    require(kind == "limits" and list(map(int, limits)) == expected, "Rust capacity differs from protocol")
    for observed, key in ((bad_primes, "bad_prime_schedule"), (standard_primes, "standard_prime_schedule")):
        require(list(map(int, observed.split(","))) == protocol[key], f"Rust schedule differs from protocol: {key}")


def check_scalars(scalar, preview):
    controls = preview["controls"]
    factor = controls["factor_residuals"]
    expected = {
        "scalar-gcd-add": ("1", "1"),
        "scalar-gcd-add-naive": ("1", "1"),
        "scalar-cross-cancel": ("1", "1"),
        "scalar-cross-cancel-naive": ("1", "1"),
        "scalar-signed-min": (str(1 << 63),) * 2,
        "scalar-i64-temporary": (controls["i64_final"], controls["i64_temporary"]),
        "scalar-exact-division": (str(-21 // 3),) * 2,
        "scalar-inexact-division": ("NonExactDivision",) * 2,
        "scalar-zero-division": ("DivisionByZero",) * 2,
        "factor-scale-original": (str(Fraction(factor["original"]) ** 2), "1/4"),
        "factor-scale-correct": (str(Fraction(factor["proper_scale"]) ** 2), "4"),
        "factor-scale-uniform": (str(Fraction(factor["uniform_scale"]) ** 2), "1"),
    }
    for preview_row, suffix in zip(preview["hilbert_13_residuals"], ("1", "1-2", "1-13"), strict=True):
        for comparator in ("", "-shared"):
            name = f"h13-residual-shift-{suffix}{comparator}"
            expected[name] = (preview_row["residual_squared"], preview_row["threshold_squared"])
        peak = scalar[f"h13-residual-shift-{suffix}"]["retained_bits"]
        require(peak == preview_row["largest_reduced_component_bits"], f"H13 retained width mismatch: {suffix}")
    actual = {name: (row["value"], row["bound"]) for name, row in scalar.items()}
    require(actual == expected, "scalar outputs differ from exact references")
    for name in ("scalar-gcd-add", "scalar-cross-cancel"):
        require(scalar[name]["scratch_bits"] < scalar[f"{name}-naive"]["scratch_bits"],
                f"expected smaller scratch for {name}")


def report_rows(raw, certificates, systems, preview, protocol):
    rows = [line.split("\t") for line in raw.decode().splitlines()]
    kind, schema, int_bytes, descriptor_bytes = rows[0]
    require(kind == "d1" and int(schema) == protocol["schema"], "invalid Rust report header")
    int_bytes, descriptor_bytes = int(int_bytes), int(descriptor_bytes)
    check_runtime_limits(rows[1], protocol)
    scalar = scalar_rows(row for row in rows[2:] if row[0] == "scalar")
    check_scalars(scalar, preview)

    bareiss = {}
    dixon = {}
    for kind, name, *fields in (row for row in rows[2:] if row[0] != "scalar"):
        if kind == "bareiss":
            layout, *values = fields
            family = bareiss.setdefault(name, {})
            require(layout in LAYOUTS and layout not in family, f"duplicate or unknown layout {layout}")
            family[layout] = dict(zip(BAREISS_FIELDS, map(int, values), strict=True))
        else:
            require(kind == "dixon" and name not in dixon, f"unexpected solver result {name}")
            dixon[name] = dict(zip(DIXON_FIELDS, map(int, fields), strict=True))

    require(bareiss.keys() == {row["id"] for row in systems}, "incomplete fraction-free coverage")
    expected_dixon = set()
    for row in systems:
        name = row["id"]
        m, n, k, rank = (int(row[key]) for key in ("rows", "cols", "rhs_cols", "rank"))
        if m == n == rank and k:
            expected_dixon.add(name)
        measurements = bareiss[name]
        require(measurements.keys() == set(LAYOUTS), f"incomplete storage comparison {name}")
        values = m * (n + k)
        limb_bytes = protocol["limb_bits"] // 8
        reserves = {
            "fixed": int_bytes,
            "strided": descriptor_bytes + limb_bytes * protocol["storage"]["strided_words_per_cell"],
            "packed": descriptor_bytes + limb_bytes * protocol["storage"]["packed_words_per_cell_budget"],
        }
        for layout, measured in measurements.items():
            require(measured["reserved_cell_bytes"] == values * reserves[layout], f"cell reservation mismatch: {name} {layout}")
            for field in WIDTHS + ("determinant_scale", "reduced_determinant", "determinant_folded_peak", "reduced_solution", "peak_cell_payload_bytes"):
                require(measured[field] == measurements["fixed"][field], f"storage changed {field}: {name} {layout}")
    require(dixon.keys() == expected_dixon, "incomplete Dixon coverage")
    for name, skipped, selected in (("bad-prime-2", 1, 3), ("bad-prime-3", 0, 2), ("bad-primes-2-and-3", 2, 2147483647)):
        measured = dixon[name]
        require((measured["skipped_bad_primes"], measured["prime"]) == (skipped, selected), f"bad-prime control {name}")

    h32 = preview["hilbert_32_system"]["widths"]
    observed = bareiss["hilbert-32-determinant"]["fixed"]
    compact = protocol["arithmetic_capacity_bits"] == 2048
    if compact:
        raw_scale_widths = {
            row["id"]: prod(map(int, row["row_scales"].split(","))).bit_length()
            if row["determinant"] != "-" else 0
            for row in systems
        }
        require(raw_scale_widths["hilbert-32-determinant"] == h32["determinant_scale_product"],
                "H32 Python scale product width")
        for layouts in bareiss.values():
            for measured in layouts.values():
                require(measured["determinant_scale"] == 0, "compact Rust computed a raw scale product")
                measured["determinant_scale"] = None
    else:
        require(observed["determinant_scale"] == h32["determinant_scale_product"], "H32 scaling width")
    require(observed["reduced_determinant"] == h32["determinant_denominator"], "H32 determinant output width")
    require(observed["determinant_folded_peak"] == observed["reduced_determinant"], "H32 rowwise cancellation peak")
    solve = bareiss["hilbert-32-solve"]["fixed"]
    require(solve["reduced_solution"] == h32["solution_component_max"], "H32 fraction-free output width")
    for key, reference in (("stored", "stored_elimination_max"), ("product", "unreduced_product_max"), ("update", "unreduced_update_max")):
        require(solve[key] == h32[reference], f"H32 fraction-free width disagrees with Python: {key}")
    require(dixon["hilbert-32-solve"]["output"] == solve["reduced_solution"], "H32 modular output width")

    expected_certificates = {f"certificate-{row['id']}": row for row in certificates}
    report = dict(
        int_bytes=int_bytes, descriptor_bytes=descriptor_bytes, scalar=scalar, bareiss=bareiss,
        dixon=dixon, expected_certificates=expected_certificates,
    )
    if compact:
        report["oracle_raw_determinant_scale_bits"] = raw_scale_widths
    return report


def check_certificate_report(raw, report):
    observed = scalar_rows(line.split("\t") for line in raw.decode().splitlines())
    independent_rows = report.pop("expected_certificates")
    require(observed.keys() == independent_rows.keys(), "incomplete shifted-factor replay")
    for name, row in independent_rows.items():
        require(observed[name]["value"] == row["residual_squared"], f"certificate residual mismatch: {name}")
        require(observed[name]["bound"] == row["threshold_squared"], f"certificate threshold mismatch: {name}")
    report["certificates"] = observed


def i128_rows(raw):
    result = {}
    for line in raw.decode().splitlines():
        kind, name, value, bound, retained, scratch, outcome = line.split("\t")
        retained, scratch = int(retained), int(scratch)
        require(kind == "i128" and name not in result, f"unexpected signed i128 row: {name}")
        require(0 <= retained <= 128 and 0 <= scratch <= 128, f"invalid signed i128 width: {name}")
        result[name] = dict(value=value, bound=bound, retained_bits=retained, scratch_bits=scratch, outcome=outcome)
    return result


def check_i128_report(raw, certificate_raw, preview, report):
    scalar = i128_rows(raw)
    half_minimum = str(-(1 << 126))
    maximum = (1 << 127) - 1
    expected = {
        "i128-min-subtract-self": ("0", "0", "Exact"),
        "i128-min-negation": ("-", "-", "Capacity(Negate)"),
        "i128-min-multiply-half": (half_minimum, half_minimum, "Exact"),
        "i128-compare-without-cross-products": (
            str(Fraction(maximum - 2, maximum - 1)), str(Fraction(maximum - 1, maximum)), "Exact",
        ),
    }
    for row in preview["hilbert_13_residuals"]:
        name = f"h13-residual-shift-{row['shift'].replace('/', '-')}"
        expected[name] = (row["residual_squared"], row["threshold_squared"], "Exact")
        peak = row["largest_reduced_component_bits"]
        require(scalar[name]["retained_bits"] == peak, f"signed i128 H13 retained width: {name}")
    require(scalar["i128-min-subtract-self"]["retained_bits"] == 128, "signed i128 minimum was not retained")
    actual = {name: (row["value"], row["bound"], row["outcome"]) for name, row in scalar.items()}
    require(actual == expected, "signed i128 outputs differ from exact references")

    certificates = i128_rows(certificate_raw)
    require(certificates.keys() == report["certificates"].keys(), "incomplete signed i128 certificate replay")
    for name, row in certificates.items():
        reference = report["certificates"][name]  # Already checked against Python Fraction.
        expected_outcome = "ExactByScalingIdentity(Product)" if name.startswith("certificate-hilbert-13-") else "Exact"
        require((row["value"], row["bound"], row["outcome"]) == (
            reference["value"], reference["bound"], expected_outcome,
        ), f"signed i128 certificate result mismatch: {name}")
    report["i128"] = dict(scalar=scalar, certificates=certificates)


def run_negative_controls(binary, systems, certificates):
    lines = systems.splitlines(keepends=True)
    header, first = lines[:2]
    values = first.rstrip(b"\n").split(b"\t")
    controls = [("duplicate_system", header + first + first, b"duplicate fixture ID")]
    for name, field, wrong, expected in (
        ("wrong_solution", 10, b"123456789", b"solution mismatch"),
        ("wrong_determinant", 9, b"0", b"determinant mismatch"),
        ("wrong_rank", 7, b"0", b"rank mismatch"),
    ):
        mutated = values.copy()
        mutated[field] = wrong
        controls.append((name, header + b"\t".join(mutated) + b"\n", expected))
    for name, data, expected in controls:
        result = subprocess.run([binary], input=data, capture_output=True, cwd=ROOT)
        require(result.returncode == 1 and expected in result.stderr, f"unexpected response to negative control: {name}")

    lines = certificates.splitlines(keepends=True)
    header, first = lines[:2]
    values = first.rstrip(b"\n").split(b"\t")
    values[9] = b"1"
    wrong_scale = header + b"\t".join(values) + b"\n"
    result = subprocess.run([binary, "--certificates"], input=wrong_scale, capture_output=True, cwd=ROOT)
    require(result.returncode == 1 and b"scal" in result.stderr, "incorrectly scaled certificate was accepted")

    boundary = next(line for line in lines[1:] if line.startswith(b"strict-boundary\t"))
    boundary = boundary.rstrip(b"\n").split(b"\t")
    boundary[12] = b"Certified"
    overflow = first.rstrip(b"\n").split(b"\t")
    overflow[9] = str(1 << 127).encode("ascii")
    i128_controls = [
        ("i128_wrong_certificate_scale", wrong_scale, b"incorrect A or shift scaling"),
        ("i128_nonstrict_certificate_claim", header + b"\t".join(boundary) + b"\n", b"original verdict mismatch"),
        ("i128_input_capacity", header + b"\t".join(overflow) + b"\n", b"Capacity(Input)"),
    ]
    for name, data, expected in i128_controls:
        result = subprocess.run([binary, "--i128-certificates"], input=data, capture_output=True, cwd=ROOT)
        require(result.returncode == 1 and expected in result.stderr, f"unexpected signed i128 negative control: {name}")
    return [name for name, *_ in controls] + ["wrong_certificate_scale"] + [name for name, *_ in i128_controls]


def replay(protocol, system_stream, certificate_stream, systems, certificates, preview):
    rustc = ("rustc", f"+{protocol['rust']}")
    compiler = command(*rustc, "-vV", capture_output=True, text=True)
    require(f"release: {protocol['rust']}\n" in compiler, "unexpected Rust toolchain")
    backend = []
    if protocol["limb_bits"] == 32:
        backend.extend(("--cfg", "d1_u32_limbs"))
    if protocol["arithmetic_capacity_bits"] == 2048:
        backend.extend(("--cfg", "d1_compact"))
    common = (*rustc, "--edition=2021", "-D", "warnings", *backend, str(DRIVER))
    require(protocol["correctness_profiles"] == ["debug", "release"], "need both Rust correctness profiles")
    with tempfile.TemporaryDirectory(prefix="encabulator-d1-") as temp_dir:
        binary = Path(temp_dir) / "d1.exe"
        reports = []
        for profile in protocol["correctness_profiles"]:
            options = {"debug": ("-C", "opt-level=0"), "release": ("-O",)}[profile]
            command(*common, *options, "--test", "-o", binary)
            tests = command(binary, capture_output=True, text=True)
            require("test result: ok." in tests, "missing Rust unit-test summary")
            command(*common, *options, "-o", binary)
            raw = command(binary, input=system_stream, capture_output=True)
            report = report_rows(raw, certificates, systems, preview, protocol)
            certificate_report = command(binary, "--certificates", input=certificate_stream, capture_output=True)
            check_certificate_report(certificate_report, report)
            i128_report = command(binary, "--i128", capture_output=True)
            i128_certificates = command(binary, "--i128-certificates", input=certificate_stream, capture_output=True)
            check_i128_report(i128_report, i128_certificates, preview, report)
            report["negative_controls"] = run_negative_controls(binary, system_stream, certificate_stream)
            reports.append(report)
        require(all(report == reports[0] for report in reports), "Rust profiles disagreed")
    return compiler.splitlines(), reports[0]


def check_compact_report(compact, reference):
    oracle_key = "oracle_raw_determinant_scale_bits"
    require(compact.keys() == reference.keys() | {oracle_key}, "compact report fields differ")
    require(compact["int_bytes"] < reference["int_bytes"], "fixed integer storage did not shrink")
    for field in reference.keys() - {"int_bytes", "bareiss"}:
        require(compact[field] == reference[field], f"compact arithmetic changed {field}")
    require(compact["bareiss"].keys() == reference["bareiss"].keys(), "compact system inventory changed")
    for name, layouts in reference["bareiss"].items():
        for layout, baseline in layouts.items():
            require(baseline["determinant_scale"] == compact[oracle_key][name],
                    f"default Rust raw scale differs from Python oracle on {name}")
            expected = {**baseline, "determinant_scale": None}
            actual = compact["bareiss"][name][layout]
            if layout == "fixed":
                cells = baseline["reserved_cell_bytes"] // reference["int_bytes"]
                expected["reserved_cell_bytes"] = cells * compact["int_bytes"]
            require(actual == expected, f"compact observed widths or storage differ on {name}/{layout}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="write the deterministic comparison report")
    parser.add_argument("--u32-limbs", action="store_true", help="use the experimental 32-bit limb backend")
    parser.add_argument("--integer-bits", type=int, choices=(2048, 4096), default=4096,
                        help="bound Rust candidate integers to this many magnitude bits")
    args = parser.parse_args()
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    if args.u32_limbs:
        protocol["limb_bits"] = 32
        for field in ("strided_words_per_cell", "packed_words_per_cell_budget"):
            protocol["storage"][field] *= 2
    system_stream, systems = fixture_stream(protocol, "systems", ())
    certificate_stream, certificates = fixture_stream(protocol, "certificates", ("--certificates",))
    preview = json.loads(command(sys.executable, "-B", str(VERIFICATION / "d1_preview.py"), capture_output=True))
    fixtures = (system_stream, certificate_stream, systems, certificates, preview)
    compiler, report = replay(protocol, *fixtures)
    if args.integer_bits == 2048:
        protocol = {**protocol, "arithmetic_capacity_bits": 2048}
        compact_compiler, compact = replay(protocol, *fixtures)
        require(compact_compiler == compiler, "compact replay changed compiler")
        check_compact_report(compact, report)
        report = compact
        print("2,048-bit replay matched the default exact results and shared-operation widths.")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({"protocol": protocol, "compiler": compiler, **report}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"D1 Exact replay passed on Rust {protocol['rust']} debug and release with {protocol['limb_bits']}-bit limbs. "
          f"{len(systems)} systems across three storage layouts, {len(report['dixon'])} Dixon solves, "
          f"{len(certificates)} shifted-factor certificates, {len(report['negative_controls'])} rejection controls.")


if __name__ == "__main__":
    main()
