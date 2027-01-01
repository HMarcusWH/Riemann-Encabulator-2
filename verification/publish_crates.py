"""Publish the twelve reconciled Rust archives from a protected, qualified main revision."""

import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

import production_hosted
import qualification_support as actions
import review_bundle
from alpha13_compatibility import compatibility
from reconcile_profile_packages import HOSTS, unique_fields
from release_identity import LABEL, DRY_RUN
from rehearse_alpha2 import REGISTRY, VERSION, rehearse
from replay_mathematical_companions import consumer_source
from replay_profile_packages import FAMILY as CORE, PINNED, RELEASE, ROOT, digest as sha256, release_members, require, toml


TOOLCHAIN = "+" + PINNED
REPOSITORY = "HMarcusWH/Riemann-Encabulator-2"
version, members = release_members()
require(version == VERSION and len(members) == 12, "expected the twelve current packages")
PACKAGES = {name: manifest.parent for manifest, name, _ in members}
USER_AGENT = f"Encabulator-release (https://github.com/{REPOSITORY})"


def capture(*args, cwd=ROOT, env=None):
    return subprocess.check_output(args, cwd=cwd, env=env, text=True).strip()


def provider_run(run_id, attempt, filename):
    require(re.fullmatch("[1-9][0-9]*", run_id) and re.fullmatch("[1-9][0-9]*", attempt),
            "invalid workflow run ID or attempt")
    response = review_bundle.parse(capture("gh", "api", f"repos/{REPOSITORY}/actions/runs/{run_id}"))
    require(type(response["id"]) is int and str(response["id"]) == run_id
            and response["repository"]["full_name"] == REPOSITORY
            and str(response["repository"]["id"]) == os.environ.get("GITHUB_REPOSITORY_ID")
            and response["head_repository"]["full_name"] == REPOSITORY and response["head_branch"] == "main"
            and response["repository"]["id"] == response["head_repository"]["id"]
            and type(response["run_attempt"]) is int and response["run_attempt"] > 0
            and str(response["run_attempt"]) == attempt
            and response["path"] == ".github/workflows/" + filename
            and response["status"] == "completed" and response["conclusion"] == "success",
            f"{filename} must be the reviewed successful attempt on main in {REPOSITORY}")
    return response


def download_evidence(run, name, directory, members, required_jobs):
    """Fetch the selected attempt's named ZIP, verify its digest, then unpack only declared files."""
    run_id, attempt = run["id"], run["run_attempt"]
    repo_id = run["repository"]["id"]
    context = {"run_id": run_id, "run_attempt": attempt, "head_sha": run["head_sha"],
               "source": {"repo": REPOSITORY, "checked_commit": run["head_sha"]},
               "workflow": {"repository_id": repo_id, "head_repository_id": repo_id}}
    prefix = f"/actions/runs/{run_id}"
    inventory = review_bundle.parse(actions.api_request(f"{prefix}/attempts/{attempt}/jobs?per_page=100"))
    jobs = inventory["jobs"]
    names = {job["name"] for job in jobs}
    require(len(jobs) == inventory["total_count"] == len({job["id"] for job in jobs})
            and len(jobs) == len(names) and required_jobs <= names, "missing or duplicate release jobs")
    for job in jobs:
        actions.verify_job_identity(context, job)
        require(job["status"] == "completed" and job["conclusion"] == "success",
                "release job did not succeed: " + job["name"])
    # GitHub lists all host outputs and sometimes older attempts for the same run.
    # Select only the requested attempt's unique, fully qualified artifact name.
    listing = review_bundle.parse(actions.api_request(f"{prefix}/artifacts?per_page=100"))
    require(len(listing["artifacts"]) == listing["total_count"], "incomplete release artifact inventory")
    selected = [item for item in listing["artifacts"] if item["name"] == name]
    artifact, = actions.validate_metadata(context, {name}, {"artifacts": selected,
                                                          "total_count": len(selected)})["artifacts"]
    raw = actions.download(artifact)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        require(len(entries) == len(members) and set(archive.namelist()) == members
                and all(review_bundle.safe_zip_member(entry, actions.LIMIT) for entry in entries),
                "unexpected release artifact members")
        directory.mkdir(parents=True, exist_ok=False)
        for entry in entries:
            (directory / entry.filename).write_bytes(archive.read(entry))


