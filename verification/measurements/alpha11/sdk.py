"""Build the standalone Rust source SDK and exercise it outside the checkout."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import subprocess
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[3]
SDK = "companions/solver"
VERSION = tomllib.loads((ROOT / "Cargo.toml").read_text())["package"]["version"]


def pack(out):
    files = {}
    packages = ("", "profiles/arbitrary-precision", "profiles/exact-complex",
                "profiles/validated-real", "companions/boardman", SDK)
    for package in packages:
        root = ROOT/package
        for name in ("Cargo.toml","Cargo.lock","README.md","CRATE.md","LICENSE","NOTICE"):
            if (root/name).is_file():
                files[(root/name).relative_to(ROOT).as_posix()] = (root/name).read_bytes()
        for sub in ("src","data","lean","examples") if package.startswith("companions") else ("src",):
            for f in (root/sub).rglob("*"):
                if f.is_file() and f.suffix in (".rs",".json",".lean",".tsv"):
                    files[f.relative_to(ROOT).as_posix()] = f.read_bytes()
    # Check every local path dependency before writing the release artifact.
    for package in packages:
        manifest = tomllib.loads(files[(Path(package)/"Cargo.toml").as_posix()].decode())
        for spec in manifest.get("dependencies", {}).values():
            if isinstance(spec, dict) and "path" in spec:
                path = (ROOT/package/spec["path"]/"Cargo.toml").resolve().relative_to(ROOT)
                if path.as_posix() not in files:
                    raise ValueError(f"unbundled dependency {path}")
    sample = ROOT/SDK/"tests/alpha11"
    files["application/src/main.rs"]=(sample/"consumer.rs").read_bytes()
    files["application/src/F2.request.json"]=(sample/"F2.request.json").read_bytes()
    files["application/src/scale.request.json"]=(ROOT/"qa/calculus/scale.request.json").read_bytes()
    files["application/Cargo.toml"]=b"""[package]
name = "re2-consumer"
version = "0.0.0"
edition = "2021"
publish = false
[dependencies]
riemann-encabulator-2-solver = { path = "../companions/solver" }
serde_json = "=1.0.157"
[profile.release]
overflow-checks = true
"""
    # Keep every third-party dependency locked even for a standalone consumer.
    lock=files[SDK+"/Cargo.lock"].decode()
    files["application/Cargo.lock"]=(lock+"""
[[package]]
name = "re2-consumer"
version = "0.0.0"
dependencies = [
 "riemann-encabulator-2-solver",
 "serde_json",
]
""").encode()
    files["CONTENTS.json"]=(json.dumps(dict(version=VERSION,files={k:sha256(x).hexdigest()
        for k,x in files.items()}),sort_keys=True,indent=2)+"\n").encode()
    with zipfile.ZipFile(out,"x") as archive:
        for name, data in sorted(files.items()):
            item=zipfile.ZipInfo(name)
            item.external_attr=0o100644<<16
            archive.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED)
    print(out.name,len(files),sha256(out.read_bytes()).hexdigest(),flush=True)


def exercise(out, python, lean, offline):
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(out) as archive:
            archive.extractall(tmp)
        app=Path(tmp)/"application"
        env={k:v for k,v in os.environ.items() if not k.startswith("ENCABULATOR_")}
        env["CARGO_TARGET_DIR"]=str(app/"target")
        cmd=["cargo","run","--locked","--release"]
        if offline:
            cmd.append("--offline")
        subprocess.run(cmd+["--",str(python),str(lean)],env=env,cwd=app,check=True,timeout=600)
        for directory in (Path(tmp),app):
            assert not (directory/".git").exists()


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--python",type=Path)
    p.add_argument("--lean",type=Path)
    p.add_argument("--offline",action="store_true")
    args=p.parse_args()
    pack(args.out)
    if args.python or args.lean:
        if not args.python or not args.lean:
            p.error("specify both --python and --lean")
        exercise(args.out,args.python.absolute(),args.lean.absolute(),args.offline)
