"""Propose relative image coverage certificates for complete finite windows (issue #52, B9).

Builds the Beilinson-Soule window `all_sums_interval_v1` from the definitions in
pencil_search.py, writes W, A and A_out, certifies their ranks with the native
`encabulator-linear rank` and publishes one checked bundle through
encabulator_mcp.linear_export. verification/check_relative_image.py replays the
reopened bundle and recomputes every rank exactly before publication.

    python3 -B companions/discovery/relative_image.py window 5 --linear BIN --out NEW_DIR
    python3 -B companions/discovery/relative_image.py generic CASE.json

`generic` applies the same rule to an explicit case with exact Python ranks only.
Nothing here is a proof on its own.
"""
import argparse
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import pencil_search as ps  # noqa: E402


def orbit_blocks(n):
    blocks = []
    for s in range(-2 * n, 2 * n + 1):
        orbits = [(x, s - x) for x in range(-n, n + 1) if x < s - x <= n]
        blocks.extend((s, t) for t in combinations(orbits, 3))
    return sorted(blocks)


def exterior(block):
    _, orbits = block
    out = ps.Chain()
    for choice in range(8):
        points = [orbits[k][(choice >> k) & 1] for k in range(3)]
        out.put(tuple(sorted(points)), (1 - 2 * (bin(choice).count("1") & 1)) * ps.parity(points))
    return out


def window(n):
    """Inside blocks, pencil columns and the three matrices on sorted labels."""
    inside = orbit_blocks(n)
    params = ps.pencils(n - 1)
    columns = [ps.totals(ps.d(ps.lift(X, Y, n))) for X, Y in params]
    inner = set(inside)
    union = sorted(inner.union(*columns))
    outside = [u for u in union if u not in inner]
    triples = sorted({t for b in inside for t in exterior(b)})

    def doc(rows, cols, cells):
        index = {r: i for i, r in enumerate(rows)}
        return {"format": "encabulator/sparse-matrix-v1", "rows": len(rows), "columns": cols,
                "entries": sorted([index[r], j, str(v)] for j, r, v in cells)}
    W = doc(triples, len(inside), [(j, t, v) for j, b in enumerate(inside) for t, v in exterior(b).items()])
    A = doc(union, len(columns), [(j, r, v) for j, c in enumerate(columns) for r, v in c.items()])
    A_out = doc(outside, len(columns), [(j, r, v) for j, c in enumerate(columns) for r, v in c.items() if r not in inner])
    for j, c in enumerate(columns):
        product = ps.Chain()
        for label, value in c.items():
            product.add(exterior(label), value)
        ps.need(not product, f"pencil column {j} leaves the kernel of the exterior map")
    return {"inside": len(inside), "pencils": len(params), "matrices": {"W": W, "A": A, "A_out": A_out}}


def publish(n, destination, linear, timeout=1800):
    sys.path.insert(0, str(ROOT / "companions" / "mcp" / "src"))
    from encabulator_mcp.linear_export import Bundle, ExportFailed, canonical_json, sha256
    built = window(n)
    ranks = {}
    with Bundle(destination, {"producer": "relative_image.py window", "n": n}) as bundle:
        for name, matrix in built["matrices"].items():
            bundle.write(f"inputs/{name}.json", canonical_json(matrix))
            summary = json.loads(bundle.run([linear, "rank", bundle.path(f"inputs/{name}.json"),
                                             "--out", bundle.path(f"{name}.json")], timeout, name))
            bundle.adopt(f"{name}.json")
            native = json.loads(bundle.run([linear, "check", bundle.path(f"{name}.json"),
                                            bundle.path(f"inputs/{name}.json")], timeout, name + " check"))
            if native.get("checked") is not True or native.get("replay") != summary.get("replay"):
                raise ExportFailed("verify", "the native rank replay disagrees", name)
            ranks[name] = native["replay"]["rank"]
        wanted = built["inside"] - ranks["W"]
        covered = ranks["A"] - ranks["A_out"]
        if not 0 <= covered <= wanted:
            raise ExportFailed("verify", "covered and wanted contradict containment")
        checker = ROOT / "verification" / "check_relative_image.py"
        independent = json.loads(bundle.run([sys.executable, "-IB", checker, "window", str(n), "--certificates",
                                             bundle.stage], timeout, "check_relative_image"))
        if independent.get("checked") is not True or independent.get("certificates") != ranks:
            raise ExportFailed("verify", "the independent coverage replay disagrees")
        summary = {"format": "encabulator/relative-image-v1", "adapter": "all_sums_interval_v1", "n": n,
                   "inside": built["inside"], "pencils": built["pencils"], "rank_W": ranks["W"],
                   "rank_A": ranks["A"], "rank_out": ranks["A_out"], "wanted": wanted, "covered": covered,
                   "missing": wanted - covered,
                   "scope": "finite coordinate model of this window only; no extrapolation in n"}
        bundle.write("summary.json", canonical_json(summary))
        manifest = {"format": "encabulator/linear-export-v1", "request": bundle.request,
                    "files": {k: bundle.written[k] for k in sorted(bundle.written)},
                    "checks": [{"checker": "encabulator-linear check", "replay": ranks},
                               {"checker": "verification/check_relative_image.py window",
                                "replay": {k: v for k, v in independent.items() if k != "checked"}}]}
        bundle.write("manifest.json", canonical_json(manifest))
        bundle.publish()
    return summary, sha256(canonical_json(manifest))


def generic(doc):
    """Exact Python ranks for an explicit case; see check_relative_image.py for the rule."""
    inside = doc["inside"]
    columns = [{k: Fraction(v) for k, v in c.items()} for c in doc["columns"]]
    next_map = {k: {r: Fraction(v) for r, v in m.items()} for k, m in doc["next"].items()}

    def rank(vectors):
        basis = {}
        count = 0
        for vec in vectors:
            v = dict(vec)
            for p in sorted(basis):
                if v.get(p):
                    f = v[p]
                    for k, x in basis[p].items():
                        v[k] = v.get(k, 0) - f * x
                    v = {k: x for k, x in v.items() if x}
            if v:
                p = min(v)
                basis[p] = {k: x / v[p] for k, x in v.items()}
                count += 1
        return count
    inner = set(inside)
    rank_w = rank([next_map[i] for i in inside])
    rank_a = rank(columns)
    rank_out = rank([{k: v for k, v in c.items() if k not in inner} for c in columns])
    return {"wanted": len(inside) - rank_w, "covered": rank_a - rank_out,
            "missing": len(inside) - rank_w - rank_a + rank_out}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("window", "generic"))
    ap.add_argument("value")
    ap.add_argument("--linear")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.command == "generic":
        print(json.dumps(generic(json.loads(Path(a.value).read_bytes()))))
        return 0
    ps.need(a.linear and a.out, "window needs --linear and --out NEW_DIR")
    summary, digest = publish(int(a.value), a.out, a.linear)
    print(json.dumps(dict(summary, manifest_sha256=digest)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