def verify_integration(args, tree, rows):
    receipt = review_bundle.parse((args.evidence / "integration/integration.json").read_bytes())
    expected = {"format": "encabulator-research-integration-v1", "status": "success",
                "candidate": args.candidate, "tree": tree, "run": args.integration,
                "attempt": args.integration_attempt, "staging_run": args.staging,
                "staging_attempt": args.staging_attempt}
    require(isinstance(receipt, dict) and all(receipt.get(key) == value for key, value in expected.items()),
            "integration receipt differs from the selected candidate, staging or attempt")
    packages = receipt.get("archives")
    require(isinstance(packages, list) and len(packages) == len(rows)
            and all(isinstance(row, dict) and isinstance(row.get("name"), str)
                    and type(row.get("bytes")) is int for row in packages)
            and {row["name"]: row for row in packages} == {
                name: {"name": name, "bytes": row["bytes"], "sha256": row["sha256"]}
                for name, row in rows.items()}, "integration archives differ from reviewed staging")
    # Keep case semantics in the same checker as the independently replayable candidate command.
    from replay_integration import validate_candidate
    validate_candidate(receipt, args.candidate, tree, args.evidence / "packages",
                       args.integration, args.integration_attempt)


def check_publication_tip(commit, core_sha256):
    tip = capture("gh", "api", f"repos/{REPOSITORY}/git/ref/heads/main", "--jq", ".object.sha")
    require(re.fullmatch("[0-9a-f]{40}", tip), "cannot determine the protected main tip")
    if tip != commit:
        # Cargo cannot replace an uploaded version. Resume only the identical release.
        require(indexed(CORE, core_sha256),
                "main advanced before publication. Restage and qualify its latest documentation")
        print("Resuming the previously uploaded core and its exact reviewed release", flush=True)


def record_pages(report):
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if not target:
        return
    with Path(target).open("a", encoding="utf-8") as out:
        print(f"## Registry documentation for `{report['commit']}`\n", file=out)
        print("| Package | CRATE.md SHA-256 |\n| --- | --- |", file=out)
        for row in report["order"]:
            name = row["name"]
            print(f"| [{name} {VERSION}](https://crates.io/crates/{name}/{VERSION}) "
                  f"| `{row['registryReadmeSha256']}` |", file=out)


def gate(args, *, tagging=False):
    commit = args.candidate
    require(re.fullmatch("[0-9a-f]{40}", commit) and capture("git", "rev-parse", "HEAD") == commit
            and os.environ.get("GITHUB_SHA") == commit and os.environ.get("GITHUB_REF") == "refs/heads/main"
            and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY, "wrong release candidate or ref")
    verify_tag(commit)
    staging = provider_run(args.staging, args.staging_attempt, "profile-packages.yml")
    qualification = provider_run(args.qualification, args.qualification_attempt, "production-qualification.yml")
    integration = provider_run(args.integration, args.integration_attempt, "research-integration.yml")
    require(staging["head_sha"] == commit and staging["event"] in {"push", "workflow_dispatch"}
            and qualification["event"] == "workflow_dispatch"
            and integration["event"] == "workflow_dispatch" and integration["head_sha"] == commit,
            "untrusted release evidence trigger")
    bundle = args.evidence / "packages"
    download_evidence(staging, f"optional-profile-summary-{commit}-{args.staging}-{args.staging_attempt}",
                      bundle, {DRY_RUN, "profile-package-summary.json",
                               "profile-package-footprints.json", *(f"{name}-{VERSION}.crate" for name in PACKAGES)},
                      {"Validate candidate release manifest", "Compare staged archives across hosts",
                       *(f"Staged profiles ({host})" for host in HOSTS)})
    download_evidence(qualification, f"production-v1-final-{args.qualification}-{args.qualification_attempt}",
                      args.evidence / "qualification", {"production-final.json"},
                      {*production_hosted.HOST_JOBS, production_hosted.FINAL_JOB})
    download_evidence(integration, f"research-integration-{commit}-{args.integration}-{args.integration_attempt}",
                      args.evidence / "integration", {"integration.json"}, {"Verify staged research candidate"})
    report = rehearse(bundle, commit, args.staging, str(staging["run_attempt"]))
    require((bundle / DRY_RUN).read_bytes() == (json.dumps(report, indent=2) + "\n").encode(),
            "hosted dry run differs from this checkout and staging attempt")
    review = json.loads((args.evidence / "qualification/production-final.json").read_bytes(),
                        object_pairs_hook=unique_fields)
    expected = production_hosted.run_context(qualification["id"], qualification["run_attempt"],
                                             qualification["repository"]["id"], qualification["head_sha"])
    require(review["kind"] == "production-hosted-technical-reconciliation"
            and review["provider_run"] == expected and review["trusted_verifier"]["commit"] == qualification["head_sha"]
            and review["candidate_commit"] == commit and review["candidate_tree"] == report["tree"]
            and review["provider_integrity"] == "HOST_ARTIFACT_DIGESTS_VERIFIED",
            "technical qualification did not cover this exact candidate tree and workflow attempt")
    rows = archives(args.evidence)
    core = rows[CORE]
    require(review["raw_compiler_rechecked"] is True
            and review["package_sha256"] == core["sha256"]
            and review["package_size_bytes"] == core["bytes"],
            "release archive differs from the independently qualified finite core")
    verify_integration(args, report["tree"], rows)
    if not tagging:
        check_publication_tip(commit, core["sha256"])
    record_pages(report)


