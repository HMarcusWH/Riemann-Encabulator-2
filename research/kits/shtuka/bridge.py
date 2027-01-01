"""Use unmodified, source-pinned RE2 checkers. No repository write or build."""

import hashlib
import sys
import types
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import Q, canonical, need, read
from review import check

PINS = {
    "check_linear": "1895cc50fbf00ed930fa0fc1359d93c288cc987b008d6a019422c7f329044c2d",
    "check_solver_homological": "17fa8b4296ef70e8926c2feb26d7c4272ea1ba34872afa427d6d51697f780ac7",
}


def pinned(root, name):
    path = Path(root) / "verification" / (name + ".py")
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == PINS[name], "unexpected RE2 source: " + name)
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    exec(compile(data, str(path), "exec"), mod.__dict__)
    return mod


def certificate(L, H, m, A):
    # Propose using RE2's homological exact echelon helper. The separate
    # linear checker verifies both bounds with a minor and an exact kernel.
    cols = H.reduced(A)[1]
    rows = H.reduced([list(row) for row in zip(*(A[j] for j in cols))])[1]
    free = [j for j in range(len(A)) if j not in cols]
    integer = L.integer_rows(m)
    for p in (2147483647, 1000000007, 1000000009, 998244353, 65537, 257, 17, 5, 3, 2):
        if L.determinant_mod(integer, rows, cols, p):
            break
    else:
        raise RuntimeError("no suitable minor prime in the bounded menu")
    body = dict(
        rank=len(cols),
        minor=dict(rows=rows, columns=cols),
        prime=p,
        kernel=dict(free_columns=free, vectors=[L.sparse_text(v) for v in H.kernel(A)]),
    )
    return dict(
        format=L.CERTIFICATE_FORMAT, kind="rank", matrix_sha256=m.digest(), certificate=body
    )


class Audit:
    def __init__(self, root, bank=None):
        self.L = pinned(root, "check_linear")
        self.H = pinned(root, "check_solver_homological")
        self.construct = bank is None
        self.bank = {} if self.construct else bank
        self.used = set()
        self.pages = 0

    def rank(self, A, m):
        L = self.L
        doc = dict(
            format=L.MATRIX_FORMAT,
            rows=m,
            columns=len(A),
            entries=sorted(
                [i, j, str(v)] for j, col in enumerate(A) for i, v in enumerate(col) if v
            ),
        )
        M = L.Matrix(doc)
        key = M.digest()
        if key not in self.used:
            if self.construct:
                self.bank[key] = certificate(L, self.H, M, A)
            cert = self.bank[key]
            need(
                cert["kind"] == "rank" and "free_columns" not in cert["certificate"],
                "expected Q rank",
            )
            r = L.check(cert, doc)
            need(r["field"] == "Q" and r["rank"] == cert["certificate"]["rank"], "rank scope")
            self.used.add(key)
        return self.bank[key]["certificate"]["rank"]

    def compare_pages(self, g, result):
        """Compare every bidegree, including the zero pages and the stable tail."""
        H = self.H
        f = g["filtration"]
        if type(f) is dict:
            f = [-x for x in f["increasing"]]
        bound = max(f, default=0) - min(f, default=0) + 1
        histogram = Counter((x, t - x, y - x) for t, x, y in result["degree_pairs"])
        probes = set(range(bound + 1)) | {g.get("page", 0)}
        for r in sorted(probes):
            page = dict(g, kind="spectral.page", method="filtered_lifts", page=r)
            src, dst, _, _ = H.filtered(page, None, return_page=True)
            M = [[Q(x) for x in col] for col in src["d"]]
            wanted = result["pages"][min(r, result["stable_from"])]
            need([len(M), H.rank(M)] == wanted[1:], "page mismatch")
            need(len(dst["d"]) == len(M) - 2 * wanted[2], "next dimension")
            indices = set(src["bidegrees"]) | {(p, q) for p, q, t in histogram if t == r}
            for p, q in indices:
                X = [v for u, v in zip(src["bidegrees"], M) if u == (p, q)]
                need(H.rank(X) == histogram[p, q, r], "bidegree mismatch")
            self.pages += 1

    def verify(self, g, doc, compare=True):
        result = check(g, doc, self.rank)
        if compare and "complex" in g:
            self.compare_pages(g, result)
        return result

    def summary(self):
        need(set(self.bank) == self.used, "unconsumed rank certificates")
        return dict(rank_certificates=len(self.used), page_comparisons=self.pages)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("re2")
    parser.add_argument("goal")
    parser.add_argument("receipt")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--save")
    group.add_argument("--replay")
    args = parser.parse_args()
    audit = Audit(args.re2, read(args.replay) if args.replay else None)
    audit.verify(read(args.goal), read(args.receipt))
    print(canonical(audit.summary()))
    if args.save:
        with open(args.save, "x", encoding="utf-8") as file:
            file.write(canonical(audit.bank) + "\n")
