"""Serialize a reviewer-authorized scope approval; does not perform the review."""
import argparse
import hashlib
import json
from pathlib import Path

def need(ok, message):
    if not ok:
        raise SystemExit(message)

def canonical(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")

def unique_pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "duplicate key: " + key)
        result[key] = value
    return result

def load(path):
    return json.loads(path.read_bytes().decode("utf-8"), object_pairs_hook=unique_pairs)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-input", required=True, type=Path)
    parser.add_argument("--reviewed-expected-sha256", required=True,
                        help="digest authenticated by the approving owner or independent reviewer")
    parser.add_argument("--review-ref", required=True,
                        help="attributable record of actual completed scope and verifier review")
    parser.add_argument("--confirm-reviewed-scope", action="store_true",
                        help="explicit owner/reviewer affirmation of completed scope review")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    need(args.confirm_reviewed_scope and args.review_ref.strip(),
         "actual owner/reviewer confirmation and attributable review reference required")
    pins = load(Path(__file__).with_name("alpha2-evidence.json"))
    review = load(args.review_input)
    expected = review["expected"]
    need(sha(canonical(expected)) == pins["proposal_sha256"] ==
         review["expected_sha256"] == args.reviewed_expected_sha256,
         "reviewed scope digest mismatch")
    need(review["candidate_commit"] == pins["candidate_commit"]
         and review["candidate_tree"] == pins["candidate_tree"], "wrong candidate")
    need(review["trusted_verifier"] == {"commit": pins["proposed_trusted_commit"],
                                       "tree": pins["candidate_tree"]}
         and review["trusted_verifier_sha256"] == pins["trusted_verifier_sha256"],
         "wrong verifier")
    need(expected["graph_sha256"] == pins["graph_sha256"]
         and expected["candidate_version"] == pins["version"]
         and expected["base"]["commit"] == pins["predecessor_commit"],
         "scope pins differ")
    approval = canonical({"schema_version": 1, "review_ref": args.review_ref.strip(),
                          "trusted_verifier_sha256": pins["trusted_verifier_sha256"],
                          "expected": expected})
    need(not args.output.is_symlink(), "refusing symbolic link")
    with args.output.open("xb") as f:
        f.write(approval)
    print("approval_sha256:", sha(approval))
    print("This is scope approval only; independent E6 and publication authorization remain separate.")

if __name__ == "__main__":
    main()