def archives(evidence):
    bundle = evidence / "packages"
    records = json.loads((bundle / "profile-package-summary.json").read_bytes(), object_pairs_hook=unique_fields)["archives"]
    require(len(records) == len(PACKAGES) and {r["name"] for r in records} == set(PACKAGES),
            "expected all twelve distinct packages")
    rows = {r["name"]: r for r in records}
    for name, folder in PACKAGES.items():
        spec = toml(folder / "Cargo.toml")["package"]
        row = rows[name]
        filename = f"{name}-{VERSION}.crate"
        require((spec["name"], spec["version"], spec["publish"]) == (name, VERSION, ["crates-io"])
                and (row["version"], row["file"]) == (VERSION, filename)
                and row["bytes"] == (bundle / filename).stat().st_size
                and row["sha256"] == sha256(bundle / filename), f"candidate package mismatch for {name}")
    return rows


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.geturl(), response.read()


def indexed(name, checksum):
    url = f"https://index.crates.io/{name[:2]}/{name[2:4]}/{name}"
    for attempt in range(5):
        try:
            data = fetch(url)[1]
            break
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return False
            if error.code not in {429, 500, 502, 503, 504} or attempt == 4:
                raise
            time.sleep(10)
        except urllib.error.URLError:
            if attempt == 4:
                raise
            time.sleep(10)
    for line in data.splitlines():
        record = json.loads(line)
        if record["vers"] == VERSION:
            require(record["name"] == name and not record["yanked"] and record["cksum"] == checksum,
                    f"STOP: {name} {VERSION} is yanked or has different bytes in the registry")
            return True
    return False


def retry_delay(output):
    seconds = re.search(r"retry-after\s*[:=]\s*(\d+)", output, re.I)
    if seconds:
        return int(seconds[1]) + 3
    date = re.search(r"(?:try again after|retry-after:)\s*([A-Z][a-z]{2}, [^\n]*?GMT)", output, re.I)
    if date:
        return max(3, int((parsedate_to_datetime(date[1]) - datetime.now(timezone.utc)).total_seconds()) + 3)
    return 610


def dry_run_archives(work, filename):
    """Return every archive a publish dry run left behind.

    Cargo 1.85 writes it to package/ in the target directory, and Cargo 1.100 to package/tmp-crate/.
    """
    found = [path for path in (Path(work) / "package" / "tmp-crate" / filename, Path(work) / "package" / filename)
             if path.is_file()]
    require(found, f"the registry dry run left no archive named {filename}")
    return found


