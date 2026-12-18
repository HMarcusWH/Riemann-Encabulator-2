"""Pack the tested Linux executables with the exact source archive for installation."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[3]
    install, output = (Path(arg).resolve() for arg in sys.argv[1:])
    output.mkdir()
    shutil.copyfile(root / "companions/mcp/install.py", output / "install.py")
    shutil.copytree(install / "bin", output / "bin")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    subprocess.run(["git", "archive", "--format=zip", "--prefix=source/", "-o",
                    output / "source.zip", revision], cwd=root, check=True)
    records = {p.relative_to(output).as_posix(): sha256(p.read_bytes()).hexdigest()
               for p in sorted(output.rglob("*")) if p.is_file()}
    manifest = {"machine": platform.machine(), "revision": revision, "sha256": records}
    (output / "bundle.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
