"""Hostile source/action tests at exact endpoints and shifts. Requires python-flint and the Rust example."""
import argparse
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/"verification"), str(ROOT/"companions/discovery")]
import check_weil_action as review
import weil_action as make
from weil_contract import digest, example, read, require, validate


def reject(run,*args):
    try:
        run(*args)
    except (ValueError,TypeError):
        return
    raise AssertionError("invalid statement accepted")


def mutation(q,result,path,replacement):
    changed = deepcopy(result)
    part = changed
    for component in path[:-1]:
        part = part[component]
    require(part[path[-1]] != replacement,path)
    part[path[-1]] = replacement
    changed["operator_sha256"] = digest(changed["source"])
    reject(review.verify,q,changed)


def exercise(kernel, extended):
    def accept(q):
        result,_ = make.produce(q,kernel)
        verdict = review.verify(q,result)
        require(verdict["verified"] and verdict["positivity"]=="unresolved","overclaim")
        return result

    q = example(8,dict(log_integer=64))
    direct = accept(q)
    printed = accept(example(8,dict(log_integer=64),formula="printed-4.14"))
    shifted = accept(example(8,dict(log_integer=64),shift="3/2"))
    d = direct["source"]["d"]
    for row in (printed,shifted):
        require(row["source"]["psi"] == direct["source"]["psi"],"off-diagonal convention drift")
    for x,p,s in zip(d, printed["source"]["d"],shifted["source"]["d"], strict=True):
        correction = list(map(Q,direct["source"]["archimedean"]["conversion"]))
        require(Q(x[1])-Q(p[0]) >= correction[1] >= correction[0] >= Q(x[0])-Q(p[1]) > 0,"conversion")
        require(all(Q(b)-Q(a) == Q(3,2) for a,b in zip(x,s,strict=True)), "shift applied more than once")
    require(accept(example(1,dict(rational="4")))["source"]["ledger"]["cutoff"] == 54,"aperture")
    for y in (81,125,256):
        require(accept(example(9,dict(log_integer=y)))["source"]["ledger"]["endpoint_event"],"lost endpoint")
    changes = [
        (["positivity"],"positive"), (["compression_error"],"1"), (["kernel_bits"],129),
        (["source","normalization"],"printed-4.14"),(["source","shift"],"1"),
        (["source","coefficient_bits"],128),(["source","ledger","cutoff"],63),
        (["source","ledger","endpoint_event"],False),(["source","ledger","events_sha256"],"0"*64),
        (["source","archimedean","conversion"],["0","0"]),(["source","d",2],["1","0"]),
        (["source","psi",2],["0","0"]),(["source","channels","primeMode",5],["0","0"]),
        (["source","channels","archDiagonal",7],["0","0"]),(["source","channels","poleMode",4],["1","1"]),
        (["source","channels","poleDiagonal",3],["-1","1"]),(["value",0],["1","1"]),
        (["coefficient_error",0],"0"),(["kernel_error",-1],"0"),(["work"],1)
    ]
    for path, replacement in changes:
        mutation(q,direct,path,replacement)
    for field,value in (("formula","printed-4.14"),("shift","1"),("aperture",dict(log_integer=65))):
        foreign = deepcopy(q)
        foreign["source"][field] = value
        substituted = deepcopy(direct)
        substituted["request_sha256"] = digest(foreign)
        substituted["source"]["source_sha256"] = digest(foreign["source"])
        substituted["operator_sha256"] = digest(substituted["source"])
        reject(review.verify,foreign,substituted)
    for cap,amount in [("event_work",direct["source"]["ledger"]["work"]),("action_work",direct["work"])]:
        other = deepcopy(q)
        other["limits"][cap] = amount
        accept(other)
        other["limits"][cap] -= 1
        adapted = dict(direct,request_sha256=digest(other))
        reject(review.verify,other,adapted)
        try:
            make.produce(other,kernel)
        except (ValueError,subprocess.CalledProcessError):
            pass
        else:
            raise AssertionError("over-budget source or action")
    reject(validate,dict(q,vector=q["vector"][:-1]))
    reject(validate,dict(q,source=dict(q["source"],shift="2/4")))
    reject(validate,dict(q,source=dict(q["source"],K=True)))
    reject(validate,dict(q,source=dict(q["source"],revision="unrelated")))
    reject(validate,dict(q,extra=0))
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"input.json"
        for data in (b'{"K":2,"K":1}',b'{"i":1.0}',b'{"i":NaN}'):
            path.write_bytes(data)
            reject(read,path)
    if extended:
        near = []
        for y in (94248,94249,94250):
            receipt = accept(example(6,dict(log_integer=y)))
            near.append(receipt["source"]["ledger"])
        require([r["events"] for r in near] == [9194,9195,9195],"cutoff neighbors")
        require([r["endpoint_event"] for r in near] == [False,True,False],"prime square")
        print("Checked both adjacent cutoffs",[(r["cutoff"],r["events"]) for r in near])
    print("PASS shifted and printed sources, quadrant boundaries, independent convolution and",len(changes),
          "evidence mutations, 3 substitutions, 2 budget boundaries and 8 malformed inputs")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kernel",type=Path)
    cli.add_argument("--extended",action="store_true")
    args = cli.parse_args()
    exercise(args.kernel.resolve(strict=True),args.extended)
