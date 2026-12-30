"""Measure isolated heap requests for the four synthetic Rust actions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PROFILE = HERE.parents[2]/"profiles/arbitrary-precision"
NAMES = ("allocations","reallocations","requested_bytes","largest_request_bytes",
         "peak_additional_live_bytes","output_live_bytes","work")


def measure(flags):
    build = ["cargo","build","--manifest-path",PROFILE/"Cargo.toml","--lib","--locked",
             "--release","--message-format","json"]
    libs = {}
    for line in subprocess.check_output(build, cwd=PROFILE).splitlines():
        message = json.loads(line)
        if message["reason"] == "compiler-artifact":
            for name in message["filenames"]:
                if name.endswith(".rlib"):
                    libs[message["target"]["name"]] = Path(name)
    source = HERE/"allocations.rs"
    result = dict(format="secant-allocation/v1",system=platform.system(),machine=platform.machine(),
                  rustc=subprocess.check_output(["rustc","-Vv"],text=True).splitlines(),
                  source_sha256=sha256(source.read_bytes()).hexdigest(),
                  implementation_sha256=sha256((PROFILE/"src/secant.rs").read_bytes()).hexdigest(),
                  profile_sha256=sha256(libs["riemann_encabulator_arbitrary_precision"].read_bytes()).hexdigest(),
                  rows={})
    with TemporaryDirectory() as tmp:
        exe = Path(tmp)/("observe.exe" if os.name=="nt" else "observe")
        cmd = ["rustc","--edition=2021","-Dwarnings","-O",source,"-o",exe,*flags]
        for folder in sorted({p.parent for p in libs.values()}):
            cmd.extend(("-L",f"dependency={folder}"))
        for dep in ("riemann_encabulator_arbitrary_precision","num_bigint"):
            cmd.extend(("--extern",f"{dep}={libs[dep]}"))
        subprocess.run(cmd, check=True)
        for line in subprocess.check_output([exe],text=True).splitlines():
            n,*values = line.split()
            result["rows"][n] = dict(zip(NAMES,map(int,values),strict=True))
    if list(result["rows"]) != ["257","1025","4097","34423"]:
        raise ValueError("incomplete allocation panel")
    return result


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--rust-flag",action="append",default=[])
    args = parser.parse_args()
    observed = measure(args.rust_flag)
    with args.out.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(observed,file,indent=2,sort_keys=True)
        file.write("\n")
    print("Verified",len(observed["rows"]),"sizes")
