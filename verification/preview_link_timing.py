"""Optional measurement of the actual native linker command selected by pinned Rust."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from time import perf_counter_ns
import tomllib

import qualification_support as qualification


TOOLCHAIN = "+1.100.1"
WRAPPER_SETTINGS = ("rustc", "rustc-wrapper", "rustc-workspace-wrapper")
QUOTED = r'"(?:[^"\\]|\\.)*"'
ASSIGNMENT = re.compile(rf"(\w+)=({QUOTED})\s+")


def probed_linker(stdout, env):
    # Rust 1.100.1 --print=link-args renders the child's Command. On Unix
    # explicit environment assignments precede the program. MSVC supplies
    # the Visual Studio executable selected by rustc's own lookup.
    line = stdout.strip()
    search_path = env.get("PATH", os.defpath)
    while assignment := ASSIGNMENT.match(line):
        if assignment[1] == "PATH":
            search_path = json.loads(assignment[2])
        line = line[assignment.end():]
    name = json.JSONDecoder().raw_decode(line)[0]
    if not isinstance(name, str):
        raise ValueError("could not identify the compiler's native linker command")
    expected = "link.exe" if os.name == "nt" else "cc"
    if Path(name).name.lower() != expected:
        raise ValueError(f"native link timing covers the standard {expected} toolchain")
    tool = shutil.which(name, path=search_path)
    if tool is None:
        raise ValueError("the compiler's native linker command could not be resolved")
    # Preserve the driver name when invoking a symlink such as `cc`.
    return Path(os.path.abspath(tool))


def custom_compiler_configuration(root, env):
    if any(env.get(key) for setting in WRAPPER_SETTINGS for key in (
        setting.upper().replace("-", "_"), "CARGO_BUILD_" + setting.upper().replace("-", "_"),
    )):
        return True
    cargo_home = Path(env.get("CARGO_HOME", Path.home() / ".cargo"))
    for cargo in [*(parent / ".cargo" for parent in (root, *root.parents)), cargo_home]:
        for name in ("config", "config.toml"):
            file = cargo / name
            if file.is_file():
                settings = tomllib.loads(file.read_text(encoding="utf-8")).get("build", {})
                if not isinstance(settings, dict):
                    raise ValueError("invalid Cargo build configuration")
                if any(settings.get(key) for key in WRAPPER_SETTINGS):
                    return True
    return False


def prepare(directory, env):
    try:
        directory.mkdir()
        probe = directory / "probe.rs"
        probe.write_text("fn main() {}\n", encoding="utf-8")
        suffix = ".exe" if os.name == "nt" else ""
        result = qualification.command(
            ["rustc", TOOLCHAIN, "--print=link-args", probe.name, "-o", "probe" + suffix],
            cwd=directory, env=env, check=False,
        )
        if result.returncode:
            raise ValueError("native linker discovery probe failed")
        linker = probed_linker(result.stdout, env)
        wrapper = directory / ("preview-rustc" + suffix)
        source = Path(__file__).with_suffix(".rs")
        result = qualification.command(
            ["rustc", TOOLCHAIN, "--edition=2021", str(source), "-o", str(wrapper)],
            cwd=directory, env=env, check=False,
        )
        if result.returncode:
            raise ValueError("native timing launcher could not be compiled")
        proxy = directory / linker.name
        shutil.copy2(wrapper, proxy)
        return {"RUSTC_WRAPPER": str(wrapper), "ENCABULATOR_PREVIEW_LINKER_PROXY": str(proxy),
                "ENCABULATOR_PREVIEW_REAL_LINKER": str(linker)}, None
    except (OSError, ValueError) as error:
        return None, {"status": "unavailable", "reason": str(error)}


def read_link_records(directory, tool):
    links = {}
    for file in sorted(directory.glob("*.link")):
        ident, _, _ = file.name.split(".")
        status, elapsed = map(int, file.read_text(encoding="utf-8").split())
        if elapsed < 0:
            raise ValueError("negative link duration")
        links.setdefault(ident, []).append({"wall_ns": elapsed, "exit_code": status})
    units = []
    for file in sorted(directory.glob("*.compiler")):
        crate, role, measured, needs_link, status, elapsed = file.read_text(encoding="utf-8").split()
        elapsed = int(elapsed)
        linked = links.pop(file.stem, [])
        link_wall = sum(row["wall_ns"] for row in linked)
        if (int(status) or measured not in {"true", "false"} or needs_link not in {"true", "false"}
                or link_wall > elapsed):
            raise ValueError("inconsistent compiler and linker timing events")
        if linked and measured == "false":
            raise ValueError("link event for an uninstrumented compiler invocation")
        if needs_link == "true" and measured == "true" and not linked:
            raise ValueError("missing native link for a linked compiler target")
        units.append({"crate": crate, "role": role, "compiler_wall_ns": elapsed, "links": linked,
                      "non_link_wall_ns": elapsed - link_wall if measured == "true" else None})
    if links or not any(unit["links"] for unit in units):
        raise ValueError("the diagnostic build did not record a complete native link")
    units.sort(key=lambda unit: (unit["crate"], unit["role"], unit["compiler_wall_ns"]))
    return {
        "status": "partial" if any(unit["non_link_wall_ns"] is None for unit in units) else "measured",
        "link_command": tool,
        "link_command_resolved": str(Path(tool).resolve()),
        "link_attempt_count": sum(len(unit["links"]) for unit in units),
        "sum_link_process_wall_ns": sum(link["wall_ns"] for unit in units for link in unit["links"]),
        "sum_non_link_compiler_wall_ns": sum(unit["non_link_wall_ns"] or 0 for unit in units),
        "compiler_invocations": units,
    }


def cold_build(argv, root, env, setup, records):
    overrides, unavailable = setup
    measured = None
    attempted = False
    if overrides is not None:
        try:
            if custom_compiler_configuration(root, env):
                raise ValueError("a configured Rust compiler or wrapper is active")
            records.mkdir()
            probe_env = {**env, **overrides, "ENCABULATOR_PREVIEW_TIMING_LOG": str(records)}
            start = perf_counter_ns()
            attempted = True
            build = qualification.command(argv, cwd=root, env=probe_env, check=False)
            elapsed = perf_counter_ns() - start
            if build.returncode == 0:
                measured = elapsed
                return measured, read_link_records(records, overrides["ENCABULATOR_PREVIEW_REAL_LINKER"])
            raise ValueError("instrumented Cargo build failed")
        except (OSError, ValueError) as error:
            unavailable = {"status": "unavailable", "reason": str(error)}
    if measured is None:
        start = perf_counter_ns()
        qualification.command(argv, cwd=root, env=env)
        elapsed = perf_counter_ns() - start
        if attempted:
            # Cargo may reuse files from an earlier failed diagnostic build.
            # Do not publish the retry as a cold measurement.
            unavailable["retry_may_reuse_partial_artifacts"] = True
            unavailable["fallback_build_wall_ns"] = elapsed
        else:
            measured = elapsed
    return measured, unavailable
