"""Verify the shipped versions and the four independent installation pins."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tomllib
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verification"))
from release_identity import MANIFEST


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def raw(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",",":"))+"\n").encode()


def compatibility(root=ROOT, solver=None):
    def read(name):
        return json.loads((root/name).read_bytes())

    def config(name, section="package"):
        with (root/name).open("rb") as stream:
            return tomllib.load(stream)[section]

    path = root/"qa/calculus/versions.json"
    contract = json.loads(path.read_bytes())
    require(contract["format"]=="encabulator/component-compatibility-v1","compatibility schema")
    current = contract["current"]
    packages = contract["packages"]
    manifest = root / MANIFEST
    require(packages["manifest"]==manifest.relative_to(root).as_posix()
            and packages["sha256"]==sha256(manifest.read_bytes()).hexdigest(),"package inventory pin")
    cargo = read(manifest)
    require(len(cargo["packages"])==packages["public"]==12
            and sum(x["embedded"] for x in cargo["packages"])==packages["embedded"]==6,"package counts")
    for item in cargo["packages"]:
        entry = config(item["manifest"])
        require(entry["name"]==item["name"] and entry["version"]==current["rust"]==cargo["version"],"Rust version")
    sdk = config("companions/python-sdk/pyproject.toml","project")
    node = read("companions/proof-runtime/package.json")
    require(current["mcp"]==config("pyproject.toml","project")["version"] and
            current["proof_sdk"]==sdk["version"] and current["node"]==node["version"],"companion versions")
    for key, name in (("native","mcp/native"),("solver","solver")):
        entry = config("companions/"+name+"/Cargo.toml")
        require(current[key]==entry["version"] and entry["publish"] is False, "private Rust version")
    require(node["private"] is True and contract["private"]==["native","solver","node"],"package visibility")
    expected = contract["solver_capabilities"]
    require(expected["solver"]==current["solver"] and expected["version"]==2,"capability version")
    for key, name in (("catalogue","catalogue"),("calculus","calculus"),("composition","composition"),
                      ("roles","calculus_roles")):
        data = read("companions/solver/data/"+name+".json")
        require(expected[key+"_sha256"]==sha256(raw(data)).hexdigest(),key+" pin")
        if key=="catalogue":
            require(expected["routes"]==len(data["routes"])==70 and
                    expected["goals"]==len({r["goal"] for r in data["routes"]})==57,"catalogue counts")
    require(contract["resume"]["mutable"]==["limits"] and
            contract["resume"]["cross_release"]=="restart_from_original_question","resume policy")
    report = dict(contract_sha256=sha256(path.read_bytes()).hexdigest(), current=current, expected=expected)
    if solver:
        binary = Path(solver).resolve(strict=True)
        response = subprocess.check_output([binary,"capabilities"],timeout=15)
        require(raw(json.loads(response))==raw(expected),"wrong solver executable")
        report.update(solver_sha256=sha256(binary.read_bytes()).hexdigest())
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver",type=Path)
    print(raw(compatibility(solver=parser.parse_args().solver)).decode(),end="")
