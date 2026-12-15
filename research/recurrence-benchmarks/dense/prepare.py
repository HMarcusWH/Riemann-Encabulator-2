"""Rebuild inputs using the earlier dc1c653 replay archive."""

import gzip
import hashlib
import json
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")
source = Path(sys.argv[1])
out = Path("inputs")
out.mkdir()


def get(folder, f):
    with gzip.open(source / folder / "results" / (f + ".json.gz")) as h:
        return json.load(h)


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def write(f, obj):
    (out / (f + ".json.gz")).write_bytes(gzip.compress(encode(obj), mtime=0))


sha = lambda o: hashlib.sha256(encode(o)).hexdigest()
prior = get("novel", "predictions")
bank = get("novel", "models")
assert sha(bank) == "72232ab95aab35b602fd4e5f15c615b5372b67d08eacccc3dbdc4144a7d3a22a"
st = get("learning", "methods")[-1]
proofs = get("novel", "certificates")
write("bank", bank)
write("prior", st)
write(
    "references",
    {
        x["id"]: dict(
            hankel=sha(p["wide"]),
            bm=sha(p["BM"]),
            bounded=sha(p["screened_retrained"]),
            upgraded=sha(p["upgraded"]),
            proof=sha(proofs[x["id"]]),
        )
        for x, p in zip(bank, prior, strict=True)
    },
)
print(len(st["facts"]), len(st["programs"]), sha(st))
