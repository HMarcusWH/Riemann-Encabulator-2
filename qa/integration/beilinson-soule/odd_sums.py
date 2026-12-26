"""Fixed-sum systems of SUMS.md rebuilt from labels, and the odd-sums fixtures (issue #52, B0).

The research generator is roadmap/elliptic_sums.py at Beilinson-Soule commit
f503121d714ab0901ba7d1a9022ce05ceb423492. This module rebuilds the same matrices from a
declared goal, with the standard library only and without importing research code:

* points and sums are ordered integer labels, in an integer group or a cyclic group Z/n;
* for each sum s, the pairs (a, b) with a < b and a + b = s, in the order of a;
* each block is a lexicographic triple of distinct pairs, and its wedge column is the
  exterior product of the differences [a] - [b] in the sorted triple basis;
* every increasing triple of points is a row, including empty rows;
* the full sector repeats each wedge on three cyclic slots and allows the two fixed-sum
  moves (2, 0, -2) and (-2, 2, 0) per block;
* the odd sector (integer group only) keeps the lexicographically smaller block of each
  inversion pair and subtracts the signed image of the other. A sum-zero block is its own
  image with sign -1 and is kept once.

Coefficients are rational in every group. A slot map records, for every column, the sum,
the three pairs, the cyclic rotation and the parity lift.

    python3 -IB qa/integration/beilinson-soule/odd_sums.py check [--research BS_ROOT]
    python3 -IB qa/integration/beilinson-soule/odd_sums.py build --research BS_ROOT
    python3 -IB qa/integration/beilinson-soule/odd_sums.py operands --sector full --out DIR

`check` rebuilds the odd system, compares it entry by entry with the stored J.json and
S.json, and checks blocks.json and representative.json. `build` copies the three pinned
research files after checking their SHA-256 and writes the derived files. `operands` writes
J, S, the block partition and the Laurent representative of either sector, the inputs of
`encabulator-linear block-quotient` (B1). Every check is an explicit test, so the module
behaves identically under python -O.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, permutations, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FOLDER = HERE / "odd-sums"
sys.path.insert(0, str(HERE / "reduction"))
from sparse_columns import canonical as matrix_bytes, export  # noqa: E402

DICTIONARY = "bs-fixed-sum-wedge-v1"
RESEARCH_COMMIT = "f503121d714ab0901ba7d1a9022ce05ceb423492"
RAW = {
    "J.json": "1cffa41bc360bb4923f16cd85c5a0b858bb1c660861c32f9edccc8037ddc818a",
    "S.json": "b5fa00d9cb794bdd1b815328737bd13c7cebb69433eaa8b407e8adfba5ee597a",
    "gap.json": "8e1a928adaab2b6fe9539d07e1fc2a618daab848d23ad23809022618cb706348",
}
GENERATOR_SHA256 = "008d8acadcca51da0fbb24a6382ef1076a92c23159e18372f441aa16b8858d85"
ODD_GOAL = {"dictionary": DICTIONARY, "group": "integer", "modulus": None,
            "points": list(range(-5, 6)), "sums": list(range(-4, 5)), "sector": "odd",
            "orientation": "first-minus-second", "field": "Q"}


class GoalRejected(ValueError):
    """The declared goal is malformed or outside this dictionary."""


def require(ok, message):
    if not ok:
        raise GoalRejected(message)


def strict_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def validate(goal):
    """Return the normalized goal or raise GoalRejected."""
    keys = {"dictionary", "group", "modulus", "points", "sums", "sector", "orientation", "field"}
    require(isinstance(goal, dict) and set(goal) == keys, "the goal has missing or extra fields")
    require(goal["dictionary"] == DICTIONARY, "unknown dictionary version")
    require(goal["field"] == "Q", "matrix coefficients are rational in every group")
    require(goal["orientation"] == "first-minus-second", "unknown orientation")
    require(goal["group"] in ("integer", "cyclic"), "group is integer or cyclic")
    require(goal["sector"] in ("full", "odd"), "sector is full or odd")
    points, sums = goal["points"], goal["sums"]
    require(isinstance(points, list) and all(map(strict_int, points)), "points are integers")
    require(isinstance(sums, list) and all(map(strict_int, sums)), "sums are integers")
    require(points == sorted(set(points)), "points are distinct and sorted")
    require(sums == sorted(set(sums)), "sums are distinct and sorted")
    if goal["group"] == "cyclic":
        n = goal["modulus"]
        require(strict_int(n) and n >= 2, "a cyclic group needs a modulus of at least 2")
        require(all(0 <= x < n for x in points + sums), "cyclic labels are residues")
        require(goal["sector"] == "full", "the sum-zero odd rule is not extended to cyclic groups")
    else:
        require(goal["modulus"] is None, "an integer group has no modulus")
    if goal["sector"] == "odd":
        require(sorted(-x for x in points) == points, "the odd sector needs points closed under inversion")
        require(sorted(-s for s in sums) == sums, "the odd sector needs sums closed under inversion")
    return goal


def add(goal, a, b):
    return (a + b) % goal["modulus"] if goal["group"] == "cyclic" else a + b


def pairs(goal, s):
    """Pairs (a, b), a < b, with a + b = s; fixed points a = b never occur."""
    pts = set(goal["points"])
    return [(a, b) for a in goal["points"] for b in goal["points"]
            if a < b and add(goal, a, b) == s and b in pts]


def sort_sign(seq):
    """(-1) to the number of inversions; zero if a label repeats."""
    if len(set(seq)) < len(seq):
        return 0
    return (-1) ** sum(x > y for x, y in combinations(seq, 2))


def wedge(triple):
    """(a1 - b1) ^ (a2 - b2) ^ (a3 - b3) in the sorted basis of point triples."""
    col = Counter()
    for bits in product((0, 1), repeat=3):
        q = tuple(pair[bit] for pair, bit in zip(triple, bits))
        sign = sort_sign(q)
        require(sign != 0, "a wedge term repeats a point")
        col[tuple(sorted(q))] += (-1) ** sum(bits) * sign
    return {k: v for k, v in col.items() if v}


def image(s, triple):
    """Inversion of a block: (-s, sorted negated pairs) and the sign of the wedge."""
    negated = [(-a, -b) for a, b in triple]
    sorted_pairs = [tuple(sorted(p)) for p in negated]
    sign = sort_sign(sorted_pairs)
    for p in negated:
        sign *= sort_sign(p)
    return (-s, tuple(sorted(sorted_pairs))), sign


def system(goal):
    """Rows, block wedges W, slot columns J, moves S, the slot map and the partition."""
    goal = validate(goal)
    rows = list(combinations(goal["points"], 3))
    blocks = [(s, triple) for s in goal["sums"] for triple in combinations(pairs(goal, s), 3)]
    index = {b: k for k, b in enumerate(blocks)}
    kept, wedges, lifts = [], [], []
    for s, triple in blocks:
        col = Counter(wedge(triple))
        lift = None
        if goal["sector"] == "odd":
            dest, sign = image(s, triple)
            require(dest in index, f"the image of block {(s, triple)} is missing")
            if dest < (s, triple):
                continue
            if dest == (s, triple):
                require(sign == -1, "a self-inverse block must change sign")
                lift = {"image": "self", "sign": sign}
            else:
                for k, v in wedge(dest[1]).items():
                    col[k] -= sign * v
                lift = {"image": [dest[0], [list(p) for p in dest[1]]], "sign": sign}
        kept.append((s, triple))
        wedges.append({k: v for k, v in col.items() if v})
        lifts.append(lift)
    slots, moves, slot_map = [], [], []
    for k, ((s, triple), col) in enumerate(zip(kept, wedges)):
        base = len(slots)
        for r in range(3):
            slots.append(dict(col))
            slot_map.append({"block": k, "sum": s, "pairs": [list(p) for p in triple[r:] + triple[:r]],
                             "slot": r, "lift": lifts[k]})
        moves.append({base: 2, base + 2: -2})
        moves.append({base: -2, base + 1: 2})
    partition = {"format": "encabulator/block-partition-v1", "count": len(kept),
                 "block_of": [k for k in range(len(kept)) for _ in range(3)],
                 "weights": ["1"] * len(slots)}
    return {"goal": goal, "rows": rows, "blocks": kept, "W": wedges, "J": slots, "S": moves,
            "slot_map": slot_map, "partition": partition}


def laurent_determinant():
    """F = D det(X_i^j - X_i^-j) of SUMS (2)-(4), with D expanded over all eight masks."""
    det = Counter()
    for perm in permutations((1, 2, 3)):
        for signs in product((-1, 1), repeat=3):
            exp = tuple(signs[i] * perm[i] for i in range(3))
            det[exp] += sort_sign(perm) * signs[0] * signs[1] * signs[2]
    # D = P^2 T^-4 prod_I (T - X_I^-1), variables (T, X1, X2, X3).
    d = Counter({(-4, 2, 2, 2): 1})
    for mask in product((0, 1), repeat=3):
        nxt = Counter()
        for (t, *x), v in d.items():
            nxt[(t + 1, *x)] += v
            nxt[(t, *(xi - m for xi, m in zip(x, mask)))] -= v
        d = Counter({k: v for k, v in nxt.items() if v})
    f = Counter()
    for (t, *x), u in d.items():
        for e, v in det.items():
            f[(t, *(a + b for a, b in zip(x, e)))] += u * v
    return {k: v for k, v in f.items() if v}


def witness(sys_, f):
    """Coefficient at (s, first endpoints) in slot zero of each block, as a sparse vector."""
    entries = []
    for k, (s, triple) in enumerate(sys_["blocks"]):
        value = f.get((s, *(p[0] for p in triple)), 0)
        if value:
            entries.append([3 * k, str(value)])
    return {"length": len(sys_["J"]), "entries": entries}


def documents(sys_):
    rows = sys_["rows"]
    j_doc, j_sha = export(rows, sys_["J"])
    s_doc, s_sha = export(list(range(len(sys_["J"]))), sys_["S"])
    return j_doc, j_sha, s_doc, s_sha


def raw(doc):
    return matrix_bytes(doc["rows"], doc["columns"], [tuple(e) for e in doc["entries"]]) + b"\n"


def check(folder=FOLDER, research=None):
    """Rebuild the odd system and compare every derived and stored file."""
    sys_ = system(ODD_GOAL)
    j_doc, _, s_doc, _ = documents(sys_)
    for name, digest in RAW.items():
        data = (folder / name).read_bytes()
        require(sha256(data).hexdigest() == digest, f"{name} differs from the pinned bytes")
    require((folder / "J.json").read_bytes() == raw(j_doc), "J.json differs from the rebuilt J")
    require((folder / "S.json").read_bytes() == raw(s_doc), "S.json differs from the rebuilt S")
    require(json.loads((folder / "blocks.json").read_bytes()) == sys_["partition"], "blocks.json")
    rep = json.loads((folder / "representative.json").read_bytes())
    require(rep == witness(sys_, laurent_determinant()), "representative.json")
    source = json.loads((folder / "source.json").read_bytes())
    require(source["slot_map"] == sys_["slot_map"], "slot map")
    require(source["goal"] == ODD_GOAL, "goal")
    if research is not None:
        root = Path(research) / "roadmap"
        require(sha256((root / "elliptic_sums.py").read_bytes()).hexdigest() == GENERATOR_SHA256,
                "the research generator differs from the pinned file")
        for name, digest in RAW.items():
            require(sha256((root / "evidence/odd-sums" / name).read_bytes()).hexdigest() == digest,
                    f"research {name} differs from the pinned bytes")
    return sys_


def build(research, folder=FOLDER):
    root = Path(research) / "roadmap"
    require(sha256((root / "elliptic_sums.py").read_bytes()).hexdigest() == GENERATOR_SHA256,
            "the research generator differs from the pinned file")
    folder.mkdir(exist_ok=True)
    for name, digest in RAW.items():
        data = (root / "evidence/odd-sums" / name).read_bytes()
        require(sha256(data).hexdigest() == digest, f"research {name} differs from the pinned bytes")
        (folder / name).write_bytes(data)
    sys_ = system(ODD_GOAL)
    j_doc, j_sha, s_doc, s_sha = documents(sys_)
    registry = json.loads((root / "evidence/registry.json").read_bytes())
    entries = registry["entries"]
    entry = next(e for e in entries if e.get("id") == "odd-sums")
    source = {
        "format": "encabulator/research-fixture-source-v1",
        "research_repository": "HMarcusWH/beilinson-soule-encabulator",
        "research_commit": RESEARCH_COMMIT,
        "merge_commit": "645872e450e01cb09fa5b00eae6171d3039e8e4b",
        "generator": {"path": "roadmap/elliptic_sums.py", "sha256": GENERATOR_SHA256,
                      "arguments": ["--generate", "DIR"]},
        "registry": {"id": entry["id"], "statement": entry["statement"], "scope": entry["scope"]},
        "raw_sha256": RAW,
        "canonical_sha256": {"J": j_sha, "S": s_sha},
        "field": "Q",
        "goal": ODD_GOAL,
        "rows": "every increasing triple of points -5..5 in lexicographic order (165)",
        "columns": "three cyclic slots per kept block; blocks by sum, then lexicographic triples of pairs",
        "allowed_moves": "(2, 0, -2) and (-2, 2, 0) on the three slots of each block (58)",
        "transformations": ["wedge of first-minus-second differences in the sorted triple basis",
                            "odd sector: keep the smaller block of each inversion pair, subtract the signed image"],
        "upstream": ("The last call of roadmap/elliptic_sums.py (lines 229-230) is inside assert, so "
                     "python -O drops run(...) and --generate. Fix upstream separately; RE2 uses the "
                     "pinned files."),
        "slot_map": sys_["slot_map"],
    }
    (folder / "source.json").write_text(json.dumps(source, indent=1) + "\n")
    (folder / "blocks.json").write_text(json.dumps(sys_["partition"], separators=(",", ":")) + "\n")
    (folder / "representative.json").write_text(
        json.dumps(witness(sys_, laurent_determinant()), separators=(",", ":")) + "\n")
    check(folder, research)
    return source


def operands(sector):
    """J, S, the block partition and the Laurent representative of the -5..5, -4..4 window."""
    sys_ = system(dict(ODD_GOAL, sector=sector))
    j_doc, _, s_doc, _ = documents(sys_)
    return {"J.json": j_doc, "S.json": s_doc, "blocks.json": sys_["partition"],
            "representative.json": witness(sys_, laurent_determinant())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("check", "build", "operands"))
    ap.add_argument("--research")
    ap.add_argument("--sector", choices=("full", "odd"), default="odd")
    ap.add_argument("--out", help="directory for the operands command")
    a = ap.parse_args(argv)
    if a.command == "operands":
        if not a.out:
            ap.error("operands needs --out")
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        docs = operands(a.sector)
        for name, doc in docs.items():
            (out / name).write_text(json.dumps(doc, separators=(",", ":")) + "\n")
        print(json.dumps({"sector": a.sector, "slots": docs["J.json"]["columns"],
                          "blocks": docs["blocks.json"]["count"], "moves": docs["S.json"]["columns"]}))
        return 0
    if a.command == "build":
        if not a.research:
            ap.error("build needs --research")
        build(a.research)
    sys_ = check(research=a.research)
    print(json.dumps({"checked": True, "rows": len(sys_["rows"]), "slots": len(sys_["J"]),
                      "blocks": len(sys_["blocks"]), "moves": len(sys_["S"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
