"""Producer-independent finite shtuka replay. No subprocesses or native imports."""
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "companions/solver/data/shtuka"
GROUPS = ("geometry", "applications", "bridges", "discovery", "advanced", "integrated")


def need(test, message):
    if not test:
        raise ValueError(message)


def raw(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode()


def digest(obj):
    return sha256(raw(obj) + b"\n").hexdigest()


def fields(obj, names):
    need(type(obj) is dict and obj.keys() == set(names.split()), "expected " + names)


def same(actual, expected):
    need(raw(actual) == raw(expected), "shtuka evidence disagrees with source replay")


def integer(x, lo, hi):
    need(type(x) is int and lo <= x <= hi, "integer outside domain")
    return x


def scalar(s, bits=96):
    need(type(s) is str and 0 < len(s) <= 2 * bits + 3 and
         re.fullmatch(r"0|-?[1-9][0-9]*(?:/[1-9][0-9]*)?", s), "invalid rational")
    x = Fraction(s)
    need(str(x) == s and max(x.numerator.bit_length(), x.denominator.bit_length()) <= bits,
         "noncanonical or oversized rational")
    return x


def columns(a, max_cols=256, max_rows=256, bits=96):
    need(type(a) is list and len(a) <= max_cols, "column count")
    result = []
    for c in a:
        need(type(c) is list and len(c) <= max_rows and (not result or len(c) == len(result[0])),
             "column height")
        result.append([scalar(x, bits) for x in c])
    return result


def text(cols):
    return [[str(x) for x in c] for c in cols]


def rank(cols):
    """Eliminate only the independent leading columns, bounding intermediates."""
    def bounded(values):
        need(all(max(x.numerator.bit_length(), x.denominator.bit_length()) <= 16384
                 for x in values), "rank arithmetic limit")
        return values

    pivots = {}
    for c in cols:
        need(len(c) == len(cols[0]), "rank ambient dimension")
        v = list(map(Fraction, c))
        for i in range(len(v)):
            if not v[i]:
                continue
            if i not in pivots:
                pivots[i] = bounded([x / v[i] for x in v[i:]])
                break
            v[i:] = bounded([x - v[i] * y for x, y in zip(v[i:], pivots[i], strict=True)])
    return len(pivots)


def span_equal(left, right):
    return rank(left) == rank(right) == rank([*left, *right])


@lru_cache(maxsize=16)
def load(name):
    # Only internal module names, never a path from the client.
    need(re.fullmatch(r"check_[a-z0-9_]+", name), "invalid checker")
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def solver_leaf(goal, evidence):
    return load("check_solver").check(goal, evidence)[0]


@lru_cache(maxsize=1)
def catalogue():
    entries = {}
    for group in GROUPS:
        for name, entry in json.loads((DATA / (group + ".json")).read_bytes()).items():
            need(name not in entries, "duplicate operation")
            entries[name] = dict(group=group, **entry)
    return entries


def replay(op, data, result):
    group = catalogue()[op]["group"]
    load("check_shtuka_" + group).check(op, data, result, COMMON)


COMMON = SimpleNamespace(need=need, fields=fields, same=same, scalar=scalar, integer=integer,
                         columns=columns, rank=rank, span_equal=span_equal, text=text,
                         load=load, solver_leaf=solver_leaf, replay=replay, digest=digest)


def validate(op, data):
    need(type(op) is str and op in catalogue() and type(data) is dict, "unknown operation or data")
    source = dict(operation=op, data=data)
    need(len(raw(source)) <= 65536, "shtuka input exceeds 64 KiB")
    return source


def check(op, data, evidence):
    source = validate(op, data)
    fields(evidence, "format operation input_sha256 result")
    need(len(raw(evidence)) <= 163840, "shtuka evidence exceeds 160 KiB")
    need(evidence["format"] == "encabulator/shtuka-v1" and evidence["operation"] == op and
         evidence["input_sha256"] == digest(source), "wrong operation, format or source")
    result = evidence["result"]
    need(type(result) is dict, "expected result object")
    try:
        replay(op, data, result)
    except (KeyError, TypeError, IndexError, AttributeError, ArithmeticError, AssertionError) as exc:
        raise ValueError("malformed shtuka evidence") from exc
    return result
