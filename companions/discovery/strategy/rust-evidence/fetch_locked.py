"""Verify and cache exact registry archives, then build with Cargo offline."""

import argparse
import concurrent.futures
import hashlib
import json
import re
import tomllib
import urllib.request
from pathlib import Path


REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"
MAX_ARCHIVE_BYTES = 16 * 1024 * 1024
NAMED_VERSION = re.compile(r"[a-zA-Z0-9._+-]+", re.ASCII)
HEX_DIGEST = re.compile(r"[0-9a-f]{64}", re.ASCII)


def audit_one(package, cache):
    name = package["name"]
    version = package["version"]
    checksum = package["checksum"]
    if not all(NAMED_VERSION.fullmatch(part) for part in (name, version)):
        raise ValueError(f"Unexpected package name or version: {name} {version}")
    if not HEX_DIGEST.fullmatch(checksum):
        raise ValueError(f"Invalid digest for {name} {version}")
    filename = f"{name}-{version}.crate"
    url = f"https://static.crates.io/crates/{name}/{filename}"
    destination = cache / filename
    was_cached = destination.is_file()
    if was_cached:
        with destination.open("rb") as stream:
            data = stream.read(MAX_ARCHIVE_BYTES + 1)
    else:
        with urllib.request.urlopen(url, timeout=30) as response:
            data = response.read(MAX_ARCHIVE_BYTES + 1)
    if len(data) > MAX_ARCHIVE_BYTES:
        raise ValueError(f"Archive exceeds cap: {filename}")
    actual = hashlib.sha256(data).hexdigest()
    if actual != checksum:
        raise ValueError(f"Cargo.lock checksum mismatch: {filename}")
    if not was_cached:
        with destination.open("xb") as stream:
            stream.write(data)
    return {
        "bytes": len(data),
        "name": name,
        "sha256": actual,
        "source": url,
        "version": version,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lock", type=Path)
    parser.add_argument("cargo_home", type=Path)
    args = parser.parse_args()
    registry = args.cargo_home / "registry"
    index = tuple((registry / "index").glob("index.crates.io-*"))
    if len(index) != 1 or not (index[0] / "config.json").is_file():
        parser.error("Choose an isolated Cargo home with one cached crates.io sparse index")
    cache = registry / "cache" / index[0].name
    cache.mkdir(parents=True, exist_ok=True)

    raw_lock = args.lock.read_bytes()
    lock = tomllib.loads(raw_lock.decode("utf-8"))
    packages = []
    for package in lock.get("package", []):
        source = package.get("source")
        if source is not None:
            if source != REGISTRY:
                parser.error(f"Unsupported package registry: {source}")
            packages.append(package)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        audit = list(pool.map(lambda package: audit_one(package, cache), packages))
    print(json.dumps({
        "lock_sha256": hashlib.sha256(raw_lock).hexdigest(),
        "registry": REGISTRY,
        "packages": audit,
    }, indent=2))


if __name__ == "__main__":
    main()
