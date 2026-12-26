"""Regenerate the split windows and measure every reduction route (issue #52, M1/M2).

Outside ordinary CI. Run from the RE2 root with the research environment:

    python -B qa/integration/beilinson-soule/reduction/acceptance.py RESEARCH_ROOT \
        --linear companions/mcp/native/target/release/encabulator-linear [--commit SHA] \
        [--cases r12,r13] [--repeat 3] [--routes batch,shared,per-target,research] --out DIR

For each window this regenerates S, T and the case document with export_split.py and
requires the digests pinned in manifest.json. It then times, as separate stages,

* export: the research extraction before any elimination;
* search: `encabulator-linear reduce` (route batch: one solve per target; route
  shared: one factorization reused for every target, when the command offers it),
  the per-target route (`encabulator-linear solve` once per target, which decides
  each target alone and gives no joint dimension) and the research route
  (`roadmap/w3torus.py split`, its own exact sparse elimination);
* replay: `encabulator-linear check` and `verification/check_linear.py`;
* reconstruction: replay.py, the expansion to original symbols.

It records the median wall time over the repeats, the peak resident memory of each
child, the certificate bytes and the factorization count, and writes one JSON file
per window. A refused budget is recorded as a refusal, a timeout as a timeout.
Timing thresholds are never asserted.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WINDOWS = {"r12": ("2,0", "1", "2"), "r13": ("2,0", "1", "3")}


def measured(cmd, timeout):
    """Run one child; return (seconds, peak KiB, returncode, stdout)."""
    start = time.perf_counter()
    with tempfile.TemporaryFile() as out:
        proc = subprocess.Popen([str(c) for c in cmd], stdout=out, stderr=subprocess.DEVNULL)
        deadline = start + timeout
        while True:
            pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
            if pid:
                break
            if time.perf_counter() > deadline:
                proc.kill()
                os.wait4(proc.pid, 0)
                return {"timeout": timeout}
            time.sleep(0.01)
        seconds = time.perf_counter() - start
        out.seek(0)
        text = out.read().decode()
    return {"seconds": seconds, "peak_kib": usage.ru_maxrss, "status": os.waitstatus_to_exitcode(status),
            "stdout": text}


def median(runs):
    done = [r for r in runs if "seconds" in r]
    if len(done) < len(runs):
        return {"timeout": runs[0].get("timeout")}
    return {"median_seconds": round(statistics.median(r["seconds"] for r in done), 4),
            "peak_kib": max(r["peak_kib"] for r in done), "repeats": len(done)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("research")
    ap.add_argument("--linear", required=True)
    ap.add_argument("--commit", default="e639d12716cb8626b615a9c94b430b1246593dbd")
    ap.add_argument("--cases", default="r12,r13")
    ap.add_argument("--routes", default="batch,shared,per-target,research")
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--timeout", type=float, default=3600)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out, linear = Path(a.out).resolve(), Path(a.linear).resolve()
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((HERE / "manifest.json").read_bytes())
    pinned = {c["id"]: c for c in manifest["cases"]} | manifest["regenerated"]
    routes = a.routes.split(",")
    py = sys.executable
    for tag in a.cases.split(","):
        stem = f"split-{tag}"
        export = [median([measured([py, "-B", HERE / "export_split.py", a.research, *WINDOWS[tag], "--tag", tag,
                                    "--commit", a.commit, "--out", out], a.timeout) for _ in range(a.repeat)])]
        S, T = out / f"{stem}-S.json", out / f"{stem}-T.json"
        digests = {k: hashlib.sha256(p.read_bytes().rstrip(b"\n")).hexdigest() for k, p in (("S", S), ("T", T))}
        record = {"case": stem, "arguments": WINDOWS[tag], "research_commit": a.commit,
                  "engine_commit": subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True,
                                                  text=True).stdout.strip(),
                  "toolchain": {"python": platform.python_version(), "rustc": subprocess.run(
                      ["rustc", "--version"], capture_output=True, text=True).stdout.strip()},
                  "hardware": {"machine": platform.machine(), "cpus": os.cpu_count(), "system": platform.system()},
                  "domain": "Q", "digests": digests, "pinned": {k: pinned[stem][k]["sha256"] for k in ("S", "T")},
                  "stages": {"export": export[0]}}
        if digests != record["pinned"]:
            record["error"] = "regenerated inputs differ from the pinned digests"
            (out / f"{stem}-acceptance.json").write_text(json.dumps(record, indent=1) + "\n")
            print(json.dumps(record))
            return 1
        meta = json.loads(S.read_bytes())
        record["dimensions"] = {"rows": meta["rows"], "relations": meta["columns"], "nonzeros": len(meta["entries"]),
                                "targets": json.loads(T.read_bytes())["columns"]}
        for route in [r for r in routes if r in ("batch", "shared")]:
            cert = out / f"{stem}-{route}.json"
            cmd = [linear, "reduce", S, T, "--out", cert, "--route", "shared" if route == "shared" else "repeated"]
            runs = [measured(cmd, a.timeout) for _ in range(a.repeat)]
            stage = median(runs)
            first = runs[0]
            if "stdout" in first and first["status"] == 0:
                summary = json.loads(first["stdout"])
                stage.update(residual_dimension=summary["residual_dimension"], work=summary["work"],
                             factorizations=summary.get("factorizations", record["dimensions"]["targets"]),
                             certificate_bytes=cert.stat().st_size)
                stage["native_replay"] = median([measured([linear, "check", cert, S, T], a.timeout)
                                                 for _ in range(a.repeat)])
                stage["independent_replay"] = median([measured(
                    [py, "-IB", ROOT / "verification/check_linear.py", cert, S, T], a.timeout)
                    for _ in range(a.repeat)])
                stage["reconstruction"] = median([measured(
                    [py, "-IB", HERE / "replay.py", out / f"{stem}-case.json", cert, S, T,
                     "--manifest", HERE / "manifest.json"] if stem in pinned and "case" in pinned.get(stem, {})
                    else [py, "-IB", HERE / "replay.py", out / f"{stem}-case.json", cert, S, T], a.timeout)
                    for _ in range(a.repeat)])
            elif "stdout" in first:
                stage["refusal"] = first["stdout"].strip()
            record["stages"][route] = stage
        if "per-target" in routes:
            t = json.loads(T.read_bytes())
            per = []
            for j in range(t["columns"]):
                rhs = out / f"{stem}-rhs-{j}.json"
                rhs.write_text(json.dumps({"length": t["rows"],
                                           "entries": [[i, v] for i, c, v in t["entries"] if c == j]}))
                per.append(median([measured([linear, "solve", S, rhs], a.timeout) for _ in range(a.repeat)]))
                rhs.unlink()
            record["stages"]["per-target"] = {
                "total_median_seconds": round(sum(p.get("median_seconds", 0) for p in per), 4),
                "peak_kib": max(p.get("peak_kib", 0) for p in per), "factorizations": len(per),
                "timeouts": sum(1 for p in per if "timeout" in p),
                "note": "decides each target alone; no joint residual dimension"}
        if "research" in routes:
            record["stages"]["research"] = median([measured(
                [py, "-B", Path(a.research) / "roadmap/w3torus.py", "split", *WINDOWS[tag]], a.timeout)
                for _ in range(a.repeat)])
        (out / f"{stem}-acceptance.json").write_text(json.dumps(record, indent=1) + "\n")
        print(json.dumps(record))
    return 0


if __name__ == "__main__":
    sys.exit(main())
