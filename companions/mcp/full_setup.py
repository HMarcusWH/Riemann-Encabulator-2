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

RUST = "1.100.1"
PROGRAMS = {"NATIVE": "encabulator-mcp-native", "VERIFIER": "encabulator-proof-verifier",
            "ACCUMULATE": "accumulate", "SPARSE": "sparse", "REFERENCE": "reference"}
# Installed for people and scripts; the server itself never runs these.
COMMANDS = ("encabulator-linear", "encabulator-solver")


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
        raise SystemExit("Supply Rust 1.100.1 on PATH for this architecture")
    url = f"https://static.rust-lang.org/rustup/dist/{arch}-unknown-linux-gnu/rustup-init"
    with urlopen(url + ".sha256", timeout=60) as stream:
        fields = stream.read(1024).split()
        if not fields or len(fields[0]) != 64:
            raise SystemExit("Invalid Rust installer checksum")
        expected = fields[0].decode("ascii")
    with urlopen(url, timeout=180) as stream:
        data = stream.read(64 * 1024**2)
    if sha256(data).hexdigest() != expected:
        raise SystemExit("Rust installer checksum mismatch")
    init = work / "rustup-init"
    init.write_bytes(data)
    init.chmod(0o700)
    env.update(RUSTUP_HOME=str(work / "rustup"), CARGO_HOME=str(work / "cargo"),
               RUSTUP_INIT_SKIP_PATH_CHECK="yes", RUSTUP_TOOLCHAIN=RUST)
    for key in ("RUSTUP_DIST_SERVER", "RUSTUP_DIST_ROOT", "RUSTUP_UPDATE_ROOT"):
        env.pop(key, None)
    subprocess.run([init, "-y", "--no-modify-path", "--profile", "minimal",
                    "--default-toolchain", RUST], env=env, cwd=work, check=True)
    env["PATH"] = str(work / "cargo/bin") + os.pathsep + env.get("PATH", os.defpath)
    return env


def build_jobs():
    jobs = os.environ.get("CARGO_BUILD_JOBS", "2")
    if not (jobs.isascii() and jobs.isdecimal() and len(jobs) <= 3 and 1 <= int(jobs) <= 256):
        raise SystemExit("CARGO_BUILD_JOBS must be an integer from 1 to 256")
    return jobs


def build(root, dest):
    jobs = build_jobs()
    if not shutil.which("cc"):
        raise SystemExit("Install a C linker (cc) or use a tested Linux binary bundle.")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        env = rust_tools(work)

        def run(*cmd):
            try:
                subprocess.run(cmd, check=True, env=env, cwd=root)
            except KeyboardInterrupt:
                raise SystemExit(f"Build interrupted during {' '.join(map(str, cmd))}") from None
            except subprocess.CalledProcessError as exc:
                raise SystemExit(f"Build failed ({exc.returncode}) during {' '.join(map(str, cmd))}") from exc

        for module in ("companions/mcp/native", "companions/proof-verifier",
                       "research/accumulation/engine"):
            run("cargo", "build", "--release", "--jobs", jobs, "--locked",
                "--manifest-path", module + "/Cargo.toml")
        for exe in ("encabulator-mcp-native", "encabulator-proof-verifier", "accumulate", *COMMANDS):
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


def usable_node(exe):
    if not exe.is_absolute() or not exe.is_file() or not os.access(exe, os.X_OK):
        return False
    # Match the runtime's isolated environment. Version-manager shims can
    # work in a login shell but fail in a worker without HOME or its project.
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
    try:
        with tempfile.TemporaryDirectory() as work:
            version = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10,
                                     env=env, cwd=work, stdin=subprocess.DEVNULL)
        major = version.stdout.strip().split(".")[0]
        return (not version.returncode and major.startswith("v") and major[1:].isdigit()
                and int(major[1:]) >= 22)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def node(pip, venv):
    for part in os.get_exec_path():
        exe = Path(part) / "node"
        if usable_node(exe):
            # The worker searches this directory for the name 'node'. Resolving
            # an alternatives symlink may give a directory containing only 'node22'.
            return exe
    # Published PyPI SHA-256 values for the manylinux 2.28 x86-64 and ARM64 wheels.
    with tempfile.TemporaryDirectory() as work:
        pins = Path(work) / "node.txt"
        pins.write_text(
            "nodejs-wheel-binaries==24.19.0 "
            "--hash=sha256:4196a947bcc883f2003ab101762d729f3e99b5e86b75bd09151563403e2eceb8 "
            "--hash=sha256:4e029dadfae1295876063c96b236f673487e8c27379fe146c1e2250283520227\n",
            encoding="ascii")
        env = {k: v for k, v in os.environ.items() if k not in ("PIP_ROOT", "PIP_TARGET", "PIP_PREFIX")}
        subprocess.run([*pip, "install", "--no-user", "--no-deps", "--only-binary=:all:",
                        "--require-hashes", "-r", pins], env=env, check=True)
    for exe in venv.rglob("node"):
        if usable_node(exe):
            return exe
    raise SystemExit("The private Node runtime did not start. Install Node.js 22+ on PATH.")


def provision(root, dest, pip, bundle):
    binaries = dest / "bin"
    binaries.mkdir()
    if bundle:
        for name in (*PROGRAMS.values(), *COMMANDS):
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
