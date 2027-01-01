"""Rebuild the installed Linux tools in a second root and check every byte."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import full_setup
import install


def compare(first, second):
    names = sorted((*full_setup.PROGRAMS.values(), *full_setup.COMMANDS))
    if len(set(names)) != 7:
        raise ValueError("unexpected program inventory")
    hashes = {}
    for name in names:
        a, b = (first / name).read_bytes(), (second / name).read_bytes()
        if not a or a != b:
            raise ValueError(f"{name} differs between independent builds")
        hashes[name] = sha256(a).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installation", type=Path)
    args = parser.parse_args()
    base = args.installation.resolve(strict=True)
    os.environ["ENCABULATOR_REPRODUCIBLE"] = "1"
    with tempfile.TemporaryDirectory(prefix="second build ") as tmp:
        root = Path(tmp) / "independent checkout"
        install.snapshot(base / "source", root, None)
        dest = Path(tmp) / "bin"
        dest.mkdir()
        full_setup.build(root, dest)
        hashes = compare(base / "bin", dest)
    print(json.dumps({"rust": full_setup.RUST, "target": full_setup.RELEASE_TARGET,
                      "sha256": hashes}, sort_keys=True))


if __name__ == "__main__":
    main()
