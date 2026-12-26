"""Cross-check exact B2 products against the bounded Rust sparse arithmetic profile."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_laurent as laurent  # noqa: E402


def encode(table):
    yield str(len(table))
    for powers, value in sorted(table.items()):
        yield " ".join(map(str, (*powers, value.numerator, value.denominator)))


def run(binary, goal, evidence):
    laurent.check(goal, evidence)
    variables, expected, factors, _ = laurent.read_goal(goal)
    laurent.require(len(variables) == 4, "four-variable sparse cross-check only")
    tables = [t for t, n in factors for _ in range(n)]
    if evidence["quotient_or_null"] is not None:
        tables.append(laurent.read_table(evidence["quotient_or_null"], variables, "quotient"))
    laurent.require(len(tables) <= 64, "too many expanded factors")
    lines = [str(len(tables))]
    for table in [*tables, expected]:
        lines.extend(encode(table))
    result = subprocess.run([binary], input="\n".join(lines), text=True, capture_output=True, timeout=30)
    laurent.require(result.returncode == 0 and result.stdout == f"{len(expected)}\n",
                    "Rust sparse replay failed: " + result.stderr[:256])
    return len(expected)


if __name__ == "__main__":
    folder = HERE.parent / "qa" / "integration" / "beilinson-soule" / "laurent"
    for name in ("D", "F-product", "F-over-D", "F-translated-over-D"):
        files = [laurent.strict_load((folder / f"{name}.{part}.json").read_bytes())
                 for part in ("goal", "evidence")]
        print(name, run(sys.argv[1], *files))
