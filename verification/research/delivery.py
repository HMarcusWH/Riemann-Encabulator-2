"""Replay all nine finite filter certificates using isolated native, WASI and wheel consumers.

Use --staging to require a commit-bound Cargo archive. For a fully offline run,
preload the pinned Cargo dependencies and point ENCABULATOR_WHEELHOUSE to the
directory prepared by verification/replay_python_wheel.py prepare.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[2]
VERIFIER = ROOT / "companions/proof-verifier"
EXPECTED = ROOT / "qa/integration/filter/expected.json"
sys.path.insert(0, str(ROOT / "verification"))
import replay_profile_packages as packages
import replay_python_wheel as wheel
from check_python_proof_sdk import CLOSED_REGISTRY, verifier_source_digest
from research import panel_replay

RULES = ["positiveRealFilterOptimum", "positiveRealFilterProblem"]
WASI_TARGET = "wasm32-wasip1"
TOOLCHAIN = "+1.100.1"
WORK = {16: 220, 32: 585, 64: 1415, 128: 3262, 256: 7078,
        512: 20257, 1024: 42795, 2048: 89310, 4096: 193818}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def wire(document):
    return (json.dumps(document, indent=2, sort_keys=True) + "\n").encode()


def store(path, data):
    path.write_bytes(data)
    return path


def source_tree(staging, work):
    if staging is None:
        return VERIFIER, None
    package = tomllib.loads((VERIFIER / "Cargo.toml").read_text(encoding="utf-8"))["package"]
    identity = f'{package["name"]}-{package["version"]}'
    path = staging / (identity + ".crate")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    source = packages.stage(path, work / "staged", identity, commit)
    require((source / "Cargo.toml.orig").read_bytes() == (VERIFIER / "Cargo.toml").read_bytes(),
            "staged verifier manifest differs from candidate")
    for item in ["Cargo.lock", "wasm.mjs", "src/main.rs"]:
        require((source / item).read_bytes() == (VERIFIER / item).read_bytes(), f"staged mismatch {item}")
    require(verifier_source_digest(source) == verifier_source_digest(VERIFIER), "staged verifier source mismatch")
    return source, packages.digest(path)


def build_verifiers(work, source):
    target = work / "target"
    env = dict(os.environ, CARGO_TARGET_DIR=str(target))
    manifest = source / "Cargo.toml"
    name = "encabulator-proof-verifier"
    root = work / "installed"
    subprocess.run(["cargo", TOOLCHAIN, "fetch", "--locked", "--manifest-path", manifest],
                   env=env, cwd=source, check=True)
    subprocess.run(["cargo", TOOLCHAIN, "install", "--path", source, "--offline", "--locked",
                    "--root", root, "--bin", name], env=env, cwd=source, check=True)
    native = root / "bin" / (name + (".exe" if os.name == "nt" else ""))
    env["CARGO_TARGET_WASM32_WASIP1_RUSTFLAGS"] = "-C link-arg=--max-memory=67108864"
    subprocess.run(["cargo", TOOLCHAIN, "build", "--release", "--offline", "--locked", "--manifest-path",
                    manifest, "--target", WASI_TARGET], env=env, cwd=source, check=True)
    wasm = target / WASI_TARGET / "release" / (name + ".wasm")
    return native, wasm


def install_wheel(work):
    work.mkdir()
    tools = os.environ.get("ENCABULATOR_WHEELHOUSE")
    directory = Path(tools).resolve() if tools else work / "wheelhouse"
    if not tools:
        wheel.prepare(directory)
    locked = wheel.checked_tools(directory)
    project = tomllib.loads((wheel.PACKAGE / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    stem = project["name"].replace("-", "_") + "-" + project["version"]
    dist = work / "dist"
    dist.mkdir()
    sdist, artifact = wheel.build_archives(work, dist, locked, stem)
    wheel.check_archives(sdist, artifact, stem)
    python, _ = wheel.prepare_consumer(work, "consumer", None, locked[0])
    wheel.pip(python, work, "install", "--no-index", "--no-deps", artifact)
    return python, packages.digest(artifact)


# Run with -I in a clean virtual environment. The driver never supplies import
# paths to this process. Each successful SDK receipt must match native bytes.
SDK_REPLAY = r"""
import json, sys, sysconfig
from pathlib import Path
import encabulator_proof as sdk
def check(ok, label):
    if not ok:
        raise ValueError(label)
