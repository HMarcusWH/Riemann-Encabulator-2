"""Install this checkout in a fresh environment and prepare local MCP client snippets."""
import argparse
from hashlib import sha256
import importlib.util
import json
import os
import platform
import re
import shutil
import tempfile
from urllib.request import urlopen
import zipfile
from pathlib import Path
import subprocess
import sys
import venv


def write_json(path, value):
    with path.open("x", encoding="utf-8") as out:
        json.dump(value, out, indent=2, ensure_ascii=False)
        out.write("\n")


MAIN = "https://codeload.github.com/HMarcusWH/Riemann-Encabulator-2/zip/refs/heads/main"


def extract(archive, root):
    root.mkdir()
    with zipfile.ZipFile(archive) as source:
        if sum(f.file_size for f in source.infolist()) > 256 * 1024**2:
            raise SystemExit("Unexpected source archive size")
        prefix = None
        for f in source.infolist():
            parts = f.filename.removesuffix("/").split("/")
            if any(not p or p in (".", "..") or "\\" in p or ":" in p for p in parts):
                raise SystemExit("Unsafe source path")
            if prefix is None:
                prefix = parts[0]
            if prefix != parts[0] or (len(parts) < 2 and not f.is_dir()):
                raise SystemExit("Expected a single top-level source folder")
            if f.is_dir():
                continue
            target = root.joinpath(*parts[1:])
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(f) as reader, target.open("xb") as writer:
                shutil.copyfileobj(reader, writer)


def snapshot(source, root, bundle, revision=None):
    if bundle:
        records = json.loads((bundle / "bundle.json").read_bytes())
        if (not isinstance(records, dict) or not isinstance(records.get("machine"), str)
                or not isinstance(records.get("sha256"), dict)):
            raise SystemExit("Invalid bundle manifest. Extract the complete Linux bundle.")
        if records["machine"] != platform.machine():
            raise SystemExit("Wrong architecture for this bundle. Use --full from source.")
        expected = {"install.py", "source.zip", "bin/encabulator-mcp-native", "bin/encabulator-linear",
                    "bin/encabulator-proof-verifier", "bin/reference", "bin/sparse", "bin/accumulate"}
        if set(records["sha256"]) != expected:
            raise SystemExit("Unexpected or missing bundle checksum entries")
        for item, digest in records["sha256"].items():
            path = bundle / item
            if (not path.resolve().is_relative_to(bundle) or not path.is_file()
                    or sha256(path.read_bytes()).hexdigest() != digest):
                raise SystemExit(f"Bundle checksum mismatch for {item}")
        extract(bundle / "source.zip", root)
        return
    if source is None:
        if revision is not None and not re.fullmatch("[a-f0-9]{40}", revision):
            raise SystemExit("Invalid source revision")
        url = MAIN if not revision else MAIN.removesuffix("refs/heads/main") + revision
        print(f"Downloading public source at {revision or 'main'}", flush=True)
        with tempfile.TemporaryFile() as archive, urlopen(url, timeout=120) as stream:
            while chunk := stream.read(1024**2):
                archive.write(chunk)
                if archive.tell() > 128 * 1024**2:
                    raise SystemExit("Unexpected source download size")
            extract(archive, root)
        return

    # Limit the private copy to engine source and fixtures. Skip build products,
    # other environments, repository credentials and symlinks.
    def ignore(base, names):
        skipped = set(shutil.ignore_patterns(".git", ".venv", "target", "node_modules",
                                            ".mcp-local", "__pycache__", "*.pyc")(base, names))
        for name in names:
            entry = Path(base) / name
            if (entry.is_symlink() or entry == root.parent or
                    (entry.is_dir() and (entry / "pyvenv.cfg").is_file())):
                skipped.add(name)
        return skipped

    root.mkdir()
    for part in ("companions", "docs", "profiles", "qa", "research", "src", "tests", "verification",
                 "examples"):
        shutil.copytree(source / part, root / part, ignore=ignore)
    for part in ("pyproject.toml", "README.md", "LICENSE", "NOTICE", "Cargo.toml",
                 "Cargo.lock", "rust-toolchain.toml", "CRATE.md"):
        shutil.copyfile(source / part, root / part)


