"""Replay the consumer documentation with the repository's Node, Rust, and wheel builds."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import tomllib


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "companions/proof-runtime"
VERIFIER = ROOT / "companions/proof-verifier"
GUIDE = ROOT / "docs/END_TO_END.md"
CORE_SECTION = "## 1. Check out the release and build the core"
PROOF_SECTION = "## 2. Construct and independently replay a proof"
REHEARSAL_SECTION = "## Appendix. Reproduce the December 3 rehearsal"
REHEARSAL_COMMIT = "cce9526816dc9e84fabfca98d345925a9939372e"
NODE = ["node", "--input-type=module", "-"]
BASH = ["bash", "-eu", "-o", "pipefail", "-s"]
CORE_ARCHIVE_INPUTS = ("Cargo.toml", "Cargo.lock", "README.md", "LICENSE", "NOTICE", "src",
                       "examples/rational_arithmetic.rs")


def examples(path, language, heading=None):
    """Yield the opening line number and source of each matching fenced example."""
    pattern = r"^(`{3,})([^\s`]+)?[ \t]*\n(.*?)^\1[ \t]*$|^(#{1,6} [^\n]+)$"
    section = None
    text = path.read_text(encoding="utf-8")
    for token in re.finditer(pattern, text, flags=re.MULTILINE | re.DOTALL):
        if token[4]:
            section = token[4]
        elif token[2] == language and (heading is None or section == heading):
            yield text.count("\n", 0, token.start()) + 1, token[3]


def blocks(path, language, heading=None):
    """Keep shell variables and other shared state across fences in a section."""
    scripts = [script for _, script in examples(path, language, heading)]
    if not scripts:
        raise ValueError(f"{path}: no {language} examples in {heading or 'document'}")
    return "\n".join(scripts)


def output(command, script, cwd, label, **environment):
    try:
        return subprocess.check_output(
            command, input=script, encoding="utf-8", cwd=cwd, stderr=subprocess.PIPE,
            env={**os.environ, **environment},
        ).strip()
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"{label} failed in {cwd} (exit {error.returncode})\n{error.stderr}") from error
    except OSError as error:
        raise RuntimeError(f"{label} could not run {command[0]} in {cwd}: {error}") from error


def shell(script, directory, cwd=ROOT, **environment):
    subprocess.run(
        BASH, input=script, encoding="utf-8", cwd=cwd,
        env={**os.environ, "TMPDIR": str(directory), **environment}, check=True,
    )


def core_build(guide):
    """Validate acquisition offline. Only the second fence runs in the archived checkout."""
    setup, build = (script for _, script in examples(guide, "sh", CORE_SECTION))
    if (re.findall(r"^git .*", setup, re.MULTILINE) != [
            "git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git",
            "git rev-parse HEAD 'HEAD^{tree}'"]
            or "cd Riemann-Encabulator-2" not in setup.splitlines()
            or "rustup toolchain install 1.100.1 --profile minimal" not in setup.splitlines()):
        raise ValueError("current checkout must acquire main, record its identity and install Rust")
    commands = [line.split() for line in build.splitlines() if line.startswith("cargo ")]
    if ([args[:3] for args in commands] != [["cargo", "+1.100.1", "build"], ["cargo", "+1.100.1", "run"]]
            or any(not {"--offline", "--locked"}.issubset(args) for args in commands)):
        raise ValueError("current core needs a locked offline build and example")
    historical = blocks(guide, "sh", REHEARSAL_SECTION)
    if (re.findall(r"^CANDIDATE_COMMIT=(.*)$", historical, re.MULTILINE) != [REHEARSAL_COMMIT]
            or 'git checkout --detach "$CANDIDATE_COMMIT"' not in historical.splitlines()):
        raise ValueError("the historical checkout must select the December 3 rehearsal commit")
    return build


def core_dependency_examples(directory):
    build = core_build(GUIDE)
    for label, heading, package, revision in (
        ("current", "### Current source checkout", "riemann-encabulator-2", "HEAD"),
        ("historical", REHEARSAL_SECTION, "riemann-encabulator", REHEARSAL_COMMIT),
    ):
        work = directory / label
        checkout = work / "Riemann-Encabulator-2"
        checkout.mkdir(parents=True)
        snapshot = work / "checkout.tar"
        subprocess.run(["git", "archive", "--format=tar", "--output", snapshot, revision,
                        *CORE_ARCHIVE_INPUTS], cwd=ROOT, check=True)
        with tarfile.open(snapshot) as archive:
            archive.extractall(checkout, filter="data")
        deps = blocks(GUIDE, "toml", heading)
        source_manifest = tomllib.loads((checkout / "Cargo.toml").read_text(encoding="utf-8"))
        version = source_manifest["package"]["version"]
        source_lock = tomllib.loads((checkout / "Cargo.lock").read_text(encoding="utf-8"))
        if (tomllib.loads(deps) != {package: {"path": "../Riemann-Encabulator-2", "version": "=" + version}}
                or source_manifest["package"]["name"] != package
                or source_lock["package"] != [{"name": package, "version": version}]):
            raise ValueError(f"{label} guide does not select the locked source package")
        target = str(work / "target")
        if label == "current":
            result = output(BASH, build, checkout, "current core walkthrough", CARGO_TARGET_DIR=target)
            if result != "1/2 + 1/3 = 5/6":
                raise ValueError(f"current core walkthrough returned {result!r}")
        app = work / "consumer"
        (app / "src").mkdir(parents=True)
        shutil.copyfile(checkout / "examples/rational_arithmetic.rs", app / "src/main.rs")
        (app / "Cargo.toml").write_text(
            '[package]\nname = "guide-consumer"\nversion = "0.0.0"\nedition = "2021"\n\n[dependencies]\n'
            + deps, encoding="utf-8",
        )
        command = ["cargo", "+1.100.1"]
        env = {**os.environ, "CARGO_TARGET_DIR": target}
        subprocess.run([*command, "generate-lockfile", "--offline"], cwd=app, env=env, check=True)
        lock = app / "Cargo.lock"
        lock_bytes = lock.read_bytes()
        locked = tomllib.loads(lock_bytes.decode("utf-8"))["package"]
        if {"name": package, "version": version} not in locked:
            raise ValueError(f"{label} external consumer locked the wrong package")
        result = subprocess.check_output(
            [*command, "run", "--offline", "--locked"], cwd=app, env=env, text=True,
        )
        if result.strip() != "1/2 + 1/3 = 5/6" or lock.read_bytes() != lock_bytes:
            raise ValueError(f"{label} external consumer output or lockfile changed")


def packed_runtime(directory):
    """Use exactly the npm payload in a temporary consumer, without fetching or running scripts."""
    npm = shutil.which("npm")
    if npm is None:
        raise RuntimeError("Proof runtime example replay requires Node.js 22 with npm")
    subprocess.run([npm, "pack", "--offline", "--ignore-scripts", "--silent",
                    "--pack-destination", directory], cwd=RUNTIME, check=True)
    archive, = directory.glob("*.tgz")
    with tarfile.open(archive, "r:gz") as package:
        package.extractall(directory, filter="data")
    runtime = directory / "node_modules/@riemann-encabulator/proof-runtime"
    runtime.parent.mkdir(parents=True)
    (directory / "package").rename(runtime)
    return runtime


def domain_guide(guide, runtime, consumer):
    # A relative import can work in the source package yet fail for an installed caller.
    relative = Path("domains") / guide.name
    scripts = list(examples(guide, "js"))
    if not scripts:
        return False
    packed = runtime / relative
    if not packed.is_file() or packed.read_bytes() != guide.read_bytes():
        raise ValueError(f"{relative} missing or changed in npm package")
    for number, (line, script) in enumerate(scripts, 1):
        label = f"{relative}:{line} JS example {number}"
        source = output(NODE, script, guide.parent.parent, f"{label} (checkout)")
        installed = output(NODE, script, consumer, f"{label} (installed)")
        if source != installed:
            raise ValueError(f"{label} checkout and installed output differ")
    return True


def check_response(label, response, expected):
    try:
        actual = json.loads(response)
    except json.JSONDecodeError as error:
        raise ValueError(f"{label} returned invalid JSON: {error}") from error
    if not isinstance(actual, dict) or actual.get("status") != expected:
        raise ValueError(f"{label} expected {expected}, got {response[:200]}")


def runtime_examples(directory):
    # The machine walkthrough writes a request file. Keep the checkout read-only.
    runtime = packed_runtime(directory)
    guides = [guide for guide in sorted((RUNTIME / "domains").glob("*.md"))
              if domain_guide(guide, runtime, directory)]
    if not guides:
        raise ValueError("No JavaScript domain examples were replayed")
    print(f"Checked {len(guides)} domain guides from checkout and installed package", flush=True)
    for name, expected in (("ADMISSION.md", "established\nrejected"),
                           ("PROVIDERS.md", "established candidate")):
        actual = output(NODE, blocks(runtime / name, "js"), runtime, f"{name} JS example")
        if actual != expected:
            raise ValueError(f"{name} JS example expected {expected!r}, got {actual!r}")
    machine = runtime / "MACHINE.md"
    plan = output(NODE, blocks(machine, "js"), runtime, "MACHINE.md JS example")
    request = blocks(machine, "json")
    command = ["node", "cli.mjs", "machine"]
    for label, payload, expected in (("MACHINE.md plan", plan + "\n", "established"),
                                     ("MACHINE.md build-goal", request, "constructed")):
        check_response(label, output(command, payload, runtime, label), expected)
    (runtime / "request.ndjson").write_text(request, encoding="utf-8")
    output(BASH, blocks(machine, "sh"), runtime, "MACHINE.md shell example", TMPDIR=str(directory))
    squares = runtime / "domains/square-proposal.md"
    label = "domains/square-proposal.md shell example"
    result = output(BASH, blocks(squares, "sh"), runtime, label, TMPDIR=str(directory))
    try:
        goal = json.loads(result)
    except json.JSONDecodeError as error:
        raise ValueError(f"{label} returned invalid JSON: {error}") from error
    if goal != {"type": "polynomialNonnegative", "coefficients": ["1", "0", "-1", "0", "1"]}:
        raise ValueError(f"{label} proved a different polynomial")


def verifier_examples(directory, include_wasi):
    readme = VERIFIER / "README.md"
    sections = [
        blocks(readme, "sh", "## Build from source and replay the example"),
        blocks(readme, "sh", "### Inspect a portable proof"),
        blocks(VERIFIER / "CONDITIONAL.md", "sh"),
    ]
    if include_wasi:
        sections.append(blocks(readme, "sh", "## Replay through WebAssembly"))
    shell("\n".join(sections), directory)
    if include_wasi:
        # Use the guide's own policy, proof and receipt, independent of README shell variables.
        shell("\n".join([blocks(GUIDE, "sh", PROOF_SECTION),
                         blocks(GUIDE, "sh", "### Replay the same proof through WASI")]), directory)


def analytical_example(directory):
    script = blocks(GUIDE, "sh", "### Check an analytical result")
    shell(script, directory, work=str(directory))
    report = json.loads((directory / "comb-result.json").read_bytes())
    result, = report["results"]
    if (report["status"] != "established" or result["kind"] != "signed-comb"
            or result["feasible"] is not False or result["degree_bound"] != 30 or result["required_roots"] != 33):
        raise ValueError("expected an established signed-comb obstruction with 33 roots and degree at most 30")


def installed_consumer(directory, delivery):
    # The packaging workflow supplies the artifacts described in section 3.
    # Execute the shell blocks in one environment to preserve their variables.
    sdk = blocks(ROOT / "companions/python-sdk/README.md", "python")
    script = "\n".join([
        blocks(GUIDE, "sh", PROOF_SECTION),
        blocks(GUIDE, "sh", "### Install and verify the delivered wheel"),
        '"$consumer" -I - <<\'DOCUMENTED_SDK\'',
        sdk,
        'if outcome.status is not VerificationStatus.CONDITIONAL or receipt.used_antecedent_indices != (0, 1):',
        '    raise ValueError("the SDK example did not establish its conditional sequent")',
        "DOCUMENTED_SDK",
    ])
    shell(script, directory, delivery=str(delivery))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--runtime", action="store_true", help="check the Node examples before building Rust")
    mode.add_argument("--native-delivery", type=Path, metavar="DIRECTORY",
                      help="replay the staged binary, installed SDK wheel and signed-comb walkthrough")
    mode.add_argument("--wasi", action="store_true", help="replay native and WASI examples in the README and guide")
    mode.add_argument("--core", action="store_true", help="replay the current core build and both path dependencies")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="encab-doc-examples-") as temp:
        directory = Path(temp)
        if args.runtime or args.native_delivery:
            runtime_examples(directory)
        if args.core:
            core_dependency_examples(directory)
        elif not args.runtime:
            verifier_examples(directory, include_wasi=args.wasi)
            if args.native_delivery:
                installed_consumer(directory, args.native_delivery.resolve())
                analytical_example(directory)
