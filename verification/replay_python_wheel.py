"""Prepare pinned build tools and replay the installed SDK wheel with the staged native verifier."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import venv
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "companions/python-sdk"
SDK_TEST = ROOT / "verification/check_python_proof_sdk.py"
# SHA-256 identities of the universal wheels published by PyPI.
TOOLS = {
    "pip-25.0.1-py3-none-any.whl": "c46efd13b6aa8279f33f2864459c8ce587ea6a1a59ee20de055868d8f7688f7f",
    "setuptools-80.9.0-py3-none-any.whl": "062d34222ad13e0cc312a4c02d73f059e86a4acbfbdea8f8f76b28c99f306922",
    "wheel-0.45.1-py3-none-any.whl": "708e7481cc80179af0e556bbf0cc00b8444c7321e2700b8d8580231d13017248",
}
MODULES = ["__init__.py", "_client.py", "_wire.py", "manifest.py", "solver.py", "source_interval.py"]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_tools(directory):
    result = []
    for name, expected in TOOLS.items():
        path = directory / name
        if digest(path) != expected:
            raise ValueError(f"Python build tool digest mismatch: {name}")
        result.append(path.resolve())
    return result


def prepare(directory):
    directory.mkdir(parents=True, exist_ok=True)
    requirements = [f"{name.split('-')[0]}=={name.split('-')[1]}" for name in TOOLS]
    subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated", "download",
                    "--dest", directory, "--only-binary=:all:", "--no-deps", *requirements], check=True)
    checked_tools(directory)


def environment(path, interpreter=None):
    if interpreter:
        subprocess.run([interpreter, "-I", "-m", "venv", path], check=True)
    else:
        venv.EnvBuilder(with_pip=True).create(path)
    return path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def pip(python, cwd, *args):
    subprocess.run([python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", *args],
                   cwd=cwd, env={**os.environ, "SOURCE_DATE_EPOCH": "315532800"}, check=True)


def build(python, source, output, hook):
    subprocess.run([python, "-I", "-c",
                    "from setuptools import build_meta; import sys; getattr(build_meta, sys.argv[1])(sys.argv[2])",
                    hook, output], cwd=source, env={**os.environ, "SOURCE_DATE_EPOCH": "315532800"}, check=True)


def check_archives(sdist, wheel, stem):
    source_files = {f"src/encabulator_proof/{name}": (PACKAGE / "src/encabulator_proof" / name).read_bytes()
                    for name in MODULES}
    licenses = {name: (ROOT / name).read_bytes() for name in ["LICENSE", "NOTICE"]}
    with tarfile.open(sdist, "r:gz") as archive:
        members = archive.getmembers()
        names = {m.name for m in members}
        if len(names) != len(members) or any(not (m.isfile() or m.isdir()) for m in members):
            raise ValueError("unexpected member type or duplicate in source distribution")
        for name, contents in {**source_files, **licenses}.items():
            member = archive.extractfile(f"{stem}/{name}")
            if member is None or member.read() != contents:
                raise ValueError(f"source distribution differs from repository: {name}")
    prefix = stem + ".dist-info/"
    expected = {name.removeprefix("src/"): contents for name, contents in source_files.items()}
    expected.update({prefix + "licenses/" + name: contents for name, contents in licenses.items()})
    metadata = {prefix + name for name in ["METADATA", "WHEEL", "RECORD", "top_level.txt"]}
    with zipfile.ZipFile(wheel) as archive:
        if sorted(archive.namelist()) != sorted(set(expected) | metadata):
            raise ValueError("SDK wheel member inventory differs from the selected modules, notices and metadata")
        for name, contents in expected.items():
            if archive.read(name) != contents:
                raise ValueError(f"SDK wheel differs from repository: {name}")
    return expected


def build_archives(work, output, tools, stem):
    source = work / "sdk"
    shutil.copytree(PACKAGE, source, ignore=shutil.ignore_patterns(
        "__pycache__", "*.egg-info", "build", "dist", ".venv"))
    builder = environment(work / "builder")
    pip(builder, work, "install", "--no-index", "--no-deps", *tools)
    source_dist = work / "source-dist"
    source_dist.mkdir()
    build(builder, source, source_dist, "build_sdist")
    sdist = source_dist / (stem + ".tar.gz")
    with tarfile.open(sdist, "r:gz") as archive:
        archive.extractall(work / "unpacked", filter="data")
    build(builder, work / "unpacked" / stem, output, "build_wheel")
    [wheel] = output.glob("*.whl")
    if wheel.name != stem + "-py3-none-any.whl":
        raise ValueError(f"unexpected SDK wheel identity: {wheel.name}")
    return sdist, wheel


def prepare_consumer(work, label, interpreter, pip_tool):
    consumer = environment(work / label, interpreter)
    version = subprocess.check_output(
        [consumer, "-I", "-c", "import platform; print(platform.python_version())"], cwd=work, text=True
    ).strip()
    if label == "minimum" and not version.startswith("3.10."):
        raise ValueError(f"expected a Python 3.10 minimum-version consumer, got {version}")
    pip(consumer, work, "install", "--no-index", "--no-deps", pip_tool)
    return consumer, version


def replay(wheelhouse, binary, verifier_source, output, minimum_python=None):
    tools = checked_tools(wheelhouse)
    binary = binary.resolve(strict=True)
    verifier_source = verifier_source.resolve(strict=True)
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    project = tomllib.loads((PACKAGE / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    with tempfile.TemporaryDirectory(prefix="encab-sdk-wheel-") as directory:
        work = Path(directory)
        stem = project["name"].replace("-", "_") + "-" + project["version"]
        consumers = [("consumer", None)]
        if minimum_python:
            consumers.append(("minimum", minimum_python))
        with ThreadPoolExecutor(max_workers=1 + len(consumers)) as pool:
            archives = pool.submit(build_archives, work, output, tools, stem)
            environments = [pool.submit(prepare_consumer, work, label, interpreter, tools[0])
                            for label, interpreter in consumers]
            sdist, wheel = archives.result()
            expected = check_archives(sdist, wheel, stem)
            prepared = [job.result() for job in environments]
        versions = []
        for consumer, version in prepared:
            pip(consumer, work, "install", "--no-index", "--no-deps", wheel)
            installed = Path(subprocess.check_output(
                [consumer, "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"], cwd=work, text=True
            ).strip())
            for name, contents in expected.items():
                if (installed / name).read_bytes() != contents:
                    raise ValueError(f"installed SDK differs from repository: {name}")
            command = [consumer, "-I", "-B", SDK_TEST, "--installed"]
            subprocess.run([*command, "--unit"], cwd=work, check=True)
            subprocess.run([*command, binary, verifier_source], cwd=work, check=True)
            versions.append(version)
        sdist = Path(shutil.copyfile(sdist, output / sdist.name))
    report = {
        "format": "encabulator-installed-sdk-wheel-v1",
        "candidateCommit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "host": platform.platform(), "buildPython": sys.version, "consumerPythons": versions, "buildToolsSha256": TOOLS,
        "wheel": wheel.name, "wheelSha256": digest(wheel), "wheelBytes": wheel.stat().st_size,
        "sdist": sdist.name, "sdistSha256": digest(sdist), "sdistBytes": sdist.stat().st_size,
        "nativeVerifierSha256": digest(binary), "checkedFilesSha256":
            {name: hashlib.sha256(contents).hexdigest() for name, contents in sorted(expected.items())},
        "checks": ["installed-site-packages", "unit-suite", "native-established", "native-rejected",
                   "native-invalid-input", "native-resource-limit", "native-unsupported",
                   "spectral-conditional", "closed-sequent-established", "unauthorized-antecedent-rejected",
                   "wrong-consequent-rejected", "filter-standalone-opt-in", "filter-default-denied",
                   "filter-wrong-goal-rejected", "old-source-rejected", "old-registry-rejected",
                   "separate-closed-and-conditional-pins"],
    }
    (output / "replay.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare").add_argument("--wheelhouse", type=Path, required=True)
    check = sub.add_parser("replay")
    for arg in ["wheelhouse", "binary", "verifier-source", "out"]:
        check.add_argument("--" + arg, type=Path, required=True)
    check.add_argument("--minimum-python", type=Path, help="also replay in a Python 3.10 consumer")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.wheelhouse)
    else:
        replay(args.wheelhouse, args.binary, args.verifier_source, args.out, args.minimum_python)