def publish(evidence):
    rows = archives(evidence)
    token = os.environ.pop("CARGO_REGISTRY_TOKEN", None)
    require(token, "missing CARGO_REGISTRY_TOKEN in the release job")
    with tempfile.TemporaryDirectory() as work:
        env = {**os.environ, "CARGO_TARGET_DIR": work, "CARGO_TERM_COLOR": "never"}
        for name, folder in PACKAGES.items():
            row = rows[name]
            if indexed(name, row["sha256"]):
                print(f"Confirmed previously published {name} {VERSION}", flush=True)
                continue
            command = ["cargo", TOOLCHAIN, "publish", "--locked", "--registry", "crates-io",
                       "--manifest-path", str(folder / "Cargo.toml")]
            subprocess.run([*command, "--dry-run"], cwd=ROOT, env=env, check=True)
            for actual in dry_run_archives(work, row["file"]):
                require(sha256(actual) == row["sha256"], f"registry dry-run differs from reviewed bytes for {name}")
            deadline = time.monotonic() + 5400
            while True:
                result = subprocess.run(command, cwd=ROOT, env={**env, "CARGO_REGISTRY_TOKEN": token},
                                        capture_output=True, text=True)
                # Never emit the credential, including errors from the registry client.
                output = (result.stdout + result.stderr).replace(token, "[redacted]")
                print(output, flush=True)
                if result.returncode == 0:
                    break
                # A client error after upload may already have reserved this immutable version.
                if indexed(name, row["sha256"]):
                    break
                if "429" not in output and "too many requests" not in output.lower():
                    raise ValueError(f"{name} publish failed; rerun after resolving the reported error")
                delay = retry_delay(output)
                require(time.monotonic() + delay <= deadline, "rate-limit deadline exceeded; resume this release")
                print(f"Waiting {delay}s for the registry rate limit", flush=True)
                time.sleep(delay)
                if indexed(name, row["sha256"]):
                    break
            for attempt in range(61):
                if indexed(name, row["sha256"]):
                    print(f"Verified public checksum for {name}", flush=True)
                    break
                require(attempt < 60, f"{name} not visible after upload; resume to reconcile")
                time.sleep(10)


def library_name(package):
    manifest = toml(PACKAGES[package] / "Cargo.toml")
    return manifest.get("lib", {}).get("name", package.replace("-", "_"))


def registry_manifest():
    # Keep both core generations available alongside the staged consumer's library names.
    aliases = {CORE: "successor", CORE + "-proof-verifier": "proof"}
    manifest = '[package]\nname="registry-consumer"\nversion="0.0.0"\nedition="2021"\n[dependencies]\n'
    manifest += 'legacy = { package = "riemann-encabulator", version = "=1.0.0-rc.1" }\n'
    for name in PACKAGES:
        alias = aliases.get(name, library_name(name))
        manifest += f'{alias} = {{ package = "{name}", version = "={VERSION}" }}\n'
    return manifest


def installed_clis(app, prefix, env):
    for suffix, binary in (("proof-verifier", "encabulator-proof-verifier"), ("analytic-core", "analytic-core")):
        subprocess.run(["cargo", TOOLCHAIN, "install", "--locked", "--root", str(prefix),
                        "--version", "=" + VERSION, "--bin", binary, CORE + "-" + suffix],
                       cwd=app, env=env, check=True)
    subprocess.run(["node", str(ROOT / "verification/check_rust_proof_verifier.mjs"),
                    str(prefix / "bin/encabulator-proof-verifier")], cwd=ROOT, env=env, check=True)
    for request, answer in [
        (["trace-rank", "3", "9", "84", "1", "9"], "3"),
        (["psd-budget", "5", "3", "2"], "1"),
        (["signed-comb", "8", "16"], "1"),
        (["signed-comb", "8", "17"], "0"),
        (["hidden-rank", "4", "1", "3", "12", "84"], "3"),
        (["hidden-rank", "4", "1", "3", "12", "83"], "-1"),
    ]:
        require(capture(str(prefix / "bin/analytic-core"), *request, cwd=app, env=env) == answer,
                f"installed analytic decision mismatch for {request}")


