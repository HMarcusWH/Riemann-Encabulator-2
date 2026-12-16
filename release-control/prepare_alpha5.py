"""Prepare pinned alpha.5 scope review inputs. Never authorize publication."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

def need(ok, message):
    if not ok:
        raise SystemExit(message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    # Matches verification/generate_scope.py:canonical.
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")

def unique_pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result

def load(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)

def git(repo, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args],
                                   text=True).strip()

def write_new(path, raw):
    need(not path.is_symlink(), "refusing symbolic link")
    with path.open("xb") as f:
        f.write(raw)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path,
                        help="full clean checkout of the exact candidate/trusted commit")
    parser.add_argument("--output", required=True, type=Path,
                        help="new directory outside the candidate checkout")
    parser.add_argument("--source-repo", action="append", default=[],
                        help="pinned source checkout OWNER/REPO=PATH")
    parser.add_argument("--main-commit", help="full protected main SHA after merge, with the identical reviewed tree")
    args = parser.parse_args()
    pins = load(Path(__file__).with_name("alpha5-pins.json").read_bytes())
    repo = args.repo.resolve()
    out = args.output.resolve()
    need(not out.is_relative_to(repo) and not out.exists(),
         "output must be a fresh directory outside the candidate checkout")
    if args.main_commit:
        import re
        need(re.fullmatch(r"[a-f0-9]{40}", args.main_commit), "expected an exact main commit")
        need(git(repo, "rev-parse", "refs/remotes/origin/main") == args.main_commit,
             "fetch the new origin/main before preparing its review")
        pins.update(candidate_commit=args.main_commit, proposed_trusted_commit=args.main_commit,
                    status="REVIEW_INPUT_PENDING_APPROVAL")
    need(git(repo, "rev-parse", "HEAD") == pins["candidate_commit"],
         "wrong candidate checkout")
    need(git(repo, "rev-parse", "HEAD^{tree}") == pins["candidate_tree"],
         "wrong candidate tree")
    need(not git(repo, "status", "--porcelain", "--untracked-files=all"),
         "candidate checkout must be clean")
    for path, digest in {**pins["trusted_verifier_sha256"], **pins["review_file_sha256"]}.items():
        need(sha((repo / path).read_bytes()) == digest, "file pin mismatch: " + path)
    out.mkdir(parents=True, exist_ok=False)
    report = out / "review-input.json"
    cmd = [sys.executable, "-B", "-I", str(repo / "verification/production_review.py"),
           "inspect", "--repo", str(repo), "--candidate-commit", pins["candidate_commit"],
           "--base-commit", pins["predecessor_commit"],
           "--trusted-commit", pins["proposed_trusted_commit"], "--output", str(report)]
    for src in args.source_repo:
        cmd.extend(["--source-repo", src])
    subprocess.run(cmd, check=True, cwd=repo)
    data = load(report.read_bytes())
    need(data["candidate_commit"] == pins["candidate_commit"], "review candidate mismatch")
    need(data["candidate_tree"] == pins["candidate_tree"], "review tree mismatch")
    need(data["trusted_verifier"] == {"commit": pins["proposed_trusted_commit"],
                                     "tree": pins["candidate_tree"]}, "verifier identity mismatch")
    need(data["trusted_verifier_sha256"] == pins["trusted_verifier_sha256"], "verifier digest mismatch")
    expected = data["expected"]
    digest = sha(canonical(expected))
    need(digest == pins["proposal_sha256"] == data["expected_sha256"],
         "reconstructed proposal does not match the proposal digest")
    need(expected["graph_sha256"] == pins["graph_sha256"], "graph digest mismatch")
    need(expected["candidate_version"] == pins["version"], "version mismatch")
    need(expected["base"]["commit"] == pins["predecessor_commit"], "base mismatch")
    need(data["release_state"] == "BLOCKED" and data["publication_authorized"] is False,
         "unexpected review disposition")
    rows = data["source_blobs"]
    counts = {status: sum(r["status"] == status for r in rows)
              for status in pins["source_counts"]}
    need(counts == pins["source_counts"] and sum(counts.values()) == len(rows)
         and all(r["sha256"] for r in rows), "source evidence incomplete")
    need({r["commit"] for r in rows if r["repository"] == "HMarcusWH/zeta-23-lean"}
         == set(pins["zeta_commits"]), "wrong research pins")
    need(data["source_review"] == "INDEPENDENT_REVIEW_PENDING"
         and data["authentication"] == "NOT_AUTHENTICATED", "unexpected authentication")
    if args.main_commit:
        write_new(out / "main-pins.json", (json.dumps(pins, indent=2) + "\n").encode())
    print("Source checks", counts)
    write_new(out / "expected.json", canonical(expected))
    print("PROPOSED scope SHA-256:", digest)
    print("Review input:", report)
    print("Owner/reviewer must independently review and authenticate the approval.")
    print("No approval.json or release authorization has been generated.")

if __name__ == "__main__":
    main()