site = Path(sysconfig.get_path("purelib")) / "encabulator_proof/__init__.py"
check(sys.prefix != sys.base_prefix and sys.flags.isolated and Path(sdk.__file__).resolve() == site.resolve(),
      "SDK import escaped isolated wheel")
client = sdk.ProofVerifier(sys.argv[1], expected_verifier_source_sha256=sys.argv[2],
                           expected_registry_sha256=sys.argv[3])
check(client.filter_policy() == Path("policy.json").read_bytes(), "wheel policy mismatch")
check(client.bounds_policy() == Path("bounds-policy.json").read_bytes(), "wheel interval policy mismatch")
items = json.loads(Path("requests.json").read_bytes())
# Retain a one-shot check and reuse a worker for the panel replays.
with client.batch() as worker:
    for index, (proof, goal, policy, wanted, receipt) in enumerate(items):
        verifier = client if index == 0 else worker
        result = verifier.verify(Path(proof).read_bytes(), goal=Path(goal).read_bytes(), policy=Path(policy).read_bytes())
        check(result.status.value == wanted, f"SDK failed {proof} / {goal} / {policy}")
        if receipt is None:
            check(result.receipt is None, "failed SDK request issued a receipt")
        else:
            check(result.receipt.canonical_bytes == Path(receipt).read_bytes(), "wheel receipt mismatch")
