"""Separate native child time from the repeated eight-request warm path."""
from argparse import ArgumentParser
import json
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[2]/"companions/mcp/tests/benchmark_integrated.py"
PAIRS = HERE/"paired_installs.py"


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def child():
    from encabulator_mcp import registry, shtuka
    from encabulator_mcp.backends import configure
    from encabulator_mcp.limits import encode, decode
    configure()
    registry.modules()
    bench = runpy.run_path(str(SCRIPT))
    case = bench["corpus"]()["eight_distinct"]
    calls = bench["packets"](case,"separate")
    need(len(calls)==8,"workload")
    native = shtuka.native
    times = []

    def measured(*a, **kw):
        start = time.perf_counter_ns()
        answer = native(*a,**kw)
        times.append(time.perf_counter_ns()-start)
        return answer

    def warm(packet):
        _, args = decode(encode(["shtuka", packet]))
        validated = registry.model("shtuka").model_validate(args, strict=True)
        return decode(encode({"ok": shtuka.shtuka(**validated.model_dump())}))["ok"]

    shtuka.native = measured
    for cmd in sys.stdin:
        if cmd.strip()=="profile":
            import cProfile
            import pstats
            profile = cProfile.Profile()
            profile.enable()
        times.clear()
        start = time.perf_counter_ns()
        results = [warm(call) for call in calls]
        elapsed = time.perf_counter_ns()-start
        row = dict(total_ns=elapsed,native_ns=sum(times),residual_ns=elapsed-sum(times),
                   calls=len(times),response_sha256=bench["digest"](results))
        if cmd.strip()=="profile":
            profile.disable()
            entries = pstats.Stats(profile).stats
            row["functions"] = [dict(module=Path(k[0]).name,name=k[2],line=k[1],calls=v[1],
                                     self_seconds=v[2],cumulative_seconds=v[3])
                                for k,v in sorted(entries.items(),key=lambda z:-z[1][3])[:40]]
        print(json.dumps(row),flush=True)


def panel(options):
    compare = runpy.run_path(str(PAIRS))
    result = dict(engines={},rounds=[],workload="eight_distinct/separate",same_version=options.same_version)
    children = {}
    try:
        for key,expected in (("a12","0.11.0" if options.same_version else "0.10.0"),("a13","0.11.0")):
            python,native = [path.resolve(strict=True) for path in getattr(options,key)]
            env,record = compare["identify"](python,native)
            need(record["identity"]["package"]==expected, "release mismatch")
            identity = ("from importlib.util import find_spec;from pathlib import Path;"
                        "from hashlib import sha256;"
                        "print(sha256(Path(find_spec('encabulator_mcp.shtuka').origin).read_bytes()).hexdigest())")
            record["handler_sha256"]=subprocess.check_output([python,"-IB","-c",identity],text=True,env=env).strip()
            result["engines"][key]=record
            children[key] = subprocess.Popen([python,"-IBu",__file__,"--child"],text=True,env=env,
                                             stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        a,b = result["engines"].values()
        need(all(a[k]==b[k] for k in ("python","pydantic")), "different dependencies")
        if options.same_version:
            need(a["identity"]==b["identity"] and a["native_sha256"]==b["native_sha256"]
                 and a["handler_sha256"]!=b["handler_sha256"],"different checker or unchanged handler")
        reference = None
        for i in range(-1,options.samples+1):
            order = ["a12","a13"] if i%2==0 else ["a13","a12"]
            kind = "warmup" if i==-1 else "profile" if i==options.samples else "sample"
            row = dict(index=i,order=order,kind=kind)
            for key in order:
                process = children[key]
                print(kind,file=process.stdin,flush=True)
                output = process.stdout.readline()
                need(output,"child failed")
                item = row[key] = json.loads(output)
                reference = reference or item["response_sha256"]
                need(item["response_sha256"]==reference and item["calls"]==8 and item["residual_ns"]>0,
                     "unmatched responses or accounting")
            result["rounds"].append(row)
        for process in children.values():
            process.stdin.close()
            need(process.wait(timeout=30)==0,"abnormal child exit")
        return result
    finally:
        for process in children.values():
            if process.poll() is None:
                process.kill()
                process.wait()


if __name__=="__main__":
    if sys.argv[1:]==["--child"]:
        child()
    else:
        parser=ArgumentParser(description=__doc__)
        parser.add_argument("--out",type=Path,required=True)
        parser.add_argument("--a12",type=Path,nargs=2,required=True)
        parser.add_argument("--a13",type=Path,nargs=2,required=True)
        parser.add_argument("--samples",type=int,default=24,choices=range(20,101))
        parser.add_argument("--same-version",action="store_true",
                            help="compare two 0.11.0 handlers, using --a12 for the control")
        opts=parser.parse_args()
        rows=panel(opts)
        with opts.out.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(rows,f,sort_keys=True,indent=2)
            f.write("\n")
        print("Verified",opts.samples,"matched pairs")