def prepare(source, dest, full, bundle, revision):
    if full:
        root = dest / "source"
        snapshot(source, root, bundle, revision)
        source = root
    env = dest / "venv"
    print(f"Creating a private environment in {env}", flush=True)
    venv.create(env, with_pip=True)
    python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    pip = [str(python), "-I", "-m", "pip", "--disable-pip-version-check"]
    spec = str(source) + ("[full]" if full else "")
    pip_env = {k: v for k, v in os.environ.items() if k not in ("PIP_ROOT", "PIP_TARGET", "PIP_PREFIX")}
    subprocess.run([*pip, "install", "--no-user", "--only-binary=:all:", spec],
                   env=pip_env, check=True)
    if full:
        loader = importlib.util.spec_from_file_location("full_setup", root / "companions/mcp/full_setup.py")
        module = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(module)
        write_json(env / "encabulator.json", module.provision(root, dest, pip, bundle))
    subprocess.run([*pip, "check"], check=True)

    # Keep the environment's Python path, even if it is a symlink to the system Python.
    entry = {"command": str(python), "args": ["-IB", "-m", "encabulator_mcp"]}
    cli = [entry["command"], *entry["args"]]
    print("Checking every tool" if full else "Checking the base server", flush=True)
    report = json.loads(subprocess.check_output([*cli, "--check-full" if full else "--check"], cwd=dest))
    if full and (report.get("ready") is not True or report.get("unavailable") != {}
                 or not report.get("passed") or len(set(report["passed"])) != report.get("tools")):
        raise SystemExit("Full self-test did not confirm every backend and tool.")
    write_json(dest / "self-test.json", report)
    write_json(dest / "mcp.json", {"mcpServers": {"encabulator": entry}})
    stdio = {"type": "stdio", **entry}
    write_json(dest / "copilot.json", {"mcpServers": {"encabulator": stdio}})
    write_json(dest / "vscode.json", {"servers": {"encabulator": stdio}})
    with (dest / "codex.toml").open("x", encoding="utf-8") as out:
        out.write("[mcp_servers.encabulator]\n")
        for key, value in entry.items():
            out.write(key + " = " + json.dumps(value, ensure_ascii=False) + "\n")
        if full:
            out.write("tool_timeout_sec = 480\n")

    print(f"{report['tools']} tools listed. {len(report['passed'])} self-tests passed.", flush=True)
    return cli


def codex_available(cli):
    servers = json.loads(subprocess.check_output([cli, "mcp", "list", "--json"], timeout=30))
    if not isinstance(servers, list) or not all(isinstance(s, dict) and "name" in s for s in servers):
        raise SystemExit("Cannot check Codex registrations. Review the generated snippet manually.")
    if any(s["name"] == "encabulator" for s in servers):
        raise SystemExit("encabulator is already registered. Omit --codex and review the new snippet.")


def cleanup_failed(dest, fd):
    # Never recursively remove a path supplied on the command line. On POSIX
    # anchor removal to the fresh directory, even if its name was replaced.
    if fd is None:
        return False
    dirs = {"venv", "source", "lean", "bin"}
    files = {"mcp.json", "copilot.json", "vscode.json", "codex.toml", "self-test.json"}
    try:
        created = os.fstat(fd)
        entries = set(os.listdir(fd))
        if not os.path.samestat(created, dest.lstat()) or entries - dirs - files:
            return False
        for name in dirs & entries:
            shutil.rmtree(name, dir_fd=fd)
        for name in files & entries:
            os.unlink(name, dir_fd=fd)
        if not os.path.samestat(created, dest.lstat()):
            return False
        dest.rmdir()
        return True
    except OSError:
        return False


