"""Install this checkout in a fresh environment and prepare local MCP client snippets."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import venv


def write_json(path, value):
    with path.open("x", encoding="utf-8") as out:
        json.dump(value, out, indent=2, ensure_ascii=False)
        out.write("\n")


def install(source, dest):
    if sys.version_info < (3, 11):
        raise SystemExit("Install Python 3.11 or later. Python 3.12 is recommended.")
    try:
        dest.mkdir(parents=True)
    except FileExistsError:
        raise SystemExit(f"{dest} already exists. Use --dest with a fresh directory.") from None
    env = dest / "venv"
    print(f"Creating a private environment in {env}", flush=True)
    venv.create(env, with_pip=True)
    python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    pip = [str(python), "-I", "-m", "pip", "--disable-pip-version-check"]
    subprocess.run([*pip, "install", "--only-binary=:all:", str(source)], check=True)
    subprocess.run([*pip, "check"], check=True)

    # Keep the environment's Python path, even if it is a symlink to the system Python.
    entry = {"command": str(python), "args": ["-IB", "-m", "encabulator_mcp"]}
    cli = [entry["command"], *entry["args"]]
    report = json.loads(subprocess.check_output([*cli, "--check"], cwd=dest))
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
    print("Merge one snippet into your client configuration.")
    for name in ("codex.toml", "copilot.json", "mcp.json", "vscode.json"):
        print(dest / name)
    print("Keep this folder in place. No client settings have been changed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=Path(".mcp-local"),
                        help="new directory for the environment and configuration snippets")
    parser.add_argument("--wheel", type=Path, help="install a trusted local wheel instead of the checkout")
    args = parser.parse_args()
    if args.wheel:
        source = args.wheel.resolve()
        if not source.is_file() or source.suffix != ".whl":
            parser.error("--wheel must identify an existing Encabulator wheel")
    else:
        source = Path(__file__).resolve().parents[2]
        if not (source / "pyproject.toml").is_file() or not (source / "companions/mcp").is_dir():
            parser.error("Use a complete source checkout or supply --wheel")
    install(source, args.dest.expanduser().absolute())


if __name__ == "__main__":
    main()
