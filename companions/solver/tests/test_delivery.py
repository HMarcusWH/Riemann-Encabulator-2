"""Exercise offline evidence delivery and the two whole-plane modes over stdio."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from end_to_end import BASE, CASE, CLI, PY, ROOT, command, raw, read, server
import subprocess


def digest(obj):
    return sha256(raw(obj) + b"\n").hexdigest()


def run(client, reviewer, tmp):
    request = read(BASE / "examples/request.json")
    labels = [f"r{i}" for i in range(64)]
    block = dict(id="matrix", columns=[[[s, "1"]] for s in labels],
                 targets=[[[s, str(10**31+j)] for s in labels] for j in range(64)])
    request["goal"].update(kind="relation.batch", variables=labels, blocks=[block])
    request["limits"].update(construct_work=10_000_000, replay_work=100_000)
    case, path, pin = tmp/"export", tmp/"request.json", tmp/"expected.json"
    path.write_bytes(raw(request))
    pin.write_bytes(raw(command(CLI, "expect", "--request", path)))
    summary = client.call("goal_solve", request)
    assert summary["delivery"]["status"] == "offline" and summary["objective_met"]
    assert summary["delivery"]["bytes"] > 256*1024 and len(raw(summary)) < 2048
    assert "evidence" not in summary and summary["request_sha256"] == digest(request)
    command(CLI, "solve", "--request", path, "--out", case)
    answer = read(case/"answer.json")
    for label, obj in (("answer", answer), ("evidence", answer["evidence"]),
                       ("conclusion", answer["conclusion"])):
        assert summary[label+"_sha256"] == digest(obj)
    assert command(CLI, "check", "--case", case, "--expect", path)["verified"]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    command(PY, "-IB", CASE, "handoff", "--request", case/"replay.json", "--expect", pin,
            "--out", tmp/"portable", "--source-revision", revision)
    command(PY, "-IB", CASE, "check", "--case", tmp/"portable", "--expect", pin, "--require-objectives")
    print("PASS offline delivery", len(raw(summary)), "summary bytes for",
          summary["delivery"]["bytes"], "replay bytes and 64 independently checked targets")
    request["goal"] = read(BASE/"examples/homological/boardman_whole.json")
    request["objective"].update(scope="tower_diagnostic", conclusion={"W_zero": True})
    for compute in (False, True):
        if compute:
            request["goal"]["compute_W"] = True
        result = client.call("goal_solve", request)
        assert result["objective_met"] is compute
        assert result["conclusion"]["boardman_applied"] is False
        path.write_bytes(raw(request))
        destination = tmp/str(compute)
        command(CLI, "solve", "--request", path, "--out", destination)
        assert raw(result) == raw(read(destination/"answer.json"))
        replay = reviewer.call("case_replay", read(destination/"replay.json"))
        assert replay["objectives"]["complete"] is compute
    print("PASS optional W computation, missing premise and native-free replay")


if __name__ == "__main__":
    with server(True) as producer, server(False) as checker, tempfile.TemporaryDirectory() as work:
        run(producer, checker, Path(work))
