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
CORE_ARCHIVE_INPUTS = ("Cargo.toml", "Cargo.lock", "README.md", "LICENSE", "NOTICE", "src",
                       "examples/rational_arithmetic.rs")


def blocks(path, language, heading=None):
    """Read the fenced examples in a named Markdown section, in document order."""
    pattern = r"^(`{3,})([^\s`]+)?[ \t]*\n(.*?)^\1[ \t]*$|^(#{1,6} [^\n]+)$"
    section = None
    examples = []
    for token in re.finditer(pattern, path.read_text(encoding="utf-8"), flags=re.MULTILINE | re.DOTALL):
        if token[4]:
            section = token[4]
        elif token[2] == language and (heading is None or section == heading):
            examples.append(token[3])
    if not examples:
        raise ValueError(f"{path}: no {language} examples in {heading or 'document'}")
    return "\n".join(examples)


def output(command, script, cwd):
    return subprocess.check_output(command, input=script, text=True, cwd=cwd).strip()


def shell(script, directory, cwd=ROOT, **environment):
    subprocess.run(
        ["bash", "-eu", "-o", "pipefail", "-s"], input=script, text=True, cwd=cwd,
        env={**os.environ, "TMPDIR": str(directory), **environment}, check=True,
    )


def core_dependency_examples(directory):
    examples = (
        ("historical", "## 1. Check out the candidate and build the core", "riemann-encabulator"),
        ("current", "### Current source checkout", "riemann-encabulator-2"),
    )
    commands = blocks(GUIDE, "sh", examples[0][1])
    pin = re.search(r"^CANDIDATE_COMMIT=\$\{CANDIDATE_COMMIT:-([0-9a-f]{40})\}$", commands, re.MULTILINE)
    if not pin:
        raise ValueError("the historical guide must name an exact candidate commit")
    for (label, heading, package), revision in zip(examples, (pin[1], "HEAD"), strict=True):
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
        app = work / "consumer"
        (app / "src").mkdir(parents=True)
        shutil.copyfile(checkout / "examples/rational_arithmetic.rs", app / "src/main.rs")
        (app / "Cargo.toml").write_text(
            '[package]\nname = "guide-consumer"\nversion = "0.0.0"\nedition = "2021"\n\n[dependencies]\n'
            + deps, encoding="utf-8",
        )
        command = ["cargo", "+1.85.1"]
        env = {**os.environ, "CARGO_TARGET_DIR": str(work / "target")}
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


def runtime_examples(directory):
    # The machine walkthrough asks the reader to save a request in the package.
    # Use a private copy so that replay also works in a read-only checkout.
    runtime = Path(shutil.copytree(RUNTIME, directory / "runtime"))
    node = ["node", "--input-type=module", "-"]
    for guide in sorted((runtime / "domains").glob("*.md")):
        if "```js\n" in guide.read_text(encoding="utf-8"):
            output(node, blocks(guide, "js"), guide.parent)
    for name, expected in (("ADMISSION.md", "established\nrejected"),
                           ("PROVIDERS.md", "established candidate")):
        if output(node, blocks(runtime / name, "js"), runtime) != expected:
            raise ValueError(f"{name}: example produced an unexpected verdict")
    machine = runtime / "MACHINE.md"
    plan = output(node, blocks(machine, "js"), runtime)
    command = ["node", "cli.mjs", "machine"]
    if json.loads(output(command, plan + "\n", runtime))["status"] != "established":
        raise ValueError("the documented machine request did not establish its goal")
    request = blocks(machine, "json")
    (runtime / "request.ndjson").write_text(request, encoding="utf-8")
    if json.loads(output(command, request, runtime))["status"] != "constructed":
        raise ValueError("the documented machine request did not construct a goal")
    shell(blocks(machine, "sh"), directory, runtime)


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


def installed_consumer(directory, delivery):
    # The packaging workflow supplies the artifacts described in section 3.
    # Execute the shell blocks in one environment to preserve their variables.
    sdk = blocks(ROOT / "companions/python-sdk/README.md", "python")
    script = "\n".join([
        blocks(GUIDE, "sh", "## 2. Construct and independently replay a proof"),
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
    mode.add_argument("--native-delivery", type=Path, help="directory with the staged binary and tested SDK wheel")
    mode.add_argument("--wasi", action="store_true", help="replay the native and WebAssembly README commands")
    mode.add_argument("--core", action="store_true", help="replay both core package dependency examples")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="encab-doc-examples-") as temp:
        directory = Path(temp)
        if args.core:
            core_dependency_examples(directory)
        else:
            verifier_examples(directory, include_wasi=args.wasi)
        if args.native_delivery:
            runtime_examples(directory)
            installed_consumer(directory, args.native_delivery.resolve())
