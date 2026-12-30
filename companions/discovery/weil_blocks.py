"""Package an existing offline action proof into ordered, half-open vector blocks."""
import argparse
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"verification"))
from weil_contract import KERNEL, UNIT, bounded, digest, fraction, raw, read, require, validate

WIDTH = 256


def export(q,proof,folder,budget):
    validate(q)
    require(bounded(budget,1,1_300_000_000),"campaign limit")
    identity = digest(q)
    n = len(q["vector"])
    keys = ("value","coefficient_error","kernel_error")
    require(proof["request_sha256"]==identity and all(len(proof[k])==n for k in keys),"wrong input")
    header = {k:v for k,v in proof.items() if k not in keys}
    source = raw(header)
    require(len(source)<=40_000_000,"oversize source")
    previous = sha256(source).hexdigest()
    remaining,extra = divmod(proof["work"],n)
    require(extra==0 and remaining>0,"row price")
    initial = proof["source"]["ledger"]["work"]+1024+(len(source)+63)//64
    require(initial+proof["work"] <= budget,"campaign budget")
    state = dict(next_index=0,work=initial,sum_radius_ticks=0,max_radius_ticks=0)
    manifest = dict(format="encabulator/weil-blocks-v1",request_sha256=identity,header_sha256=previous,
                    proof_sha256=digest(proof),width=WIDTH,coordinates=n,parts=[])
    folder.mkdir(parents=True,exist_ok=False)
    (folder/"header.json").write_bytes(source)
    total_bytes = len(source)
    for ordinal,start in enumerate(range(0,n,WIDTH)):
        stop = min(start+WIDTH,n)
        rows = [[proof[key][i] for key in keys] for i in range(start,stop)]
        ticks = []
        for pair,coeff,convolution in rows:
            error = fraction(coeff)+fraction(convolution)
            value = error*(UNIT*KERNEL)
            require(value.denominator==1 and value>=0 and
                    fraction(pair[1])-fraction(pair[0])==2*error,"error radius")
            ticks.append(int(value))
        charge = (stop-start)*remaining+64+(len(raw(rows))+63)//64
        final = dict(next_index=stop,work=state["work"]+charge,
                     sum_radius_ticks=state["sum_radius_ticks"]+sum(ticks),
                     max_radius_ticks=max(state["max_radius_ticks"],max(ticks)))
        require(final["work"]<=budget,"campaign budget")
        block = dict(ordinal=ordinal,start=start,stop=stop,request_sha256=identity,previous=previous,
                     initial=state,final=final,charge=charge,rows=rows)
        data = raw(block)
        require(len(data)<=512_000 and len(data)-len(raw(rows))<=4096,"oversize block")
        total_bytes += len(data)
        (folder/f"part-{ordinal:04}.json").write_bytes(data)
        previous = sha256(data).hexdigest()
        manifest["parts"].append(previous)
        state = final
    manifest["terminal"] = state
    payload = raw(manifest)
    total_bytes += len(payload)
    require(len(payload)<=65_536 and total_bytes<=80_000_000,"campaign bytes")
    # An interrupted export has no manifest and cannot be mistaken for a complete witness.
    (folder/"manifest.json").write_bytes(payload)
    return dict(blocks=len(manifest["parts"]),bytes=total_bytes,work=state["work"],
                max_radius=str(Fraction(state["max_radius_ticks"],UNIT*KERNEL)),
                proof_sha256=manifest["proof_sha256"],manifest_sha256=digest(manifest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question",type=Path)
    parser.add_argument("proof",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--max-work",type=int,required=True)
    args = parser.parse_args()
    print(raw(export(read(args.question),read(args.proof,80_000_000),args.out,args.max_work)).decode(),end="")


if __name__=="__main__":
    main()
