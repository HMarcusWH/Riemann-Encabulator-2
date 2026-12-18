"""Install this checkout in a fresh environment and prepare local MCP client snippets."""
import argparse
from hashlib import sha256
import importlib.util
import json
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
        for f in source.infolist():
            parts = f.filename.split("/")[1:]
            if not parts or f.is_dir():
                continue
            if any(not p or p in (".", "..") or "\\" in p or ":" in p for p in parts):
                raise SystemExit("Unsafe source path")
            target = root.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(f) as reader, target.open("xb") as writer:
                shutil.copyfileobj(reader, writer)


def snapshot(source, root, bundle, revision=None):
    if bundle:
        records = json.loads((bundle / "bundle.json").read_bytes())
        if records["machine"] != platform.machine():
            raise SystemExit("Wrong architecture for this bundle. Use --full from source.")
        expected = {"install.py", "source.zip", "bin/encabulator-mcp-native",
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
            if entry.is_symlink() or entry.resolve() == root.parent.resolve():
                skipped.add(name)
        return skipped

    root.mkdir()
    for part in ("companions", "docs", "profiles", "qa", "research", "src", "tests", "verification",
                 "examples"):
        shutil.copytree(source / part, root / part, ignore=ignore)
    for part in ("pyproject.toml", "README.md", "LICENSE", "NOTICE", "Cargo.toml",
                 "Cargo.lock", "rust-toolchain.toml", "CRATE.md"):
        shutil.copyfile(source / part, root / part)


def install(source, dest, full=False, bundle=None, codex=False, revision=None):
    if sys.version_info < (3, 11):
        raise SystemExit("Install Python 3.11 or later. Python 3.12 is recommended.")
    try:
        dest.mkdir(parents=True)
    except FileExistsError:
        raise SystemExit(f"{dest} already exists. Use --dest with a fresh directory.") from None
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
    subprocess.run([*pip, "install", "--only-binary=:all:", spec], check=True)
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
    write_json(dest / "self-test.json", report)
    write_json(dest / "mcp.json", {"mcpServers": {"encabulator": entry}})
    stdio = {"type": "stdio", **entry}
    write_json(dest / "copilot.json", {"mcpServers": {"encabulator": stdio}})
    write_json(dest / "vscode.json", {"servers": {"encabulator": stdio}})
    with (dest / "codex.toml").open("x", encoding="utf-8") as out:
        out.write("[mcp_servers.encabulator]\n")
        for key, value in entry.items():
            out.write(key + " = " + json.dumps(value, ensure_ascii=False) + "\n")

    print(f"{report['tools']} tools listed. {len(report['passed'])} self-tests passed.")
    if codex:
        subprocess.run(["codex", "mcp", "add", "encabulator", "--", *cli], check=True)
        print("Registered encabulator in Codex. Restart the client and keep this folder in place.")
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
    if args.codex:
        if not shutil.which("codex"):
            parser.error("--codex requires Codex CLI on PATH")
        servers = json.loads(subprocess.check_output(["codex", "mcp", "list", "--json"]))
        if any(server.get("name") == "encabulator" for server in servers):
            parser.error("encabulator is already registered. Omit --codex and review the new snippet.")
    install(source, args.dest.expanduser().resolve(), full,
            args.bundle.expanduser().resolve() if args.bundle else None, args.codex, args.revision)


if __name__ == "__main__":
    main()
