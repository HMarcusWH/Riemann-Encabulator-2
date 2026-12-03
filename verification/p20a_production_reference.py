"""Bind independent P20a Fraction expectations to production test markers."""

from pathlib import Path

from p20a.oracle import fixtures
from p20a.verify_production import hilbert_32


ROOT = Path(__file__).resolve().parents[1]
MATRIX_FIXTURE = "tests/fixtures/p20a-production.tsv"
INTEGER_FIXTURE = "tests/fixtures/p20a-integer2048.tsv"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def case_ids(name, include_rank, determinant):
    suffix = name.upper()
    ids = {"rank": f"REF-P20A-RANK-{suffix}"} if include_rank else {}
    if determinant is not None:
        ids.update(native=f"REF-P20A-DET-NATIVE-{suffix}", fixed=f"REF-P20A-DET-FIXED-{suffix}")
        if include_rank:
            ids["nonsingular"] = f"REF-P20A-NONSINGULAR-{suffix}"
    return ids


def matrix_data():
    _, cases = fixtures()
    lines = []
    rows = []
    for case in cases:
        values = ",".join(str(value) for row in case.matrix for value in row) or "-"
        determinant = "-" if case.determinant is None else str(case.determinant)
        native = "recovery-capacity" if case.name == "separate-determinant-width" else determinant
        lines.append((case.name, case.rows, case.columns, values, case.rank, determinant, native))
        expected = {"rank": f"rank={case.rank}, with checked original-coordinate independent minor and span",
                    "native": native, "fixed": determinant, "nonsingular": str(bool(case.determinant)).lower()}
        rows.extend((group, ident, expected[group]) for group, ident in
                    case_ids(case.name, True, case.determinant).items())
    request, determinant = hilbert_32()
    name, matrix_rows, columns, entries = request.decode("ascii").rstrip("\n").split("\t")
    lines.append((name, matrix_rows, columns, entries, "-", str(determinant), "capacity"))
    ids = case_ids(name, False, determinant)
    rows.extend((("native", ids["native"], "capacity"), ("fixed", ids["fixed"], str(determinant))))
    encoded = ("\n".join("\t".join(map(str, row)) for row in lines) + "\n").encode("ascii")
    return encoded, rows


def integer_data():
    values = (0, 1, -1, 2**64, -(2**127), 2**127 - 1)
    mask = 2**64 - 1
    rows = []
    for value in values:
        magnitude = abs(value)
        words = [str((magnitude >> i) & mask) for i in range(0, magnitude.bit_length(), 64)]
        rows.append((value, magnitude.bit_length(), ",".join(words) or "-"))
    return ("\n".join("\t".join(map(str, row)) for row in rows) + "\n").encode("ascii")


def run():
    raw, rows = matrix_data()
    require((ROOT / MATRIX_FIXTURE).read_bytes() == raw, "P20a matrix fixture differs from independent Fraction oracle")
    require((ROOT / INTEGER_FIXTURE).read_bytes() == integer_data(), "P20a integer fixture differs from exact word arithmetic")
    ids = [row[1] for row in rows]
    require(ids and len(ids) == len(set(ids)), "unexpected P20a reference case inventory")
    for identity in ids:
        print(f"REFERENCE_CASE {identity}: PASS")
    print("REFERENCE_CASE REF-P20A-INTEGER2048-REPRESENTATION: PASS")


if __name__ == "__main__":
    run()
