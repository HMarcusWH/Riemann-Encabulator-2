"""Extract a development preview from a matching source, package replay and four local shards."""
from argparse import ArgumentParser
import json
from hashlib import sha256
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes())


def extract(preview, registry, packages, integration):
    core = load(preview)
    rev, tree = core["commit"], core["tree"]
    package = load(packages / "replay.json")
    footprint = load(packages / "footprint.json")
    if (package["commit"] != rev or footprint["commit"] != rev or
            package["status"] != "technical-preview" or core["release_admission"] != "BLOCKED"):
        raise ValueError("inconsistent preview identity or status")
    files = {}
    for item in package["archives"]:
        name = item["file"]
        if Path(name).name != name or name in files or name not in footprint["archives"]:
            raise ValueError("unexpected archive")
        data = (packages / name).read_bytes()
        if sha256(data).hexdigest() != item["sha256"] or len(data) != footprint["archives"][name]["bytes"]:
            raise ValueError(name)
        files[name] = dict(sha256=item["sha256"], **footprint["archives"][name])
    if set(files) != set(footprint["archives"]) or len(files) != 12:
        raise ValueError("incomplete package replay")
    shards = {}
    for name in ("quick", "finite", "spectral", "delivery"):
        run = load(integration / (name + ".json"))
        if (run["shard"] != name or run["status"] != "success" or run["candidate"] != rev or
                run["tree"] != tree or not run["cases"] or any(v["status"] != "passed" for v in run["cases"])):
            raise ValueError(name)
        shards[name] = [v["id"] for v in run["cases"]]
    modes = {}
    for mode in core["profiles"]:
        if mode["candidate_inherited_controls"] != mode["external_inherited_controls"]:
            raise ValueError("control mismatch")
        modes[mode["profile"]] = dict(controls=len(mode["candidate_inherited_controls"]),
                                      recipes=len(mode["recipes"]))
    lean = load(registry)
    return dict(commit=rev, tree=tree, host=core["host"], status=package["status"],
                release_admission=core["release_admission"], exact_cases=len(core["reference_ids"]), modes=modes,
                contracts=len(lean["contracts"]), source_rows=len(lean["lean_sources"]),
                registry_sha256=sha256(registry.read_bytes()).hexdigest(), archives=files, shards=shards,
                panel=load(integration / "delivery.json")["detail"]["panelReplay"],
                spectral=load(integration / "spectral.json")["detail"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("preview", "registry", "packages", "integration"):
        parser.add_argument(name, type=Path)
    print(json.dumps(extract(**vars(parser.parse_args())), indent=2))
