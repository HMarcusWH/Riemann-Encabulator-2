"""Derive active release paths from the Rust package, never from the newest file on disk."""
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def release_label(version):
    match = re.fullmatch(r"2\.0\.0-alpha\.([1-9][0-9]*)", version)
    if not match:
        raise ValueError(f"unsupported release version {version!r}")
    return "alpha" + match[1]


VERSION = tomllib.loads((ROOT / "Cargo.toml").read_text(encoding="utf-8"))["package"]["version"]
LABEL = release_label(VERSION)
MANIFEST = f"verification/release-packages-{LABEL}.json"
DRY_RUN = f"{LABEL}-dry-run.json"
DRY_FORMAT = f"encabulator-{LABEL}-dry-run-v1"
AUDIT_FORMAT = f"encabulator-{LABEL}-local-audit-v1"
