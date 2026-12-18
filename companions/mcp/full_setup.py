"""Private full runtime for Linux. Only run at installation, never from an MCP call."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen

RUST = "1.85.1"
PROGRAMS = {"NATIVE": "encabulator-mcp-native", "VERIFIER": "encabulator-proof-verifier",
            "ACCUMULATE": "accumulate", "SPARSE": "sparse", "REFERENCE": "reference"}


def rust_tools(work):
    env = dict(os.environ)
    env["CARGO_TARGET_DIR"] = str(work / "target")
    env["RUSTUP_TOOLCHAIN"] = RUST
    # A rustup proxy can download a missing toolchain even for --version.
    env["RUSTUP_AUTO_INSTALL"] = "0"

    def present(exe):
        if not shutil.which(exe):
            return False
        try:
            result = subprocess.run([exe, "--version"], env=env, cwd=work, text=True,
                                    capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            return False
        return not result.returncode and result.stdout.split()[:2] == [exe, RUST]

    if all(present(exe) for exe in ("rustc", "cargo")):
        return env
    # Keep toolchain downloads out of the user's rustup and shell configuration.
    arch = platform.machine()
    if arch not in {"x86_64", "aarch64"}:
        raise SystemExit("Supply Rust 1.85.1 on PATH for this architecture")
    url = f"https://static.rust-lang.org/rustup/dist/{arch}-unknown-linux-gnu/rustup-init"
    with urlopen(url + ".sha256", timeout=60) as stream:
        expected = stream.read(1024).split()[0].decode("ascii")
    with urlopen(url, timeout=180) as stream:
        data = stream.read(64 * 1024**2)
    if sha256(data).hexdigest() != expected:
        raise SystemExit("Rust installer checksum mismatch")
    init = work / "rustup-init"
    init.write_bytes(data)
    init.chmod(0o700)
    env.update(RUSTUP_HOME=str(work / "rustup"), CARGO_HOME=str(work / "cargo"),
               RUSTUP_INIT_SKIP_PATH_CHECK="yes", RUSTUP_TOOLCHAIN=RUST)
    subprocess.run([init, "-y", "--no-modify-path", "--profile", "minimal",
                    "--default-toolchain", RUST], env=env, check=True)
    env["PATH"] = str(work / "cargo/bin") + os.pathsep + env["PATH"]
    return env


def build(root, dest):
    if not shutil.which("cc"):
        raise SystemExit("Install a C linker (cc) or use a tested Linux binary bundle.")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        env = rust_tools(work)

        def run(*cmd):
            subprocess.run(cmd, check=True, env=env, cwd=root)

        for module in ("companions/mcp/native", "companions/proof-verifier",
                       "research/accumulation/engine"):
            run("cargo", "build", "--release", "--jobs", "2", "--locked",
                "--manifest-path", module + "/Cargo.toml")
        for exe in ("encabulator-mcp-native", "encabulator-proof-verifier", "accumulate"):
            shutil.copy2(work / "target/release" / exe, dest / exe)

        def compile_pair(module, lib, entry, binary, *flags):
            output = work / ("lib" + module + ".rlib")
            run("rustc", "--edition=2021", "--crate-name", module, "--crate-type=lib",
                lib, "-o", output)
            run("rustc", "--edition=2021", entry, "--extern", f"{module}={output}",
                "-Cstrip=symbols", *flags, "-o", dest / binary)

        compile_pair("theorems", "companions/theorems/src/lib.rs",
                     "research/recurrence-benchmarks/controls/sparse.rs", "sparse")
        entries = json.loads((root / "verification/module_contracts.json").read_bytes())["contracts"]
        paths = {r["rust_test_path"] for row in entries for r in row["reference_cases"]}
        harness = work / "harness.rs"
        harness.write_text("".join(
            f'#[path={json.dumps(str(root / p), ensure_ascii=False)}] mod {Path(p).stem};\n'
            for p in sorted(paths)), encoding="utf-8")
        compile_pair("riemann_encabulator", "src/lib.rs", harness, "reference", "--test")


def node(pip, venv):
    for part in os.get_exec_path():
        exe = Path(part) / "node"
        if exe.is_absolute() and exe.is_file() and os.access(exe, os.X_OK):
            version = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10)
            major = version.stdout.strip().split(".")[0]
            if not version.returncode and major.startswith("v") and major[1:].isdigit() and int(major[1:]) >= 22:
                return exe.resolve()
    subprocess.run([*pip, "install", "--only-binary=:all:", "nodejs-wheel-binaries==24.19.0"], check=True)
    return next(p for p in venv.rglob("node") if p.is_file() and os.access(p, os.X_OK))


def provision(root, dest, pip, bundle):
    binaries = dest / "bin"
    binaries.mkdir()
    if bundle:
        for name in PROGRAMS.values():
            shutil.copyfile(bundle / "bin" / name, binaries / name)
            (binaries / name).chmod(0o755)
    else:
        build(root, binaries)
    values = {"ENCABULATOR_" + key: str(binaries / name) for key, name in PROGRAMS.items()}
    values["ENCABULATOR_SOURCE"] = str(root)
    values["node"] = str(node(pip, dest / "venv"))
    values["ENCABULATOR_LEAN"] = subprocess.check_output(
        [sys.executable, "-IB", root / "companions/mcp/formal_setup.py", dest / "lean"],
        encoding="utf-8").strip()
    return values