def install(source, dest, full=False, bundle=None, codex=False, revision=None):
    if sys.version_info < (3, 11):
        raise SystemExit("Install Python 3.11 or later. Python 3.12 is recommended.")
    if codex:
        command = shutil.which("codex")
        if not command:
            raise SystemExit("--codex requires Codex CLI on PATH")
        codex_available(command)
    try:
        dest.mkdir(mode=0o700, parents=True)
    except FileExistsError:
        raise SystemExit(f"{dest} already exists. Use --dest with a fresh directory.") from None
    fd = None
    if shutil.rmtree.avoids_symlink_attacks and hasattr(os, "O_NOFOLLOW"):
        fd = os.open(dest, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        cli = prepare(source, dest, full, bundle, revision)
    except BaseException:
        if not cleanup_failed(dest, fd):
            print(f"Review incomplete installation in {dest}. Retry with a fresh --dest.", file=sys.stderr)
        raise
    finally:
        if fd is not None:
            os.close(fd)
    if codex:
        # A long install gives other sessions time to change the registration.
        # Retain the tested environment and snippets even if the client refuses.
        try:
            codex_available(command)
            subprocess.run([command, "mcp", "add", "encabulator", "--", *cli], check=True)
        except (OSError, ValueError, subprocess.SubprocessError, SystemExit) as exc:
            raise SystemExit(f"Installation succeeded. Codex registration failed. "
                             f"Check codex mcp list and review {dest / 'codex.toml'}. {exc}") from exc
        print("Registered encabulator in Codex. Restart the client and keep this folder in place.")
        if full:
            print("For long research calls set tool_timeout_sec = 480 under "
                  f"[mcp_servers.encabulator] as shown in {dest / 'codex.toml'}.")
        return
    print("Merge one snippet into your client configuration.")
    for name in ("codex.toml", "copilot.json", "mcp.json", "vscode.json"):
        print(dest / name)
    print("Keep this folder in place. No client settings have been changed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=Path(".mcp-local"),
                        help="new directory for the environment and configuration snippets")
    parser.add_argument("--wheel", type=Path, help="install a trusted local wheel instead of the checkout")
    parser.add_argument("--full", action="store_true", help="install every engine on Linux or WSL2")
    parser.add_argument("--from-main", action="store_true", help="download the public main archive for --full")
    parser.add_argument("--revision", help="pin the remote download to a reviewed 40-digit Git commit")
    parser.add_argument("--bundle", type=Path, help="trusted full Linux bundle directory with source and binaries")
    parser.add_argument("--codex", action="store_true", help="also register the server in Codex CLI")
    args = parser.parse_args()
    full = args.full or bool(args.bundle)
    if args.revision is not None and (not args.from_main or not re.fullmatch("[a-f0-9]{40}", args.revision)):
        parser.error("--revision requires --from-main and a full lowercase commit SHA")
    if args.from_main and (not args.full or args.bundle):
        parser.error("--from-main requires --full and cannot be used with --bundle")
    if full and args.wheel:
        parser.error("--wheel only applies to the base installation")
    if full and (not sys.platform.startswith("linux") or sys.version_info[:2] not in
                 ((3, 11), (3, 12), (3, 13))):
        parser.error("Use Linux or WSL2 with Python 3.11–3.13 for the full installer, or omit --full for base.")
    if args.from_main or args.bundle:
        source = None
    elif args.wheel:
        source = args.wheel.resolve()
        if not source.is_file() or source.suffix != ".whl":
            parser.error("--wheel must identify an existing Encabulator wheel")
    else:
        source = Path(__file__).resolve().parents[2]
        if not (source / "pyproject.toml").is_file() or not (source / "companions/mcp").is_dir():
            parser.error("Use a complete source checkout or supply --wheel")
    destination = args.dest.expanduser().absolute()
    install(source, destination.parent.resolve() / destination.name, full,
            args.bundle.expanduser().resolve() if args.bundle else None, args.codex, args.revision)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"Installation failed: {exc}") from exc
