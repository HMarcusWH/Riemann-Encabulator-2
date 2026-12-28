"""Small host-only source/package policy. Requires Python 3.12+ and Cargo.

This is an inventory and execution guard, not a compiler proof of allocation,
API completeness, mathematics or release qualification.
"""
import argparse
import hashlib
import tarfile
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from urllib.parse import unquote, urlsplit

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_docs as documentation
from production_scope import CORE_PACKAGE, LEGACY_PACKAGE, check_package_identity

ROOT = Path(__file__).resolve().parents[1]
LEGACY_VERSION = "1.0.0-rc.1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def command(*args, cwd=ROOT, env=None):
    if args[:2] == ("cargo", "+1.100.1"):
        environment = os.environ if env is None else env
        path = environment.get("PATH", os.defpath)
        if not shutil.which("rustup", path=path):
            # Direct binary distributions lack rustup's +toolchain syntax.
            # Verify all three tools before omitting it. Never retry a failed build.
            from production_qualification import HOSTS, validate_rustc
            tools = {name: shutil.which(name, path=path) for name in ("cargo", "rustc", "rustdoc")}
            require(all(tools.values()), "standalone Cargo requires cargo, rustc and rustdoc on PATH")
            for name in ("cargo", "rustdoc"):
                banner = command(tools[name], "--version", cwd=cwd, env=env)
                require(banner.split()[:2] == [name, "1.100.1"], f"expected {name} 1.100.1")
            validate_rustc(command(tools["rustc"], "-vV", cwd=cwd, env=env), HOSTS[sys.platform])
            env = dict(environment, RUSTC=tools["rustc"], RUSTDOC=tools["rustdoc"])
            args = (tools["cargo"], *args[2:])
    p = subprocess.run(args, cwd=cwd, env=env, check=False, capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise ValueError(f"{args[0]} {args[1]} failed: {p.stderr}")
    return p.stdout


def inventory(root=ROOT):
    paths = command("git", "ls-files", "-z", cwd=root).split("\0")
    return {p for p in paths if p}


def empty_dependencies(obj, location="Cargo.toml"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.endswith("dependencies"):
                require(isinstance(v, dict) and not v, f"external dependency declaration: {location}.{k}")
            empty_dependencies(v, location + "." + k)
    elif isinstance(obj, list):
        for v in obj:
            empty_dependencies(v, location)


def check_source_inventory(root, files, expected_paths):
    """Check all tracked manifests separately from the reviewed core archive."""
    manifests = {p for p in files if p.endswith("Cargo.toml")}
    if expected_paths is None:
        documentation.package_paths(root, files)
        require(manifests == {"Cargo.toml"}, "not a single manifest")
    else:
        require(set(expected_paths) <= files, "reviewed package contains untracked paths")
        allowed = {
            "Cargo.toml",
            "companions/analytic-core/Cargo.toml",
            "companions/discovery/rust/Cargo.toml",
            "companions/theorems/Cargo.toml",
            "companions/accumulation/Cargo.toml",
            "companions/discovery/native/Cargo.toml",
            "companions/proof-verifier/Cargo.toml",
            "companions/mcp/native/Cargo.toml",
            "companions/solver/Cargo.toml",
            "companions/boardman/Cargo.toml",
            "profiles/arbitrary-precision/Cargo.toml",
            "profiles/exact-complex/Cargo.toml",
            "profiles/finite-combinatorics/Cargo.toml",
            "profiles/integer-lattice/Cargo.toml",
            "profiles/multivariate/Cargo.toml",
            "profiles/validated-real/Cargo.toml",
            # Standalone experiments are checked into Git but never shipped in the core.
            "research/accumulation/engine/Cargo.toml",
            "research/accumulation/native/profiles/arbitrary-precision/Cargo.toml",
            "research/accumulation/rep/core/Cargo.toml",
            "research/autonomous/core/Cargo.toml",
            "research/autonomous/implicit/Cargo.toml",
            "research/autonomous/wide/Cargo.toml",
            "research/theorems/engine/Cargo.toml",
            "research/theorems/native/profiles/arbitrary-precision/Cargo.toml",
        }
        require("Cargo.toml" in manifests, "missing root Cargo.toml")
        solver = "companions/solver/Cargo.toml"
        if solver in manifests:
            manifest = tomllib.loads((root / solver).read_text(encoding="utf-8"))
            pkg = manifest["package"]
            require(pkg.get("publish") is False and pkg["name"] == "riemann-encabulator-2-solver"
                    and "build" not in pkg and "workspace" not in manifest,
                    "expected an unpublished solver library without build scripts")
        boardman = "companions/boardman/Cargo.toml"
        if boardman in manifests:
            bm = tomllib.loads((root / boardman).read_text(encoding="utf-8"))
            require(bm["package"]["name"] == "enc-boardman" and "build" not in bm["package"]
                    and "workspace" not in bm and all("path" not in spec for spec in bm["dependencies"].values()
                                                       if isinstance(spec, dict)),
                    "expected standalone Boardman companion without a build script or path dependencies")
        unexpected = sorted(manifests - allowed)
        require(not unexpected, f"unexpected companion manifest: {', '.join(unexpected)}")
        require(not any(p.startswith(("profiles/", "companions/", "research/")) for p in expected_paths),
                "companion or research files in the core package")
    scripts = {p for p in files if Path(p).name == "build.rs"}
    # Only the standalone, unpublished MCP executable compiles cookbook programs.
    # Pin its generator. Root and release packages still admit no build scripts.
    companion = "companions/mcp/native/Cargo.toml"
    generator = "companions/mcp/native/build.rs"
    if expected_paths is not None and companion in manifests and generator in scripts:
        package = tomllib.loads((root / companion).read_text(encoding="utf-8"))["package"]
        require(package.get("publish") is False and package["name"] == "encabulator-mcp-native",
                "expected a private MCP executable")
        digest = hashlib.sha256((root / generator).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        require(digest == "02a36b6a5d2fc8bd51ccbc53d88a69ebc3f22b944db25f58fd125cc8e01bad5e",
                "unreviewed MCP cookbook generator")
        scripts.remove(generator)
    require(not scripts, "unexpected build.rs")


def source_policy(root=ROOT, version=LEGACY_VERSION, *, expected_paths=None, env=None):
    files = inventory(root)
    check_source_inventory(root, files, expected_paths)
    m = tomllib.loads((root / "Cargo.toml").read_text(encoding="utf-8"))
    empty_dependencies(m)
    require("workspace" not in m and "patch" not in m and "replace" not in m, "unexpected Cargo workspace/override")
    pkg = m["package"]
    check_package_identity(m, successor=expected_paths is not None)
    require(pkg["version"] == version and pkg["license"] == "Apache-2.0", "package version or license changed")
    require(pkg.get("rust-version") == "1.85", "MSRV changed")
    require(pkg.get("build", False) is False and m.get("lib", {}).get("proc-macro", False) is False, "build script or proc macro")
    require(not m.get("features", {}), "unexpected feature configuration; review explicitly")
    require("exclude" not in pkg, "unexpected Cargo package excludes")
    lock = tomllib.loads((root / "Cargo.lock").read_text(encoding="utf-8"))
    require(lock.get("package") == [{"name": pkg["name"], "version": pkg["version"]}], "lockfile contains other package/source/dependency")
    metadata = json.loads(command("cargo", "+1.100.1", "metadata", "--offline", "--locked", "--all-features",
                                  "--format-version", "1", cwd=root, env=env))
    packages = metadata["packages"]
    require(len(packages) == 1 and not packages[0]["dependencies"] and packages[0]["source"] is None, "external resolved package")
    require(len(metadata["workspace_members"]) == 1 and len(metadata["resolve"]["nodes"]) == 1 and not metadata["resolve"]["nodes"][0]["deps"], "resolved dependency graph not empty")
    require(all(not ({"custom-build", "proc-macro"} & set(t["kind"])) for t in packages[0]["targets"]), "unexpected Cargo target")
    lib = (root / "src/lib.rs").read_text(encoding="utf-8")
    require("#![no_std]" in lib and "#![forbid(unsafe_code)]" in lib, "core crate attributes missing")
    # A conservative review aid, not a parser or allocation proof. Bare-metal compilation
    # and the authored resource review are separate mandatory checks.
    for path in sorted(p for p in files if p.startswith("src/") and p.endswith(".rs")):
        content = (root / path).read_text(encoding="utf-8")
        require(not re.search(r"\b(?:extern\s+crate\s+(?:std|alloc)|(?:std|alloc)::|global_allocator)\b", content), "core host/allocator reference: " + path)
    print(f"POLICY_OK: {pkg['name']} {version}; dependency-free core; source and registry policy checked")


def links():
    from check_markdown_links import mask_display_math

    files = inventory()
    count = 0
    for p in sorted(f for f in files if f.endswith(".md") and f != "docs/BUILD_PLAN.md"):
        # The preserved design document has prospective file paths and its own pinned bibliography.
        text = (ROOT / p).read_text(encoding="utf-8")
        text = re.sub(r"```[\s\S]*?```", "", text)
        text = mask_display_math(text)
        for raw in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", text):
            u = urlsplit(raw.strip())
            if u.scheme or u.netloc or not u.path:
                continue
            destination = (ROOT / p).parent / unquote(u.path)
            require(destination.resolve().is_relative_to(ROOT), f"link escapes repository: {p} -> {raw}")
            rel = destination.resolve().relative_to(ROOT).as_posix()
            require(rel in files or any(f.startswith(rel + "/") for f in files), f"missing local link: {p} -> {raw}")
            count += 1
    print(f"LINKS_OK: {count} local inline links; preserved design-plan prospective paths excluded")


def stage_package(dst, env=None, *, root=ROOT, version=LEGACY_VERSION, expected_paths=None, recipe_loader=None):
    """Build and inspect the actual local Cargo archive without publication."""
    if expected_paths is None:
        expected = documentation.package_paths(root, inventory(root))
        docs = documentation.CONSUMER_DOCS
        recipe_loader = documentation.recipes
    else:
        expected = set(expected_paths)
        docs = {p for p in expected if p in {"README.md", "CRATE.md", "CHANGELOG.md"}
                or p.startswith("docs/") and p.endswith(".md")}
        require(recipe_loader is not None, "reviewed recipes required for package verification")
    build_env = dict(os.environ if env is None else env)
    for name in ("REKG_READ_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "CARGO_REGISTRY_TOKEN"):
        build_env.pop(name, None)
    build_env.update(CARGO_NET_OFFLINE="true", CARGO_TERM_COLOR="never")
    require(dst.is_dir() and not dst.is_symlink() and not any(dst.iterdir()), "package staging directory not empty")
    with tempfile.TemporaryDirectory(prefix="encabulator-crate-") as directory:
        target_dir = Path(directory).resolve()
        build_env["CARGO_TARGET_DIR"] = str(target_dir)
        listed = command("cargo", "+1.100.1", "package", "--list", "--offline", "--locked", cwd=root,
                         env=build_env).splitlines()
        # Cargo's human-readable listing uses native Windows separators.
        # Canonicalize at ingress only; tar members remain strict POSIX paths.
        listed = set(documentation.check_package_list(listed, expected, windows_listing=os.name == "nt"))
        if expected_paths is not None:
            require(".cargo_vcs_info.json" in listed, "missing package candidate identity")
        # Inspect the local Cargo archive before compiling its extracted contents.
        command("cargo", "+1.100.1", "package", "--offline", "--locked", "--no-verify", cwd=root, env=build_env)
        package_name = CORE_PACKAGE if expected_paths is not None else LEGACY_PACKAGE
        name = f"{package_name}-{version}"
        archive = target_dir / "package" / (name + ".crate")
        require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size <= 16 * 1024 * 1024,
                "missing or oversized local Cargo archive")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        size = archive.stat().st_size
        seen = set()
        directories = set()
        total = 0
        with tarfile.open(archive, mode="r:gz") as tar:
            for member in tar:
                path = documentation.archive_member_path(member.name, name, directory=member.isdir())
                if member.isdir():
                    require(path not in directories and path not in seen and
                            (not path or any(p.startswith(path + "/") for p in listed)),
                            "unexpected or duplicate archive directory")
                    directories.add(path)
                    continue
                require(member.isfile() and path in listed and path not in seen and path not in directories
                        and 0 <= member.size <= 16 * 1024 * 1024, "unexpected, duplicate or unsafe archive entry")
                total += member.size
                require(total <= 32 * 1024 * 1024, "oversized package contents")
                seen.add(path)
                f = tar.extractfile(member)
                require(f is not None, "missing archive file data")
                raw = f.read(member.size + 1)
                require(len(raw) == member.size, "archive length mismatch")
                if path == "Cargo.toml.orig":
                    require(raw == (root / "Cargo.toml").read_bytes(), "original manifest bytes changed")
                elif path == "Cargo.toml":
                    manifest = tomllib.loads(raw.decode("utf-8"))
                    empty_dependencies(manifest)
                    pkg = manifest["package"]
                    check_package_identity(manifest, successor=expected_paths is not None, normalized=True)
                    require(pkg["version"] == version and pkg["license"] == "Apache-2.0"
                            and pkg["rust-version"] == "1.85", "normalized archive manifest policy")
                elif path == "Cargo.lock":
                    require(tomllib.loads(raw.decode("utf-8")) == tomllib.loads((root / path).read_text(encoding="utf-8")),
                            "archive lockfile differs semantically")
                elif path == ".cargo_vcs_info.json":
                    info = json.loads(raw)
                    require(info["git"]["sha1"] == command("git", "--no-replace-objects", "rev-parse", "HEAD", cwd=root).strip()
                            and not info["git"].get("dirty", False) and info["path_in_vcs"] == "",
                            "archive VCS identity mismatch")
                else:
                    source = documentation.regular(root, path)
                    require(raw == source.read_bytes(), "archive payload changed: " + path)
                destination = dst / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(raw)
        require(seen == set(listed), "archive/list inventory mismatch")
    documentation.check_links(dst, expected, docs=docs)
    require(recipe_loader(dst) == recipe_loader(root), "packaged recipe bytes changed")
    print(f"PACKAGE_ARCHIVE_OK: {len(expected)} intended tracked paths; {len(seen)} archive files; {size} bytes; sha256={digest}")
    return {"paths": sorted(expected), "archive_paths": sorted(seen), "sha256": digest, "size_bytes": size}


def package(current=None):
    if current is None:
        source_policy()
        documentation.validate()
        options = {}
    else:
        from run_production_preview import recipes
        version, paths = current
        source_policy(version=version, expected_paths=paths)
        documentation.validate_successor(version, paths)
        options = dict(version=version, expected_paths=paths, recipe_loader=recipes)
    with tempfile.TemporaryDirectory(prefix="encabulator-package-") as d:
        dst = Path(d)
        record = stage_package(dst, **options)
        env = dict(os.environ, CARGO_TARGET_DIR=str(dst / "target"), CARGO_NET_OFFLINE="true")
        command("cargo", "+1.100.1", "check", "--lib", "--offline", "--locked", cwd=dst, env=env)
        command("cargo", "+1.100.1", "check", "--all-targets", "--offline", "--locked", cwd=dst, env=env)
        command("cargo", "+1.100.1", "test", "--doc", "--offline", "--locked", cwd=dst, env=env)
    print(f"PACKAGE_STAGE_OK: {len(record['archive_paths'])} listed paths; inspected local archive; clean staged targets/doctests; no publication")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["source", "links", "package"])
    args = parser.parse_args()
    try:
        current = documentation.successor_package()
        if current is None:
            {"source": source_policy, "links": links, "package": package}[args.command]()
        elif args.command == "source":
            source_policy(version=current[0], expected_paths=current[1])
        elif args.command == "links":
            import check_markdown_links as nav
            links()
            files = inventory()
            counts, errors = nav.check(ROOT, files, nav.package_memberships(ROOT, files),
                                       nav.PinnedTree(ROOT, nav.GUIDE_REVISION))
            require(not errors, "\n".join(errors))
            print(f"NAVIGATION_OK: {counts['documents']} documents including pinned guide destinations")
        else:
            package(current)
    except (ValueError, OSError, KeyError) as exc:
        print(f"POLICY_ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
