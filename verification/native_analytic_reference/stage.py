"""Prepare the locked Arb probe as an external consumer of this checkout."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil


HERE = Path(__file__).resolve().parent


def stage(destination):
    profile = HERE.parents[1] / "profiles" / "validated-real"
    if not (profile / "Cargo.toml").is_file():
        raise ValueError(f"Missing validated-real profile at {profile}")
    marker = "@VALIDATED_REAL_PATH@"
    template = (HERE / "Cargo.toml.in").read_text(encoding="utf-8")
    if template.count(marker) != 1:
        raise ValueError("Probe manifest requires one profile path")
    manifest = template.replace(marker, json.dumps(profile.as_posix(), ensure_ascii=False))
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "Cargo.toml").write_text(manifest, encoding="utf-8", newline="\n")
    shutil.copyfile(HERE / "Cargo.lock", destination / "Cargo.lock")
    # The probe is generated outside every publishable package. Match the
    # reviewed compiler-identity template before making it executable by Cargo.
    build = (HERE / "build.rs.in").read_bytes().replace(b"\r\n", b"\n")
    if sha256(build).hexdigest() != "7f52f80200b0f1c3312a1d00faab18fb4fc698247dc811906e6489173946cdbe":
        raise ValueError("Unreviewed compiler identity template")
    (destination / "build.rs").write_bytes(build)
    (destination / "src").mkdir()
    shutil.copyfile(HERE / "src/main.rs", destination / "src/main.rs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    stage(parser.parse_args().destination)
