"""Publish the eight reconciled archives from a protected, qualified main revision."""

import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
CORE = "riemann-encabulator-2"
VERSION = "2.0.0-alpha.1"
TOOLCHAIN = "+1.85.1"
REPOSITORY = "HMarcusWH/Riemann-Encabulator-2"
PROFILES = ("integer-lattice", "arbitrary-precision", "exact-complex", "finite-combinatorics",
            "validated-real", "multivariate")
PACKAGES = {CORE: ROOT, **{CORE + "-" + p: ROOT / "profiles" / p for p in PROFILES[:2]},
            CORE + "-proof-verifier": ROOT / "companions/proof-verifier",
            **{CORE + "-" + p: ROOT / "profiles" / p for p in PROFILES[2:]}}
USER_AGENT = f"Encabulator-release (https://github.com/{REPOSITORY})"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def capture(*args, cwd=ROOT, env=None):
    return subprocess.check_output(args, cwd=cwd, env=env, text=True).strip()


def provider_run(run_id, filename):
    require(run_id.isdigit() and int(run_id) > 0, "invalid workflow run ID")
    response = json.loads(capture("gh", "api", f"repos/{REPOSITORY}/actions/runs/{run_id}"))
    require(str(response["id"]) == run_id and response["repository"]["full_name"] == REPOSITORY
            and response["head_repository"]["full_name"] == REPOSITORY and response["head_branch"] == "main"
            and response["path"] == ".github/workflows/" + filename
            and response["status"] == "completed" and response["conclusion"] == "success",
            f"{filename} must be a successful run on main in {REPOSITORY}")
    return response


def gate(args):
    commit = args.candidate
    require(re.fullmatch("[0-9a-f]{40}", commit) and capture("git", "rev-parse", "HEAD") == commit
            and os.environ.get("GITHUB_SHA") == commit and os.environ.get("GITHUB_REF") == "refs/heads/main"
            and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY, "wrong release candidate or ref")
    verify_tag(commit)
    staging = provider_run(args.staging, "profile-packages.yml")
    qualification = provider_run(args.qualification, "production-qualification.yml")
    require(staging["head_sha"] == commit and staging["event"] in {"push", "workflow_dispatch"}
            and qualification["event"] == "workflow_dispatch", "untrusted rehearsal/qualification trigger")
    destinations = (
        (staging, f"optional-profile-summary-{commit}-{args.staging}-{staging['run_attempt']}", "packages"),
        (qualification, f"production-v1-final-{args.qualification}-{qualification['run_attempt']}", "qualification"),
    )
    for row, name, subdir in destinations:
        subprocess.run(["gh", "run", "download", str(row["id"]), "--repo", REPOSITORY,
                        "--name", name, "--dir", str(args.evidence / subdir)], check=True)
    review = json.loads((args.evidence / "qualification/production-final.json").read_bytes())
    require(review["kind"] == "production-hosted-technical-reconciliation"
            and review["candidate_commit"] == commit and review["candidate_tree"] == capture("git", "rev-parse", "HEAD^{tree}")
            and review["provider_integrity"] == "HOST_ARTIFACT_DIGESTS_VERIFIED",
            "technical qualification did not cover this exact candidate tree")
    summary = json.loads((args.evidence / "packages/profile-package-summary.json").read_bytes())
    require(summary["commit"] == commit and str(summary["run"]) == args.staging
            and str(summary["attempt"]) == str(staging["run_attempt"]), "staging run identities differ")
    core = archives(args.evidence)[CORE]
    require(review["raw_compiler_rechecked"] is True
            and review["package_sha256"] == core["sha256"]
            and review["package_size_bytes"] == core["bytes"],
            "release archive differs from the independently qualified finite core")


def archives(evidence):
    bundle = evidence / "packages"
    records = json.loads((bundle / "profile-package-summary.json").read_bytes())["archives"]
    require(len(records) == len(PACKAGES) and {r["name"] for r in records} == set(PACKAGES),
            "expected all eight distinct packages")
    rows = {r["name"]: r for r in records}
    for name, folder in PACKAGES.items():
        spec = tomllib.loads((folder / "Cargo.toml").read_text())["package"]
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
            actual = Path(work) / "package" / row["file"]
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


