"""Replay both exact 9x9 source archives on V18--V20, including every vector and the allowance."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import calculus as test


def require(ok, label):
    if not ok:
        raise ValueError(label)


def run(exe, spec, args, expected, *, met=True):
    request = test.request(spec, dict(input=args,want=expected))
    result = test.invoke(exe,"solve",request)
    require(result["status"] == "checked" and result["objective_met"] is met, (spec["id"],result.get("conclusion")))
    conclusion,_ = test.reviewer.check(request["goal"],result["evidence"],max_work=request["limits"]["replay_work"])
    require(test.reviewer.raw(conclusion) == test.reviewer.raw(result["conclusion"]), "review differs")
    return result


def positive(matrix):
    a = [row[:] for row in matrix]
    for i in range(len(a)):
        if a[i][i] <= 0:
            return False
        for j in range(i+1,len(a)):
            for k in range(i+1,len(a)):
                a[j][k] -= a[j][i]*a[i][k]/a[i][i]
    return True


def campaign(exe, variants, name):
    folder = test.ROOT / "qa/integration/research-capabilities/cases/inputs"
    file = folder / ("weil-matrix-"+name+".goal.json")
    data = test.read(file)["statement"]["matrix"]
    a = [[Q(x) for x in row] for row in data]
    it = range(9)
    require(len(a)==9 and all(a[i][j]==a[j][i]==a[8-i][8-j] for i in it for j in it),"symmetry")
    d = [a[i][i] for i in it]
    p = [(i-4)*a[i][4] for i in it]
    b = [[d[i] if i==j else (p[i]-p[j])/(i-j) for j in it] for i in it]
    rho = max(sum(abs(a[i][j]-b[i][j]) for j in it) for i in it)
    require(rho == Q(15183904417,321824063581836660255252875701564928559935215658556456960),"archive residual")
    operator = dict(d=list(map(str,d)),psi=list(map(str,p)))
    args = dict(matrix=data,basis=[str(i-4) for i in it],center=4)
    compressed = run(exe,variants["V19"],args,dict(operator,residual=str(rho)))
    require(compressed["evidence"]["result"]["proof"]["witness"]["matched"] == 25,"source equality count")
    vectors = [[int(i==j) for i in it] for j in it]+[[((i+5)*(j+3)+j*j)%37-18 for i in it] for j in range(20)]
    for v in vectors:
        expected = [sum(b[i][j]*v[j] for j in it) for i in it]
        observed = run(exe,variants["V18"],dict(operator=operator,vector=list(map(str,v)),precision_bits=128),
                       dict(value=list(map(str,expected)),residual="0"))
        y = list(map(Q,observed["conclusion"]["value"]))
        require(y == expected and max(abs(y[i]-sum(a[i][j]*v[j] for j in it)) for i in it) <= rho*max(map(abs,v)),
                "archive action")
    costs = dict(compression=str(rho),source="0",action="0",truncation="0")
    goal = dict(operator=operator,subspace="full",costs=costs,test=dict(kind="lower",margin=str(Q(1,10**90))))
    run(exe,variants["V20"],goal,dict(sign="lower_bound"))
    shifted = [[b[i][j]-rho*(i==j) for j in it] for i in it]
    require(positive(shifted) and positive(a),"strict pivots")
    shifted[0][0] = Q(-1)
    require(not positive(shifted),"positive after corruption")
    operator["d"][0] = "-1"
    run(exe,variants["V20"],goal,dict(sign="lower_bound"),met=False)
    return dict(name=name, file_sha256=hashlib.sha256(file.read_bytes()).hexdigest(), matched=25,residual=str(rho),
                positive_after_allowance=True, negative_control="objective_unmet", checked_vectors=len(vectors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    with (test.QA/"variants.csv").open(newline="",encoding="utf-8") as file:
        variants = {v["id"]:v for v in csv.DictReader(file)}
    result = [campaign(args.binary.resolve(strict=True),variants,k) for k in ("base","lowered")]
    if args.out:
        args.out.write_bytes(test.reviewer.raw(result))
    print("PASS both archives, 58 actions, 2 compressions, 4 sign tests and independent reviews")


if __name__ == "__main__":
    main()
