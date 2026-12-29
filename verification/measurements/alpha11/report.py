"""Render the two different timing experiments without pooling cold and warm starts."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / "results" / name).read_bytes())


def pair(times, unit="ms"):
    return f"{times['median_' + unit]:.2f} / {times['p95_' + unit]:.2f}"


def rows():
    yield "# Alpha.11 timing and resource measurements"
    yield ""
    yield "Each time cell shows median / p95. See the [method and replay commands](README.md) before comparing different phases."
    yield ""
    yield "## Matched historical CLI runs"
    yield ""
    yield "Each phase includes a new CLI process. Times are in microseconds. The [raw observations](results/comparison.json) are ordered by request, build and phase."
    yield ""
    yield "| Subject | Alpha.10 solve | Alpha.11 solve | Alpha.10 check | Alpha.11 check |"
    yield "|---|---:|---:|---:|---:|"
    for kind, row in read("comparison.json")["summary"].items():
        yield "| " + kind + " | " + " | ".join(pair(item, "us") for item in row["solve"] + row["check"]) + " |"
    samples = [read("latency/" + path.name) for path in sorted((HERE / "results/latency").glob("*.json"))]
    for phase in ("cold", "warm"):
        yield ""
        yield "## " + phase.capitalize() + " runs in milliseconds"
        yield ""
        yield "The formal review includes the independent checker. The MCP column measures planning over stdio."
        yield ""
        yield "| Request | Native solve | Native check | Formal review | MCP plan |"
        yield "|---|---:|---:|---:|---:|"
        for row in samples:
            stats = row["summary"][phase]
            yield "| " + row["id"] + " | " + " | ".join(pair(stats[k]) for k in (
                "native_solve_ms", "native_review_ms", "formal_review_ms", "mcp_plan_ms")) + " |"
    yield ""
    yield "## Initialization and work"
    yield ""
    yield "Initialization covers the fresh MCP session. Structural replay is a separate counter. Work units are specific to their provider."
    yield ""
    yield "| Request | Initialize ms | Attempts | Construct | Replay | Structural |"
    yield "|---|---:|---:|---:|---:|---:|"
    for row in samples:
        work = row["processes"][0]["work"]
        yield "| " + row["id"] + " | " + pair(row["summary"]["init"]) + " | " + " | ".join(
            str(work.get(k, 0)) for k in ("attempts", "construct", "replay", "structural_replay")) + " |"
    yield ""
    yield "## Memory and transport"
    yield ""
    yield "Linux peak RSS is the largest reported value across the three processes per family. Parent and child peaks can occur at different times. The packet is the canonical check arguments before JSON-RPC framing. Headroom is relative to the request limit."
    yield ""
    yield "| Raw observations | Parent KiB | Child KiB | Proof bytes | Packet bytes | Headroom bytes |"
    yield "|---|---:|---:|---:|---:|---:|"
    for row in samples:
        blocks = row["processes"]
        data = [max(p[key] for p in blocks) for key in ("self_peak_kib", "child_max_kib")]
        data.extend(blocks[0][key] for key in ("proof_bytes", "check_payload_bytes", "payload_headroom"))
        label = row["id"]
        yield f"| [{label}](results/latency/{label[:-2]}.json) | " + " | ".join(map(str, data)) + " |"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    path = HERE / "TIMINGS.md"
    content = "\n".join(rows()) + "\n"
    if parser.parse_args().check:
        if path.read_text() != content:
            raise SystemExit("Regenerate TIMINGS.md using report.py")
    else:
        path.write_text(content)