def smoke(evidence):
    rows = archives(evidence)
    for name in PACKAGES:
        require(indexed(name, rows[name]["sha256"]), f"{name} missing from crates.io")
    with tempfile.TemporaryDirectory() as work:
        app = Path(work) / "consumer"
        (app / "src").mkdir(parents=True)
        deps = {"legacy": ("riemann-encabulator", "1.0.0-rc.1"), "successor": (CORE, VERSION),
                "proof": (CORE + "-proof-verifier", VERSION)}
        for profile in PROFILES:
            # Use the same import names as the repository's tested downstream example.
            alias = tomllib.loads((PACKAGES[CORE + "-" + profile] / "Cargo.toml").read_text())
            library = alias.get("lib", {}).get("name", (CORE + "-" + profile).replace("-", "_"))
            deps[library] = (CORE + "-" + profile, VERSION)
        manifest = '[package]\nname="registry-consumer"\nversion="0.0.0"\nedition="2021"\n[dependencies]\n'
        manifest += "".join(f'{key} = {{ package = "{name}", version = "={version}" }}\n'
                            for key, (name, version) in deps.items())
        (app / "Cargo.toml").write_text(manifest)
        probe = (ROOT / "verification/profile_package_consumer.rs").read_text()
        (app / "src/main.rs").write_text(probe)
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
        packages = tomllib.loads((app / "Cargo.lock").read_text())["package"]
        public = {p["name"]: p for p in packages if p.get("source") == "registry+https://github.com/rust-lang/crates.io-index"}
        require(all(public[name]["checksum"] == row["sha256"] for name, row in rows.items())
                and public["riemann-encabulator"]["version"] == "1.0.0-rc.1", "public consumer closure mismatch")
        subprocess.run(["cargo", TOOLCHAIN, "test", "--locked"], cwd=app, env=env, check=True)
        subprocess.run(["cargo", TOOLCHAIN, "run", "--locked"], cwd=app, env=env, check=True)
        prefix = Path(work) / "tools"
        subprocess.run(["cargo", TOOLCHAIN, "install", "--locked", "--root", str(prefix),
                        "--version", "=" + VERSION, CORE + "-proof-verifier"], cwd=app, env=env, check=True)
        subprocess.run(["node", str(ROOT / "verification/check_rust_proof_verifier.mjs"),
                        str(prefix / "bin/encabulator-proof-verifier")], cwd=ROOT, env=env, check=True)
    pending = set(PACKAGES)
    deadline = time.monotonic() + 2700
    while pending:
        for name in sorted(pending):
            manifest = tomllib.loads((PACKAGES[name] / "Cargo.toml").read_text())
            library = manifest.get("lib", {}).get("name", name.replace("-", "_"))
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
    rows = archives(args.evidence)
    commit = capture("git", "rev-parse", "HEAD")
    require(commit == args.candidate == os.environ.get("GITHUB_SHA"), "wrong release commit")
    tag = "v" + VERSION
    if not verify_tag(commit):
        subprocess.run(["gh", "api", "--method", "POST", f"repos/{REPOSITORY}/git/refs",
                        "-f", "ref=refs/tags/" + tag, "-f", "sha=" + commit, "--silent"], check=True)
    require(verify_tag(commit), "could not confirm release tag")
    lines = [f"Riemann Encabulator {VERSION}", "",
             "The eight Rust packages below passed registry installation and documentation checks.",
             "", f"Source commit: `{commit}`.", "",
             f"[Archive rehearsal](https://github.com/{REPOSITORY}/actions/runs/{args.staging}) · "
             f"[Production qualification](https://github.com/{REPOSITORY}/actions/runs/{args.qualification})",
             "", "| Crate | Reviewed and published SHA-256 |", "| --- | --- |"]
    for name in PACKAGES:
        lines.append(f"| [{name}](https://crates.io/crates/{name}/{VERSION}) | `{rows[name]['sha256']}` |")
    with tempfile.TemporaryDirectory() as work:
        notes = Path(work) / "notes.md"
        notes.write_text("\n".join(lines) + "\n")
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
                            "--prerelease", "--title", f"Riemann Encabulator {VERSION}",
                            "--notes-file", str(notes)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["gate", "publish", "smoke", "release"])
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--candidate")
    parser.add_argument("--staging")
    parser.add_argument("--qualification")
    args = parser.parse_args()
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
