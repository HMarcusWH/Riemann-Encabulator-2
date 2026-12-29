"""Alternate two release builds on the exact historical 48 questions.

Each CLI sample includes process creation and JSON transport. The fresh
launches avoid warm Python and Lean caches. The measured evidence level is
native arithmetic. Use history.py separately to replay the old proof bytes.
"""
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from math import ceil
import argparse
import json
import runpy

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--prior",type=Path,required=True)
    parser.add_argument("--current",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--rounds",type=int,default=23)
    opt=parser.parse_args()
    co=runpy.run_path(str(REPO/"companions/discovery/composition.py"))
    pairs=json.loads((HERE.parent/"pr64/results/proofs.json").read_bytes())
    clients=[co["backend"](cli.resolve()) for cli in (opt.prior,opt.current)]
    assert len(pairs)==48 and opt.rounds>=3
    data=[]
    for i,(q,old) in enumerate(pairs):
        assert not q["objective"].get("formal")
        assert old["candidate"]
        samples=[[[],[]],[[],[]]]
        details=[]
        for r in range(opt.rounds):
            for j in ((0,1) if (r+i)%2==0 else (1,0)):
                t=perf_counter_ns()
                result=clients[j]("composition","solve",q)
                middle=perf_counter_ns()
                candidate=result["candidate"]
                assert result["status"]=="constructed" and candidate
                check=clients[j]("composition","check",dict(request=q,candidate=candidate))
                end=perf_counter_ns()
                assert check["status"]=="checked" and not check["formal"]
                samples[j][0].append((middle-t)//1000)
                samples[j][1].append((end-middle)//1000)
                if r==0:
                    details.append(dict(build=j,work=result["work"],candidate_bytes=len(co["v"].raw(candidate)),
                                        conclusion=candidate["nodes"][-1]["evidence"]))
        assert details[0]["conclusion"]==details[1]["conclusion"],i
        for item in details:
            del item["conclusion"]
        data.append(dict(index=i,kind=q["objects"][q["subject"]]["kind"],
                    request=co["v"].digest(q),samples_us=samples,details=details))
    result=dict(rounds=opt.rounds,cases=data,summary={})
    for key in sorted({r["kind"] for r in data}|{"all"}):
        result["summary"][key]={}
        for phase,label in enumerate(("solve","check")):
            times=[]
            for j in range(2):
                xs=[t for r in data if key in ("all",r["kind"]) for t in r["samples_us"][j][phase]]
                times.append(dict(median_us=median(xs),p95_us=sorted(xs)[ceil(.95*len(xs))-1]))
            result["summary"][key][label]=times
        print(key,result["summary"][key],flush=True)
    opt.out.write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")


if __name__=="__main__":
    main()
