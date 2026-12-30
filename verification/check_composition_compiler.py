"""Run a trusted local Lean command and keep diagnostics separate from mathematical evidence.

Only the host can select a diagnostics directory or a smaller workspace budget.
Neither value enters a request, proof or digest of a proof. Missing observations
are null. A signal alone says nothing about whether memory was exhausted.
"""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid


class UntrustedAxioms(ValueError):
    """The compiler reported dependencies outside the permitted basis."""


def _mount(path):
    if not sys.platform.startswith("linux"):
        return None
    try:
        # Longest matching mount point. Do not retain local pathnames.
        parts = Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines()
        matches = []
        for line in parts:
            left, right = line.split(" - ", 1)
            mount = Path(left.split()[4].replace("\\040", " "))
            if path.resolve().is_relative_to(mount):
                matches.append((len(mount.parts), right.split()[0]))
        return max(matches, default=(0, None))[1]
    except (OSError, ValueError, IndexError):
        return None


def _bytes(work, ignore=None):
    # Lean is given a private directory containing only the current prefix.
    total = 0
    for path in work.iterdir():
        try:
            if str(path.absolute()) != ignore and path.is_file():
                total += path.stat().st_size
        except FileNotFoundError:
            pass
    return total


def _peak(pid):
    if sys.platform.startswith("linux"):
        try:
            for line in Path("/proc", str(pid), "status").read_bytes().splitlines():
                if line.startswith(b"VmHWM:"):
                    return int(line.split()[1]) * 1024
        except (OSError, ValueError, IndexError):
            return None
    try:
        import psutil
    except ImportError:
        return None
    try:
        usage = psutil.Process(pid).memory_info()
        return getattr(usage, "peak_wset", usage.rss)
    except (psutil.Error, OSError):
        return None


def _edges(output):
    lines = output.decode("utf-8", "replace").splitlines()
    return dict(first=[line[:256] for line in lines[:3]],
                last=[line[-256:] for line in lines[-3:]], lines=len(lines))


def _save(root, record, output):
    # Keep compiler output out of public ToolFailure strings. A verifier that
    # did not enable on-disk logging can inspect a caught exception locally.
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    tag = uuid.uuid4().hex
    with (root / (tag + ".log")).open("xb") as stream:
        stream.write(output)
    with (root / (tag + ".json")).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write("\n")


def _execute(command, work, env, log, stats, observe):
    budget = stats["workspace_limit_bytes"]

    def sample(proc=None):
        used = _bytes(work, log.name) + os.fstat(log.fileno()).st_size
        stats["sampled_workspace_peak_bytes"] = max(used, stats["sampled_workspace_peak_bytes"])
        if proc is not None and observe:
            peak = _peak(proc.pid)
            if peak:
                stats["sampled_peak_rss_bytes"] = max(peak, stats["sampled_peak_rss_bytes"] or 0)
        return budget is not None and used > budget

    if sample():
        return "workspace_limit"
    with subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.DEVNULL,
                          stdout=log, stderr=subprocess.STDOUT) as proc:
        deadline = time.monotonic() + stats["timeout_s"]
        reason = None
        try:
            while proc.poll() is None:
                if (observe or budget is not None) and sample(proc):
                    reason = "workspace_limit"
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    reason = "timeout"
                    break
                try:
                    proc.wait(timeout=min(remaining, 0.05) if observe or budget is not None else remaining)
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if proc.poll() is None:
                proc.kill()
            stats["exit_code"] = proc.wait()
        if sample() and reason is None:
            reason = "workspace_limit"
        return reason


def audit(compiler, work, name, source, check, *, schur=False, timeout=120):
    """Check all declared theorems and return only the existing parser's result."""
    path = work / (name + ".lean")
    env = dict(os.environ, LEAN_PATH=str(work))
    env.pop("LEAN_SYSROOT", None)
    destination = env.pop("ENCABULATOR_LEAN_DIAGNOSTICS", "")
    cap = env.pop("ENCABULATOR_LEAN_WORK_BYTES", None)
    if cap is not None and (not cap.isascii() or not cap.isdecimal() or len(cap) > 19 or not int(cap)):
        raise RuntimeError("invalid configured Lean workspace budget")
    flags = ["-j1", *(["-s32768"] if schur else []), "-DwarningAsError=true"]
    command = [compiler, *flags, "-o", name + ".olean", path.name]
    stats = dict(format="lean-local-diagnostics/v1", module=name,
                 reviewer="schur" if schur else "formal", flags=flags, threads=1,
                 workers=1, timeout_s=timeout, exit_code=None, signal=None,
                 workspace_limit_bytes=int(cap) if cap else None,
                 sampled_peak_rss_bytes=None, sampled_workspace_peak_bytes=0,
                 source_sha256=sha256(source.encode()).hexdigest(),
                 input_sha256=sha256(path.read_bytes()).hexdigest(),
                 compiler_sha256=sha256(Path(compiler).read_bytes()).hexdigest(),
                 temporary_filesystem=_mount(work) if destination else None,
                 temporary_before_bytes=_bytes(work), free_before_bytes=shutil.disk_usage(work).free)
    start = time.monotonic_ns()
    output = b""
    kind = "unavailable"
    error = None
    try:
        with tempfile.TemporaryFile(dir=work) as log:
            try:
                reason = _execute(command, work, env, log, stats, bool(destination))
            finally:
                log.seek(0)
                output = log.read()
        code = stats["exit_code"]
        if reason is not None:
            kind = reason
            raise OverflowError(f"{name} exceeded the Lean worker allocation")
        if code < 0:
            kind = "signal"
            stats["signal"] = -code
            raise RuntimeError(f"Lean worker terminated for {name}")
        if os.name == "nt" and code >= 0xC0000000:
            kind = "abnormal_exit"
            raise RuntimeError(f"Lean worker terminated for {name}")
        if code:
            if any(reason in output.lower() for reason in
                   (b"failed to create thread", b"out of memory", b"stack overflow",
                    b"resource temporarily unavailable", b"no space left on device")):
                kind = "resource_diagnostic"
                raise OverflowError(f"{name} exceeded the Lean worker allocation")
            kind = "rejected"
            raise ValueError(f"{name} rejected by Lean" if schur else f"failed Lean check for {name}")
        kind = "malformed"
        try:
            result = check(output.decode("utf-8"))
        except UntrustedAxioms:
            kind = "unexpected_axioms"
            raise
        except ValueError:
            raise ValueError(f"unexpected Lean output for {name}") from None
        if not (work / (name + ".olean")).is_file():
            raise ValueError(f"missing Lean object for {name}")
        kind = "checked"
        return result
    except (ValueError, RuntimeError, OSError, OverflowError) as exc:
        error = exc
        raise
    finally:
        stats.update(status=kind, elapsed_ns=time.monotonic_ns()-start,
                     output_bytes=len(output), output_sha256=sha256(output).hexdigest(),
                     temporary_after_bytes=_bytes(work), free_after_bytes=shutil.disk_usage(work).free,
                     **_edges(output))
        if error is not None:
            error.lean_diagnostics = stats
            error.lean_output = output
        if destination:
            _save(Path(destination), stats, output)
