"""Small input guards for R2/R3/U9c independent file replay."""
import json
from pathlib import Path
import check_linear as linear
import sys

require = linear.require


def fields(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), f"expected fields {keys}")


def labels(values, n, name):
    require(isinstance(values, list) and len(values) == n and
            all(isinstance(v, str) and v for v in values) and len(set(values)) == n,
            f"{name} must be {n} distinct labels")
    return values


def matrix(doc):
    require(isinstance(doc, dict) and set(doc) <= {"format", "rows", "columns", "entries"}
            and {"rows", "columns", "entries"} <= set(doc), "invalid matrix")
    require(max(linear.index(doc["rows"]), linear.index(doc["columns"])) <= 100_000
            and isinstance(doc["entries"], list) and len(doc["entries"]) <= 1_000_000,
            "matrix exceeds offline limit")
    return linear.Matrix(doc)


def sparse(entries, n):
    require(isinstance(entries, list), "sparse array expected")
    result = {}
    last = -1
    for pair in entries:
        require(isinstance(pair, list) and len(pair) == 2, "expected [index,value]")
        i, v = linear.index(pair[0], n), linear.rational(pair[1])
        require(i > last and v, "indices must increase and entries must be nonzero")
        result[i] = v
        last = i
    return result


def doc(m, n, entries=()):
    return dict(rows=m, columns=n, entries=sorted([i, j, str(v)] for i, j, v in entries if v))


def cli(check):
    def unique(pairs):
        value = dict(pairs)
        require(len(value) == len(pairs), "duplicate JSON key")
        return value

    if len(sys.argv) != 3:
        sys.exit("expected GOAL.json EVIDENCE.json")
    try:
        docs = []
        for path in map(Path, sys.argv[1:]):
            require(path.stat().st_size <= 64 << 20, "oversize file")
            docs.append(json.loads(path.read_bytes(), object_pairs_hook=unique))
        print(json.dumps(check(*docs), sort_keys=True))
    except (ValueError, KeyError, TypeError, IndexError, OSError, RecursionError) as error:
        print(json.dumps({"error": str(error), "checked": False}))
        sys.exit(1)


def injection(old, new, declared, axis):
    require(isinstance(declared, list) and len(declared) == len(old), f"wrong {axis} map size")
    for i, j in enumerate(declared):
        require(new[linear.index(j, len(new))] == old[i], f"{axis} label mismatch at {i}")
    require(len(set(declared)) == len(old), f"{axis} map repeats a destination")


def embedded(old, new, rows, columns, name):
    # Compare complete columns including any nonzero value on a new row.
    expected = {(rows[i], columns[j]): v for i, j, v in old.entries}
    keep = set(columns)
    actual = {(i, j): v for i, j, v in new.entries if j in keep}
    require(expected == actual, f"{name} extension changed a column, rebuild the original problem")