def smoke(evidence):
    rows = archives(evidence)
    for name in PACKAGES:
        require(indexed(name, rows[name]["sha256"]), f"{name} missing from crates.io")
    with tempfile.TemporaryDirectory() as work:
        app = Path(work) / "consumer"
        (app / "src").mkdir(parents=True)
        (app / "Cargo.toml").write_text(registry_manifest())
        (app / "src/main.rs").write_bytes(consumer_source())
        (app / "tests").mkdir()
        (app / "tests/both_generations.rs").write_text("""
#[test]
fn both_cores_and_verifier_are_usable_together() {
    use legacy::rational::Rational as Old;
    use successor::rational::Rational as New;
    let old = Old::new(1, 2).unwrap().checked_add(Old::new(1, 3).unwrap()).unwrap();
    let new = New::new(1, 2).unwrap().checked_add(New::new(1, 3).unwrap()).unwrap();
    assert_eq!(old, Old::new(5, 6).unwrap());
    assert_eq!(new, New::new(5, 6).unwrap());
    assert!(proof::default_policy().is_object());
}
""")
        # A fresh Cargo home prevents path patches and repository registry substitutions.
        env = {**os.environ, "CARGO_HOME": str(Path(work) / "cargo"), "CARGO_TARGET_DIR": str(Path(work) / "target")}
        subprocess.run(["cargo", TOOLCHAIN, "generate-lockfile"], cwd=app, env=env, check=True)
        packages = toml(app / "Cargo.lock")["package"]
        public = {p["name"]: p for p in packages if p.get("source") == REGISTRY}
        require(all(public[name]["version"] == VERSION and public[name]["checksum"] == row["sha256"]
                    for name, row in rows.items())
                and public["riemann-encabulator"]["version"] == "1.0.0-rc.1", "public consumer closure mismatch")
        subprocess.run(["cargo", TOOLCHAIN, "test", "--locked"], cwd=app, env=env, check=True)
        subprocess.run(["cargo", TOOLCHAIN, "run", "--locked"], cwd=app, env=env, check=True)
        installed_clis(app, Path(work) / "tools", env)
    pending = set(PACKAGES)
    deadline = time.monotonic() + 2700
    while pending:
        for name in sorted(pending):
            library = library_name(name)
            url = f"https://docs.rs/{name}/{VERSION}/{library}/index.html"
            try:
                final_url, data = fetch(url)
                if final_url.startswith(url.rsplit("/", 1)[0] + "/") and b'content="rustdoc"' in data:
                    pending.remove(name)
            except urllib.error.HTTPError as error:
                if error.code not in {404, 429, 500, 502, 503, 504}:
                    raise
            except urllib.error.URLError:
                pass
        if pending:
            require(time.monotonic() < deadline, "docs.rs still pending: " + ", ".join(sorted(pending)))
            time.sleep(30)


def verify_tag(commit):
    tag = "v" + VERSION
    refs = capture("git", "ls-remote", "--tags", f"https://github.com/{REPOSITORY}.git",
                   "refs/tags/" + tag, "refs/tags/" + tag + "^{}").splitlines()
    targets = {ref: sha for sha, ref in (line.split() for line in refs)}
    if targets:
        require(targets.get("refs/tags/" + tag + "^{}", targets["refs/tags/" + tag]) == commit,
                "existing release tag points to another revision")
    return bool(targets)


