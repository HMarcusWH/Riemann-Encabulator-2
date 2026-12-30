"""Measure elapsed time, recursive RSS and sampled disk footprint of one foreground campaign."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

import psutil


def footprint(paths):
    size = 0
    for root in paths:
        if root.is_file():
            size += root.stat().st_size
            continue
        for item in root.rglob("*"):
            try:
                if item.is_file() and not item.is_symlink():
                    size += item.stat().st_size
            except FileNotFoundError:
                pass
    return size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository",type=Path,default=Path(__file__).resolve().parents[3])
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--track",type=Path,action="append",default=[])
    parser.add_argument("--pin",type=Path,action="append",default=[])
    parser.add_argument("command",nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command
    if not command or command[0] != "--" or len(command)<2:
        parser.error("provide a command after --")
    if args.out.exists():
        parser.error("provide a fresh output path")
    data = dict(system=platform.system(),machine=platform.machine(),python=platform.python_version(),
                commit=subprocess.check_output(["git","-C",args.repository,"rev-parse","HEAD"],text=True).strip(),
                pins={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.pin},
                initial_bytes=footprint(args.track),sample_interval_ms=50)
    start = time.perf_counter()
    if command[1] == "python":
        command[1] = sys.executable
    proc = psutil.Popen(command[1:])
    peak = samples = 0
    personal = {}
    storage = data["initial_bytes"]
    disk_time = start
    while proc.poll() is None:
        try:
            children = proc.children(recursive=True)
            processes = [proc,*children]
            pm = []
            for item in processes:
                try:
                    size = item.memory_info().rss
                    name = item.name()
                    pm.append(size)
                    key = f"{item.pid}@{item.create_time()}"
                    single = personal.setdefault(key,dict(name=name,peak_rss_bytes=0))
                    single["peak_rss_bytes"] = max(single["peak_rss_bytes"],size)
                except (psutil.NoSuchProcess,psutil.AccessDenied):
                    continue
            peak = max(peak,sum(pm))
            samples += 1
        except psutil.NoSuchProcess:
            break
        if time.perf_counter() >= disk_time:
            storage = max(storage,footprint(args.track))
            disk_time = time.perf_counter()+2
        time.sleep(0.05)
    rc = proc.wait()
    elapsed = time.perf_counter()-start
    final = footprint(args.track)
    data.update(seconds=elapsed,sampled_peak_sum_rss_bytes=peak,samples=samples,processes=personal,
                sampled_peak_tracked_bytes=max(storage,final),final_bytes=final,returncode=rc)
    with args.out.open("x", encoding="utf-8",newline="\n") as file:
        json.dump(data,file,indent=2,sort_keys=True)
        file.write("\n")
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
