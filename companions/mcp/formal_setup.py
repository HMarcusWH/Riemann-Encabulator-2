"""Find the exact research Lean release, or provision it under the private install."""
import argparse
from hashlib import sha256
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.request import urlopen
import zipfile


VERSION = "4.35.0"
COMMIT = "eb6cafb7290e8bd5f2937522d8d804f58f02bafc"
# Official leanprover/lean4 release asset SHA-256 digests, v4.35.0.
DIGESTS = {
    "darwin": "67002270b63c6cb12d6024fd00a38aa1e5fc9dc9b6c91cd3bd6f5aa34ed333ef",
    "darwin_aarch64": "55132a570e3dfc6203626944b262793c0f0f6a8230c0d09344a06ac992fac4a9",
    "linux": "c8531faaa4a93d5a4dae0c742cbc1bd42a2993594d02f93a9d629ebf299fb2c8",
    "linux_aarch64": "ffdfdbe00c975e3f31880fcb636135f6bec806d569583dcb280f5a68b6873e05",
    "windows": "5fc033e93e1a7bc59c5ebf311103d2c9cd18d4b3eddda4ffa3414e8adb0ef79e",
}
EXE = "lean.exe" if os.name == "nt" else "lean"


def target(system, machine):
    suffix = {"arm64": "_aarch64", "aarch64": "_aarch64", "x86_64": "", "amd64": ""}
    name = system.lower() + suffix.get(machine.lower(), "-unsupported")
    if name not in DIGESTS:
        raise ValueError(f"No official Lean ZIP for {system}/{machine}. Supply ENCABULATOR_LEAN.")
    return name


def _installed(program):
    # Resolve any toolchain manager shim to the actual compiler for offline workers.
    if not program.is_absolute() or not program.is_file():
        return None
    try:
        # Calling an elan proxy could install its default toolchain globally.
        manager = program.with_name("elan.exe" if os.name == "nt" else "elan")
        if program.resolve().name == manager.name or (manager.is_file() and manager.samefile(program)):
            return None
        with tempfile.TemporaryDirectory() as work:
            def query(exe, flag):
                return subprocess.check_output([exe, flag], cwd=work, timeout=15, encoding="utf-8",
                                               stderr=subprocess.DEVNULL).strip()
            compiler = Path(query(program, "--print-prefix")) / "bin" / EXE
            if compiler.is_absolute() and compiler.is_file():
                version = query(compiler, "--version")
                if version.startswith(f"Lean (version {VERSION}, ") and version.endswith(
                        f", commit {COMMIT}, Release)"):
                    return compiler.resolve()
    except (OSError, UnicodeError, subprocess.SubprocessError):
        pass
    return None


def _download(archive, name, digest):
    url = f"https://github.com/leanprover/lean4/releases/download/v{VERSION}/{name}.zip"
    print(f"Downloading {name}.zip (about 900 MB)", file=sys.stderr, flush=True)
    checksum = sha256()
    size = 0
    with urlopen(url, timeout=120) as stream, archive.open("xb") as file:
        while chunk := stream.read(1024 * 1024):
            size += len(chunk)
            if size > 1_000_000_000:
                raise ValueError("Lean download exceeded its release size bound")
            checksum.update(chunk)
            file.write(chunk)
    if checksum.hexdigest() != digest:
        raise ValueError("Lean ZIP failed SHA-256 verification")


def _extract(archive, dest, name):
    """Stream only the compiler and runtime. Materialize library aliases as files."""
    root = dest / name
    root.mkdir()
    with zipfile.ZipFile(archive) as release:
        for info in release.infolist():
            parts = PurePosixPath(info.filename).parts
            if (not parts or parts[0] != name or ".." in parts or "\\" in info.filename
                    or ":" in info.filename):
                raise ValueError("Unexpected Lean ZIP path")
            if info.is_dir() or len(parts) < 3 or parts[1] not in ("bin", "lib"):
                continue
            if parts[1] == "bin" and parts[2] != EXE and not parts[2].lower().endswith(".dll"):
                continue
            if info.filename.endswith((".a", ".o", ".ilean")):
                continue
            out = dest.joinpath(*parts)
            out.parent.mkdir(parents=True, exist_ok=True)
            # Some release ZIPs preserve sibling soname symlinks. Never create
            # links on the host or follow a destination outside the same directory.
            visited = set()
            while stat.S_ISLNK(info.external_attr >> 16):
                if info.filename in visited or info.file_size > 1024:
                    raise ValueError("Invalid Lean library alias")
                visited.add(info.filename)
                alias = release.read(info).decode()
                if not alias or any(c in alias for c in "/\\:") or alias in (".", ".."):
                    raise ValueError("Unexpected Lean library alias")
                info = release.getinfo("/".join((*parts[:-1], alias)))
            with release.open(info) as src, out.open("xb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
    program = root / "bin" / EXE
    program.chmod(0o755)
    return program


def provision(dest):
    configured = os.environ.get("ENCABULATOR_LEAN")
    if configured:
        compiler = _installed(Path(configured))
        if not compiler:
            raise ValueError(f"Set ENCABULATOR_LEAN to the official Lean {VERSION} compiler")
        return compiler
    for part in os.get_exec_path():
        if Path(part).is_absolute() and (compiler := _installed(Path(part) / EXE)):
            return compiler
    home = Path(os.environ.get("ELAN_HOME", Path.home() / ".elan"))
    if compiler := _installed(home / "toolchains" / f"leanprover--lean4---v{VERSION}" / "bin" / EXE):
        return compiler

    key = target(platform.system(), platform.machine())
    name = f"lean-{VERSION}-{key}"
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as work:
        archive = Path(work) / (name + ".zip")
        _download(archive, name, DIGESTS[key])
        program = _extract(archive, dest, name)
    compiler = _installed(program)
    if compiler is None:
        raise ValueError("The verified Lean compiler could not run on this host")
    return compiler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    try:
        print(provision(parser.parse_args().destination.resolve()))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"Lean setup failed: {exc}") from exc
