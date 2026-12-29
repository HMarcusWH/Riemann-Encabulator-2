"""Cross-check finite rational bidegree dimensions during the trusted Shtuka replay.

python3 -IBS check_cells.py --kit /path/to/research/kits/shtuka --re2 /path/to/RE2

The hook runs only in this process and checks pages already produced
during replay. Source and receipt files stay unchanged.
"""
from collections import Counter
import argparse
import json
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--kit", required=True, type=Path)
parser.add_argument("--re2", required=True, type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.kit.resolve()))
import replay
from model import linear, need, read

counts = Counter()
original = replay.Audit.compare_pages


def with_cell_check(self, g, result):
    if not self.construct:  # Skip the extra bank replay of the same cancellation example.
        return original(self, g, result)
    grade, _, _, degree, _ = linear(g)
    initial = Counter((i, k-i) for i, k in zip(grade, degree))
    counts["complexes"] += 1
    construct = self.H.filtered

    def observe(page, proof, return_page=False):
        src, dst, project, other = construct(page, proof, return_page)
        r = page["page"]
        current = initial.copy()
        for k, i, j in result["degree_pairs"]:
            if j - i < r:
                current[i, k-i] -= 1
                current[j, k+1-j] -= 1
        need(all(v >= 0 for v in current.values()), "negative dimension")
        need(current == Counter(src["bidegrees"]), "wrong cell dimensions")
        counts["pages"] += 1
        counts["initial_positions_checked"] += len(initial)
        counts["nonempty_cells"] += len(+current)
        return src, dst, project, other

    self.H.filtered = observe
    try:
        return original(self, g, result)
    finally:
        self.H.filtered = construct


replay.Audit.compare_pages = with_cell_check
report = replay.run(args.re2)
need(report == read(args.kit / "receipts/integration.json"), "original replay totals changed")
need(report["page_comparisons"] == counts["pages"], "incomplete coverage")
print(json.dumps(dict(bidegrees=counts, original_replay=report), indent=2))
