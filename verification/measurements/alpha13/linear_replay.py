"""Replay both producers' certificates on both releases and test attempted overrides."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def observe(binaries, root):
    def run(name, *args):
        return subprocess.run([binaries[name],*args],capture_output=True,timeout=30,cwd=root)

    (root/"M").write_text('{"rows":1,"columns":1,"entries":[[0,0,7]]}',encoding="ascii")
    (root/"B").write_text("[[1,0],[0,1]]",encoding="ascii")
    results = dict(binaries={k:sha256(p.read_bytes()).hexdigest() for k,p in binaries.items()},cases=[])
    for producer in binaries:
        for mode,subject,option,value,change in (("rank","M","--modulus","7","11"),
                                               ("lll","B","--delta","3/4","1/2")):
            cert = root/(producer+mode+".json")
            run(producer,mode,subject,option,value,"--out",cert).check_returncode()
            if mode=="rank":
                need(json.loads(run(producer,mode,subject,option,change).stdout)["rank"]==1,"rank in F11")
            for reader in binaries:
                response = run(reader,"check",cert,subject)
                response.check_returncode()
                answer = json.loads(response.stdout)["replay"]
                if mode=="rank":
                    need(answer==dict(field="F_7",rank=0),"rank in F7")
                override = run(reader,"check",cert,subject,option,change)
                copy = root/(producer+reader+mode+"Copy")
                output = run(reader,"check",cert,subject,"--out",copy)
                repeated = run(reader,mode,subject,option,value,option,change)
                if reader=="alpha13":
                    need(override.returncode and output.returncode and not copy.exists()
                         and repeated.returncode,"accepted override")
                results["cases"].append(dict(mode=mode,producer=producer,reader=reader,
                    proof_sha256=sha256(cert.read_bytes()).hexdigest(),replayed=answer,
                    override_exit=override.returncode,output_exit=output.returncode,
                    duplicate_exit=repeated.returncode))
    return results


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--alpha12",type=Path,required=True)
    parser.add_argument("--alpha13",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    with TemporaryDirectory() as folder:
        result=observe({k:getattr(args,k).resolve(strict=True) for k in ("alpha12","alpha13")},Path(folder))
    with args.out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(len(result["cases"]),"replays")
