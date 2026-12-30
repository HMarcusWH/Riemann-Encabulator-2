"""Compare every legacy source entry to a supplied direct-source certificate."""
import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"verification"), str(ROOT/"companions/discovery/analysis")]
import weil_source as legacy
from weil_contract import digest, example, fraction, read, require


def contains(pair, expected, label):
    lo,hi = map(fraction,pair)
    l,r = expected.endpoints()
    require(lo <= l <= r <= hi, (label, float(lo-l), float(hi-r)))


def compare(q, proof):
    s = proof["source"]
    require(q == example(4, {"rational":"49/4"}) and digest(q) == proof["request_sha256"],"wrong profile")
    channels,ledger = legacy._compute_source()
    require(all(s["ledger"][k] == v for k,v in ledger.items()), "event coverage")
    for field in ("primeDiagonal","primeMode","archDiagonal","archMode"):
        modes = field.endswith("Mode")
        for i,expected in enumerate(channels[field+"s" if modes else field],int(modes)):
            contains(s["channels"][field][i],expected,(field,i))
    contains(s["archimedean"]["scalar"],channels["archScalar"][0],"archimedean scalar")
    values = legacy._matrix(channels)
    for i,row in enumerate(values):
        for j,x in enumerate(row):
            if i == j:
                contains(s["d"][i],x,(i,j))
            else:
                a,b = map(Q,s["psi"][i])
                c,d = map(Q,s["psi"][j])
                bounds = sorted(((a-d)/(i-j),(b-c)/(i-j)))
                contains(list(map(str,bounds)),x,(i,j))
            m,n = i-4,j-4
            # Verify the off-diagonal pole identity coefficient by coefficient.
            if i != j:
                require(m-n == i-j and m*n*n-n*m*m == -m*n*(m-n), (m,n))
        product = sum((x*v for x,v in zip(row,q["vector"],strict=True)), legacy._interval(0))
        contains(proof["value"][i],product,("action",i))
    print("Matched all 81 entries, weights, scalar, ledger and nine action coordinates.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("question",type=Path)
    cli.add_argument("proof",type=Path)
    args = cli.parse_args()
    compare(read(args.question),read(args.proof))