print(len(items))
"""


def discovered(work, compare, policy, default):
    """Freeze the targets before searching. Bind the tied case to the formal fixture."""
    discovery = ROOT / "companions/discovery"
    appendix = []
    cases = [(str(r), (r, t, -s, t), str(min(r, s)-t))
             for r, s, t in ((23, 31, 5), (37, 17, 7), (29, 29, 11))]
    # Slope -3 switches to +1 at a1 = 1/2. The other sign costs at least 9.
    cases.append(("multitie", (10, -3, -1, 2, -1, 2, -9, 0), "17/2"))
    for label, entries, value in cases:
        name = f"fresh-{label}"
        p = dict(kind="positiveRealHingeV1", rows=len(entries)//2, columns=2, signs=["-1", "1"],
                 rowMajor=list(map(str, entries)))
        target = dict(type="positiveRealFilterOptimum", problemSha256=sha(wire(p)), value=value)
        goal = store(work / (name + ".goal"), wire(target))
        source = store(work / (name + ".input"), wire(dict(p, dimension=2)))
        evidence = work / (name + ".strategy")
        proof = work / (name + ".packet")
        def invoke(script, *args):
            raw = subprocess.check_output([sys.executable, "-B", discovery / script, *args], cwd=work)
            return json.loads(raw)
        found = invoke("strategy_cli.py", source, "--policy", "research", "--write-evidence", evidence)
        require(found["status"] == "verified" and found["result"] == target, "fresh proposal")
        checked = invoke("strategy_check.py", source, evidence, "--export-filter", proof)
        require(checked["status"] == "accepted" and checked["result"] == target, "fresh replay")
        if label == "multitie":
            fixture = EXPECTED.parent / label
            require(proof.read_bytes() == (fixture / "proof.json").read_bytes()
                    and goal.read_bytes() == (fixture / "goal.json").read_bytes(), "formal input drift")
        result = compare(proof, goal, policy, "established")
        compare(proof, goal, default, "rejected")
        changed = store(work / (name + ".wrong"), wire({**target, "value": "0"}))
        compare(proof, changed, policy, "rejected")
        oracle = ROOT / "verification/check_proof_v1.py"
        for flags in ([], ["-O"]):
            result_bytes = subprocess.check_output([sys.executable, "-B", *flags, oracle,
                                                    "--allow-filter", proof, goal], cwd=work)
            require(result_bytes == goal.read_bytes(), "fresh Python replay")
        appendix.append(dict(goalSha256=result["goalSha256"], proofSha256=result["proofSha256"],
                             value=target["value"], work=result["work"]))
    return appendix


def run(cases, staging, work, consumer, panels=None):
    source, archive_hash = source_tree(staging, work)
    expected = json.loads(EXPECTED.read_bytes())
    require(set(expected) == {str(n) for n in range(4, 13)}, "frozen case inventory mismatch")
    for suffix in ("goal", "proof"):
        require({p.name for p in cases.glob(f"*.{suffix}.json")} == {f"{h}.{suffix}.json" for h in WORK},
                f"missing or extra {suffix} files")
    with ThreadPoolExecutor(max_workers=2) as pool:
        sdk = pool.submit(install_wheel, work / "wheel")
        native, wasm = build_verifiers(work, source)
        python, wheel_hash = sdk.result()
    launcher = source / "wasm.mjs"
    commands = ([native], ["node", "--disable-warning=ExperimentalWarning", launcher, wasm])
    source_pin = verifier_source_digest(source)
    artifacts = {name: packages.digest(path) for name, path in
                 (("native", native), ("wasi", wasm), ("launcher", launcher))}
    defaults = [subprocess.check_output([*cmd, "policy"], cwd=work) for cmd in commands]
    require(defaults[0] == defaults[1], "native and WASI default policies differ")
    base = json.loads(defaults[0])
    require(len(base["allowedRules"]) == 29 and "negativeGramCoordinate" in base["allowedRules"] and (set(RULES) | {panel_replay.BOUNDS}).isdisjoint(base["allowedRules"])
            and base["allowedAssumptions"] == [], "changed default admission policy")
    default = store(work / "default.json", defaults[0])
    selected = {**base, "allowedRules": RULES}
    policy = store(work / "policy.json", wire(selected))
    bounds = store(work / "bounds-policy.json", wire({**base, "allowedRules": [panel_replay.BOUNDS, RULES[1]]}))
    for cmd in commands:
        require(subprocess.check_output([*cmd, "optimum-policy"], cwd=work) == policy.read_bytes(),
                "unexpected optimum policy")
        require(subprocess.check_output([*cmd, "bounds-policy"], cwd=work) == bounds.read_bytes(),
                "unexpected interval policy")
    requests, records = [], []

    def compare(proof, goal, settings, wanted):
        outputs = []
        for cmd in commands:
            attempt = subprocess.run([*cmd, "verify", proof, goal, settings], cwd=work, capture_output=True,
                                     timeout=60, check=False)
            require(attempt.returncode == (0 if wanted == "established" else 1),
                    f"verification exit mismatch {proof.name} {attempt.stdout[:240]!r} {attempt.stderr[:240]!r}")
            outputs.append(attempt.stdout)
        require(outputs[0] == outputs[1], "native and WASI outputs differ")
        result = json.loads(outputs[0])
        require(result["status"] == wanted and wire(result) == outputs[0], f"unexpected {proof.name} result")
        receipt = None
        if wanted == "established":
            require(result["statement"] == json.loads(goal.read_bytes()) and result["usedAssumptions"] == []
                    and result["registrySha256"] == CLOSED_REGISTRY
                    and result["verifierSourceSha256"] == source_pin
                    and result["goalSha256"] == packages.digest(goal)
                    and result["proofSha256"] == packages.digest(proof)
                    and result["policySha256"] == packages.digest(settings), "incorrect receipt bindings")
            receipt = f"{proof.name}.{settings.name}.receipt"
            store(work / receipt, outputs[0])
        requests.append([proof.name, goal.name, settings.name, wanted, receipt])
        return result

    fresh = discovered(work, compare, policy, default)
    from replay_integration import install, last
    consumer = consumer or install(work)
    npm = last("node", consumer, "discovered", work)
    controls, panel_records, extra = panel_replay.exercise(work, consumer, compare, policy, bounds, default, panels)
    require(npm == dict(count=len(fresh), filters=fresh), "installed Node discovery replay disagrees")
    for n in range(4, 13):
        h = 1 << n
        proof = store(work / f"{h}.proof.json", (cases / f"{h}.proof.json").read_bytes())
        goal = store(work / f"{h}.goal.json", (cases / f"{h}.goal.json").read_bytes())
        target = expected[str(n)]["goal"]
        require(goal.read_bytes() == wire(target), f"independent target mismatch at {h}")
        result = compare(proof, goal, policy, "established")
        require(result["work"] == WORK[h], f"work accounting changed at {h}")
        records.append(dict(rows=h, work=result["work"], goalSha256=result["goalSha256"],
                            proofSha256=result["proofSha256"], receiptSha256=sha(wire(result))))
        compare(proof, goal, default, "rejected")
        changed = store(work / f"{h}.changed", wire({**target, "value": "0"}))
        compare(proof, changed, policy, "rejected")
        data = json.loads(proof.read_bytes())
        require(data["steps"][1]["witness"] == expected[str(n)]["witness"], f"witness mismatch at {h}")
        for j in (0, 1):
            bad = deepcopy(data)
            bad["steps"][1]["witness"]["lower"][j]["box"] = []
            compare(store(work / f"{h}.empty{j}", wire(bad)), goal, policy, "rejected")
        for limit, verdict in [(WORK[h], "established"), (WORK[h] - 1, "resource_limit")]:
            tighter = {**selected, "limits": {**selected["limits"], "maxWork": limit}}
            compare(proof, goal, store(work / f"{h}.limit{limit}", wire(tighter)), verdict)

    store(work / "requests.json", wire(requests))
    count = subprocess.check_output([python, "-I", "-B", "-c", SDK_REPLAY, native, source_pin, CLOSED_REGISTRY],
                                    cwd=work, text=True)
    require(int(count) == len(requests) == 7 * len(WORK) + 3 * len(fresh) + extra, "wheel replay missed a request")
    require(all(artifacts[k] == packages.digest(p) for k, p in
                (("native", native), ("wasi", wasm), ("launcher", launcher))), "artifacts changed during replay")
    panel = {}
    if panels:
        panel["panelReplay"] = panel_replay.bind_report(panels, panel_records)
        # Write only after all consumers agree. Replays can reuse an identical report.
        report = panels / "filter-consumers.json"
        try:
            with report.open("xb") as output:
                output.write(wire(panel_records))
        except FileExistsError:
            require(report.read_bytes() == wire(panel_records), "previous consumer report differs")
    total = 3 * len(records)
    return dict(format="encabulator-filter-delivery-v1", cases=len(records), backends=["native", "wasi", "wheel"],
                established=total, corruptionsRejected=2 * total, defaultRefusals=total, changedGoalsRejected=total,
                workLimitsChecked=total, policySha256=packages.digest(policy), registrySha256=CLOSED_REGISTRY,
                verifierSourceSha256=source_pin, nativeSha256=artifacts["native"], wasiSha256=artifacts["wasi"],
                launcherSha256=artifacts["launcher"], wheelSha256=wheel_hash, archiveSha256=archive_hash,
                receiptSha256=sha(wire(records)), records=records, discovered=fresh, intervalControls=controls,
                boundsPolicySha256=packages.digest(bounds), **panel)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--cases", required=True, type=Path)
    args.add_argument("--staging", type=Path)
    args.add_argument("--consumer", type=Path, help="already installed consumer.mjs for the integration driver")
    args.add_argument("--panels", type=Path, help="directory generated by filter_panels.py --out-dir")
    options = args.parse_args()
    with tempfile.TemporaryDirectory(prefix="encabulator-delivery-") as directory:
        report = run(options.cases.resolve(), options.staging and options.staging.resolve(), Path(directory),
                     options.consumer and options.consumer.resolve(), options.panels and options.panels.resolve())
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
