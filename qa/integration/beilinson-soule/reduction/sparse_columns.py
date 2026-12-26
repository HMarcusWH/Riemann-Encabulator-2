"""Exact sparse column export to encabulator/sparse-matrix-v1 (issue #52, M0).

The research adapter's `entries(rows)` reads dense integer rows and calls
int(v), so a coefficient 1/2 would silently become 0. This exporter takes
columns as label-to-coefficient maps instead. It combines equal labels
exactly, removes actual zeros, sorts indices, writes reduced rational strings
and keeps empty rows and columns in the declared shape. Standard library only.

    from sparse_columns import export
    doc, digest = export(row_labels, [{"a": Fraction(1, 2)}, [("b", 1), ("b", -1)]])

A column may be a mapping or a sequence of (label, coefficient) pairs; repeated
labels in a sequence are added. Coefficients may be int, Fraction or a reduced
decimal string. Floats and Booleans are refused.
"""
from fractions import Fraction
import hashlib
import json
import re

FORMAT = "encabulator/sparse-matrix-v1"
_RATIONAL = re.compile(r"^(0|-?[1-9][0-9]*)(/[1-9][0-9]*)?$")


def coefficient(value):
    """An exact rational. Floats, Booleans and noncanonical strings are refused."""
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError(f"inexact or Boolean coefficient {value!r}")
    if isinstance(value, (int, Fraction)):
        return Fraction(value)
    if isinstance(value, str) and _RATIONAL.match(value):
        q = Fraction(value)
        if text(q) == value:
            return q
    raise ValueError(f"coefficient {value!r} is not a reduced rational")


def text(q):
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def canonical(rows, columns, entries):
    """The canonical bytes hashed by the Rust and Python checkers."""
    body = ",".join(f'[{i},{j},"{v}"]' for i, j, v in entries)
    return f'{{"format":"{FORMAT}","rows":{rows},"columns":{columns},"entries":[{body}]}}'.encode()


def export(row_labels, columns):
    """Return (document, sha256) for columns over the frozen row order row_labels."""
    position = {}
    for i, label in enumerate(row_labels):
        if label in position:
            raise ValueError(f"row label {label!r} repeats")
        position[label] = i
    entries = []
    for j, column in enumerate(columns):
        pairs = column.items() if hasattr(column, "items") else column
        total = {}
        for label, value in pairs:
            if label not in position:
                raise ValueError(f"column {j} uses label {label!r} outside the row order")
            i = position[label]
            total[i] = total.get(i, Fraction(0)) + coefficient(value)
        entries.extend((i, j, text(v)) for i, v in total.items() if v)
    entries.sort(key=lambda e: (e[0], e[1]))
    data = canonical(len(row_labels), len(columns), entries)
    doc = {"format": FORMAT, "rows": len(row_labels), "columns": len(columns),
           "entries": [[i, j, v] for i, j, v in entries]}
    return doc, hashlib.sha256(data).hexdigest()


def write(path, row_labels, columns):
    """Write the canonical bytes and return the manifest record."""
    doc, digest = export(row_labels, columns)
    data = canonical(doc["rows"], doc["columns"], [tuple(e) for e in doc["entries"]])
    path.write_bytes(data + b"\n")
    return {"file": path.name, "rows": doc["rows"], "columns": doc["columns"],
            "nonzeros": len(doc["entries"]), "sha256": digest}


def load(path):
    return json.loads(path.read_bytes())
