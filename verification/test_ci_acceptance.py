"""Prove the acceptance inventory fails closed on provider and archive drift."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import ci_acceptance as ci


def page(name, rows):
    return {"total_count": len(rows), name: rows}


def fixture(stem, policy, event="pull_request"):
    head = "a"*40
    sha = "b"*40 if event == "pull_request" else head
    run = dict(repository=dict(full_name=ci.REPO), event=event, head_sha=head, head_branch="main",
               path=f".github/workflows/{stem}.yml", status="completed", conclusion="success",
               id=128, run_attempt=2, html_url="fixture", run_started_at="2026-12-30T12:00:00Z",
               pull_requests=[dict(head=dict(sha=head), base=dict(ref="main"))])
    jobs = page("jobs", [dict(id=i, name=n, run_id=128, run_attempt=2, head_sha=head, status="completed",
                             conclusion="skipped" if n == ci.SCAN and event != "workflow_dispatch" else "success")
                         for i, n in enumerate(policy)])
    artifacts = page("artifacts", [dict(id=i, name=n.format(sha=sha, run=128, attempt=2),
                                      workflow_run=dict(id=128, head_sha=head), digest="sha256:"+"c"*64,
                                      size_in_bytes=13, expired=False, created_at="2026-12-30T12:00:01Z")
                                   for i, n in enumerate(a for values in policy.values() for a in values)])
    return stem, policy, event, head, sha, run, jobs, artifacts


class Reconcile(unittest.TestCase):
    def setUp(self):
        self.inventory = json.loads(ci.INVENTORY.read_bytes())

    def test_require_every_matrix_child_and_archive(self):
        for stem, policy in self.inventory.items():
            args = fixture(stem, policy)
            ci.reconcile(*args)
            ci.reconcile(*fixture(stem, policy, "push"))
            for group, key in ((args[-1], "artifacts"), (args[-2], "jobs")):
                for i, row in enumerate(group[key]):
                    with self.subTest(stem=stem, missing=row["name"]):
                        with patch.dict(group, page(key, group[key][:i]+group[key][i+1:])):
                            with self.assertRaises(ValueError):
                                ci.reconcile(*args)

    def test_no_implicit_authority_from_workflow_conclusion(self):
        stem = "profile-packages"
        args = fixture(stem, self.inventory[stem])
        run, jobs, archives = args[-3:]
        for row, changes in (
                (run, [dict(head_sha="b"*40), dict(run_attempt=3), dict(pull_requests=[]),
                       dict(event="push"), dict(conclusion="cancelled")]),
                (jobs["jobs"][1], [dict(run_attempt=1), dict(conclusion="skipped"), dict(status="queued"),
                                   dict(name="Staged profiles (macos-15-intel)")]),
                (archives["artifacts"][0], [dict(expired=True), dict(size_in_bytes=0), dict(digest="sha256:abc"),
                                            dict(created_at="2026-12-30T11:59:59Z")])):
            for change in changes:
                with self.subTest(change=change), patch.dict(row, change), self.assertRaises(ValueError):
                    ci.reconcile(*args)
        duplicate = deepcopy(jobs["jobs"][1])
        duplicate["id"] = 101
        with patch.dict(jobs, page("jobs", jobs["jobs"]+[duplicate])), self.assertRaises(ValueError):
            ci.reconcile(*args)

    def test_required_inventory_excludes_apple_compatibility(self):
        self.assertNotIn("macos", json.dumps(self.inventory).lower())
        for stem in ("analytical-integration", "mcp", "production-preview", "profile-packages",
                     "proof-verifier", "research-integration", "production-rehearsal"):
            names = " ".join(self.inventory[stem]).lower()
            self.assertIn("windows", names)
            self.assertIn("linux" if stem == "production-rehearsal" else "ubuntu", names)

    def test_historical_pr_requires_matching_parents_and_tree(self):
        args = fixture("mcp", self.inventory["mcp"])
        head, sha, run = args[3:6]
        base, tree, merged = "c"*40, "d"*40, "e"*40
        repo = dict(full_name=ci.REPO)
        run.update(head_branch="fix", head_repository=repo, head_commit=dict(id=head),
                   created_at=run["run_started_at"], pull_requests=[])
        pr = dict(number=88, base=dict(ref="main", sha=base, repo=repo),
                  head=dict(sha=head, ref="fix", repo=repo), merged=True, state="closed",
                  created_at="2026-12-29T00:00:00Z", merged_at="2026-12-31T00:00:00Z",
                  merge_commit_sha=merged)
        tested = dict(sha=sha, tree=dict(sha=tree), parents=[dict(sha=base), dict(sha=head)])
        actual = dict(deepcopy(tested), sha=merged)
        provider = {"pulls/88": pr, "git/commits/"+sha: tested, "git/commits/"+merged: actual}

        def verify():
            identity = ci.pr_identity(88, head, sha, provider.__getitem__)
            return ci.reconcile(*args, identity=identity)["association"]

        self.assertEqual(verify(), "verified-merge")
        for row, changes in (
                (pr, [dict(number=89), dict(merged=False), dict(merged_at="2026-12-29T00:00:00Z")]),
                (pr["base"], [dict(ref="staging"), dict(sha="0"*40)]),
                (pr["head"], [dict(sha=sha), dict(ref="different")]),
                (actual, [dict(tree=dict(sha="1"*40)), dict(parents=tested["parents"][::-1])]),
                (tested, [dict(sha=merged), dict(parents=[dict(sha=head)])]),
                (run, [dict(head_repository=dict(full_name="another/project")),
                       dict(pull_requests=[dict(number=89, base=dict(ref="main"), head=dict(sha=head))]),
                       dict(head_commit=dict(id=merged))]),
                (args[-1]["artifacts"][0], [dict(expired=True), dict(digest="sha256:0123")])):
            for change in changes:
                with self.subTest(change=change), patch.dict(row, change), self.assertRaises(ValueError):
                    verify()
        pr.update(merged=False, state="open", merged_at=None, merge_commit_sha=sha)
        with self.assertRaises(ValueError):
            verify()
        run["pull_requests"] = [dict(number=88, base=dict(ref="main"), head=dict(sha=head))]
        self.assertEqual(verify(), "provider")
        with patch.dict(pr, merge_commit_sha=merged), self.assertRaises(ValueError):
            verify()

    def test_recorder_excludes_itself_and_never_credits_an_incomplete_matrix(self):
        runs = [dict(fixture(stem, policy)[5], id=i) for i, (stem, policy) in enumerate(self.inventory.items(), 1)]
        runs.append(dict(id=87, path=".github/workflows/pr-evidence.yml", status="in_progress"))
        read = lambda path: page("workflow_runs", runs)
        ci.wait_for_validation("a"*40, 0, read)
        for fields in (dict(status="queued"), dict(conclusion="failure"), dict(path="other.yml")):
            with patch.dict(runs[0], fields), self.assertRaises(ValueError):
                ci.wait_for_validation("a"*40, 0, read)

    def test_manual_scan_cannot_be_skipped(self):
        args = fixture("mcp", self.inventory["mcp"], "workflow_dispatch")
        ci.reconcile(*args)
        job = next(item for item in args[-2]["jobs"] if item["name"] == ci.SCAN)
        with patch.dict(job, conclusion="skipped"), self.assertRaises(ValueError):
            ci.reconcile(*args)

    def test_missing_workflow(self):
        with self.assertRaisesRegex(ValueError, "missing workflow"):
            ci.collect("push", "a"*40, "a"*40, lambda _: page("workflow_runs", []))


if __name__ == "__main__":
    unittest.main()