def release(args):
    # The release job uses a fresh runner. Reauthenticate every receipt before any tag mutation.
    gate(args, tagging=True)
    rows = archives(args.evidence)
    commit = capture("git", "rev-parse", "HEAD")
    require(commit == args.candidate == os.environ.get("GITHUB_SHA"), "wrong release commit")
    current = compatibility()["current"]
    title = f"Riemann Encabulator {VERSION} and MCP {current['mcp']}"
    tag = "v" + VERSION
    if not verify_tag(commit):
        subprocess.run(["gh", "api", "--method", "POST", f"repos/{REPOSITORY}/git/refs",
                        "-f", "ref=refs/tags/" + tag, "-f", "sha=" + commit, "--silent"], check=True)
    require(verify_tag(commit), "could not confirm release tag")
    source = f"https://github.com/{REPOSITORY}/blob/{commit}"
    lines = [f"## {title}", "",
             f"[Changes and replay instructions]({source}/docs/{LABEL.upper()}.md)", "",
             "- Enforce the same coefficient budgets and sparse entry grammar during independent replay.",
             "- Preserve exact results for extreme chain shifts, canceling atoms and reversed Pick samples.",
             "- Compare all seven Linux programs against a clean rebuild in a different directory.", "",
             f"**$B_8(81)=5$.** Both [issue 84](https://github.com/{REPOSITORY}/issues/84) witnesses "
             "have five-term integral fillings over the base field. Neither admits a shorter filling "
             "over the algebraic closure. "
             f"[Read the proof and replay the census]({source}/docs/ISSUE-84.md).", "",
             f"- Certify [spectral sequence pages over prime fields]({source}/docs/SOLVER_HOMOLOGICAL.md).",
             f"- Replay larger [integral Schur and Smith calculations]({source}/docs/INTEGRAL-COMPRESSION.md).",
             "- Check bounded affine support searches with independent exclusion certificates.", "",
             f"Pair [MCP {current['mcp']}]({source}/companions/mcp/README.md) with native worker "
             f"{current['native']} and solver {current['solver']}. Use the "
             f"[Python proof SDK {current['proof_sdk']}]({source}/companions/python-sdk/README.md) for review. "
             f"Pin the [twelve Rust crates]({source}/verification/{RELEASE.name}) to `={VERSION}`.", "",
             f"The twelve Rust packages from `{commit}` passed registry consumer and documentation checks.", "",
             f"[Archive rehearsal](https://github.com/{REPOSITORY}/actions/runs/{args.staging}/attempts/{args.staging_attempt}) · "
             f"[Production qualification](https://github.com/{REPOSITORY}/actions/runs/{args.qualification}/attempts/{args.qualification_attempt}) · "
             f"[Research integration](https://github.com/{REPOSITORY}/actions/runs/{args.integration}/attempts/{args.integration_attempt})",
             "", "| Crate | Reviewed and published SHA-256 |", "| --- | --- |"]
    for name in PACKAGES:
        lines.append(f"| [{name}](https://crates.io/crates/{name}/{VERSION}) | `{rows[name]['sha256']}` |")
    with tempfile.TemporaryDirectory() as work:
        notes = Path(work) / "notes.md"
        notes.write_text("\n".join(lines) + "\n", encoding="utf-8")
        # A failed run can resume after creating the immutable tag or the release.
        info = subprocess.run(["gh", "release", "view", tag, "--repo", REPOSITORY,
                               "--json", "isDraft,isPrerelease,tagName,body"], capture_output=True, text=True)
        if info.returncode == 0:
            row = json.loads(info.stdout)
            require(row["isPrerelease"] and not row["isDraft"] and row["tagName"] == tag
                    and all(entry["sha256"] in row["body"] for entry in rows.values()),
                    "existing release differs from the verified prerelease")
        else:
            subprocess.run(["gh", "release", "create", tag, "--repo", REPOSITORY, "--verify-tag",
                            "--prerelease", "--title", title,
                            "--notes-file", str(notes)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["gate", "publish", "smoke", "release"])
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--candidate")
    parser.add_argument("--staging")
    parser.add_argument("--staging-attempt")
    parser.add_argument("--qualification")
    parser.add_argument("--qualification-attempt")
    parser.add_argument("--integration")
    parser.add_argument("--integration-attempt")
    args = parser.parse_args()
    if args.command in {"gate", "release"} and not all((args.candidate, args.staging, args.staging_attempt,
                                                       args.qualification, args.qualification_attempt,
                                                       args.integration, args.integration_attempt)):
        parser.error("gate and release require the candidate and all three reviewed run IDs and attempts")
    if args.command == "gate":
        gate(args)
    elif args.command == "publish":
        publish(args.evidence)
    elif args.command == "smoke":
        smoke(args.evidence)
    else:
        release(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(str(exc))
