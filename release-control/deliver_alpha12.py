"""Attach reviewed alpha.12 artifacts after publication and audit anonymous downloads."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
REPO = "HMarcusWH/Riemann-Encabulator-2"
WEB = f"https://github.com/{REPO}"
API = f"https://api.github.com/repos/{REPO}"
COMMIT = "9f10857a158088fe0bf6ec92f1fdf58dbdb9749c"
TREE = "607fd89a741feb6d2c576e540e3da3b396fd8574"
VERSION = "2.0.0-alpha.12"
TAG = "v" + VERSION
MCP = "encabulator-mcp-0.10.0.zip"
FULL = "encabulator-full-linux-x86_64-0.10.0.zip"
WHEEL = "riemann_encabulator_mcp-0.10.0-py3-none-any.whl"
SDIST = "riemann_encabulator_mcp-0.10.0.tar.gz"
SDK = "solver-sdk.zip"
SUMS = "SHA256SUMS"
# Downloads are the original Linux artifacts, even if a different host needed a retry.
ARCHIVES = {
    "encabulator-mcp-0.10.0.zip": [
        18196263795,
        52642436998,
        "encabulator-mcp",
        "54c998d3b8870b6421d814688791522f8b26a97c5d7cadc40ff00c507e78ee8d"
    ],
    "encabulator-full-linux-x86_64-0.10.0.zip": [
        18197232032,
        52642436998,
        "encabulator-full-linux-x86_64",
        "434fa5ab048c838246cc1f8c4235f23662360b335c62723af5361271a29546ab"
    ],
    "solver-sdk.zip": [
        18198005748,
        52642437142,
        "encabulator-solver-sdk",
        "228ba757c1c9ca3be6b5cf858639ccbebb25d42c54e1420977d7186c33055e6b"
    ]
}
PINS = {
    "encabulator-mcp-0.10.0.zip": "54c998d3b8870b6421d814688791522f8b26a97c5d7cadc40ff00c507e78ee8d",
    "encabulator-full-linux-x86_64-0.10.0.zip": "434fa5ab048c838246cc1f8c4235f23662360b335c62723af5361271a29546ab",
    "solver-sdk.zip": "2cf39f200deca77bae1d3cdf5fa56f0428895c5e4fab2d9c9a28f5ff06759ef4",
    "solver-sdk.zip.sha256": "c127cf2b691c6f9f45a3a0985af5d3beead28722c2d4003b5666bebc7a44ff46",
    "riemann_encabulator_mcp-0.10.0-py3-none-any.whl": "c902e9c3654fdbc3e3c9d6e150bcc0c7fa019e6105e99b3fa7c59260c3036e3c",
    "riemann_encabulator_mcp-0.10.0.tar.gz": "51264c8201489eb79f085af18d3e2b8daf7890276e657fd878bb1b4d295e4f58",
    "SHA256SUMS": "47bffd7eca06d9f110e8a2d3b8cec7a2ee78f8ad94c44a919f500af0f4cf9706"
}
ATTEMPTS = {"staging": 52642437061, "qualification": 52644061176, "integration": 52643713141}


def need(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(data):
    return sha256(data).hexdigest()


def read(name):
    return json.loads((HERE / name).read_bytes())


def check_inputs():
    authorized = read("publisher-inputs.json")
    need(authorized["candidate"] == COMMIT and authorized["release_approved"] is True, "wrong decision")
    for key, run in ATTEMPTS.items():
        need(str(authorized[key + "_run"]) == str(run) and str(authorized[key + "_attempt"]) == "1", key)
    local = read("local-linux-audit.json")
    need((local["commit"], local["tree"], local["version"]) == (COMMIT, TREE, VERSION), "wrong audit")
    rows = {r["name"]: r["sha256"] for r in local["order"]}
    need(len(rows) == len(local["order"]) == 12, "wrong crate count")
    return rows


def sums():
    return "".join(f"{PINS[k]}  {k}\n" for k in sorted(PINS) if k != SUMS).encode("ascii")


def validate(files):
    need({k: digest(v) for k, v in files.items()} == PINS, "artifact hash mismatch")
    need(files[SUMS] == sums(), "wrong SHA256SUMS")
    need(files[SDK + ".sha256"] == f"{PINS[SDK]}  {SDK}\n".encode(), "wrong SDK checksum")
    with ZipFile(BytesIO(files[MCP])) as z:
        need(sorted(z.namelist()) == sorted([WHEEL, SDIST, "install.py", SUMS]), "MCP contents")
        need(z.read(WHEEL) == files[WHEEL] and z.read(SDIST) == files[SDIST], "wheel or sdist")
        installer = z.read("install.py")
        need(z.read(SUMS) == "".join(f"{digest(z.read(k))}  {k}\n" for k in
                                      (WHEEL, SDIST, "install.py")).encode(), "inner sums")
    with ZipFile(BytesIO(files[FULL])) as z:
        bundle = json.loads(z.read("bundle.json"))
        need(bundle["revision"] == COMMIT and bundle["machine"] == "x86_64", "wrong Linux bundle")
        need(z.read("install.py") == installer and len(bundle["sha256"]) == 9, "bundle files")
        need(sorted(z.namelist()) == sorted([*bundle["sha256"], "bundle.json"]), "bundle entries")
        for path, pin in bundle["sha256"].items():
            need(digest(z.read(path)) == pin, path)
    with ZipFile(BytesIO(files[SDK])) as z:
        sdk = json.loads(z.read("CONTENTS.json"))
        need(sdk["version"] == VERSION and len(sdk["files"]) == 343, "wrong SDK version or count")
        need(sorted(z.namelist()) == sorted([*sdk["files"], "CONTENTS.json"]), "SDK entries")
        for path, pin in sdk["files"].items():
            need(digest(z.read(path)) == pin, path)


def assemble(raw):
    for k, (_, _, _, pin) in ARCHIVES.items():
        need(digest(raw[k]) == pin, "unreviewed CI artifact " + k)
    files = {MCP: raw[MCP], FULL: raw[FULL], SUMS: sums()}
    with ZipFile(BytesIO(raw[MCP])) as z:
        files.update({p: z.read(p) for p in (WHEEL, SDIST)})
    with ZipFile(BytesIO(raw[SDK])) as z:
        need(sorted(z.namelist()) == [SDK, SDK + ".sha256"], "SDK envelope")
        files.update({p: z.read(p) for p in z.namelist()})
    validate(files)
    return files


def gh(*args, data=None):
    return subprocess.check_output(["gh", *args], input=data, timeout=150)


def api(path):
    return json.loads(gh("api", f"repos/{REPO}/{path}"))


def artifact(artifact_id, run_id, name, pin):
    path = f"actions/artifacts/{artifact_id}"
    row = api(path)
    run = row["workflow_run"]
    need(row["id"] == artifact_id and row["name"] == f"{name}-{COMMIT}" and not row["expired"]
         and row["digest"] == "sha256:" + pin and run["id"] == run_id and run["head_sha"] == COMMIT
         and run["head_branch"] == "main" and run["head_repository_id"] == run["repository_id"] == 1481027583,
         "wrong artifact origin " + name)
    return gh("api", f"repos/{REPO}/{path}/zip")


def check_release(ref, release, crates, complete=False):
    need(ref["object"]["type"] == "commit" and ref["object"]["sha"] == COMMIT, "wrong tag")
    body = release["body"]
    need(release["tag_name"] == TAG and release["prerelease"] and not release["draft"]
         and COMMIT in body and all(pin in body for pin in crates.values())
         and all(f"/runs/{run}/attempts/1" in body for run in ATTEMPTS.values()), "wrong prerelease")
    assets = {x["name"]: x for x in release["assets"]}
    need(len(assets) == len(release["assets"]) and assets.keys() <= PINS.keys(), "unexpected assets")
    for name, row in assets.items():
        need(row["state"] == "uploaded" and row["digest"] == "sha256:" + PINS[name]
             and row["browser_download_url"] == f"{WEB}/releases/download/{TAG}/{name}", name)
    if complete:
        need(assets.keys() == PINS.keys(), "missing assets")
    return assets


def deliver(crates):
    need(os.environ["GITHUB_REPOSITORY"] == REPO and os.environ["GITHUB_EVENT_NAME"] == "push"
         and os.environ["GITHUB_REF"] == "refs/heads/release-control/alpha12-qualify-9f10857a"
         and os.environ["GITHUB_RUN_ATTEMPT"] == "1", "wrong delivery context")
    rid, attempt = int(os.environ["PUBLISHER_RUN"]), int(os.environ["PUBLISHER_ATTEMPT"])
    run = api(f"actions/runs/{rid}")
    need(run["id"] == rid and run["run_attempt"] == attempt and run["status"] == "completed"
         and run["conclusion"] == "success" and run["event"] == "workflow_dispatch"
         and run["path"] == ".github/workflows/publish-crates.yml" and run["head_sha"] == COMMIT
         and run["head_branch"] == "main" and run["repository"]["full_name"] == REPO
         and run["head_repository"]["full_name"] == REPO, "publisher identity or status")
    files = assemble({k: artifact(*row) for k, row in ARCHIVES.items()})
    notes = (HERE / "RELEASE_NOTES.md").read_text().strip()
    need(bool(notes), "empty notes")
    ref = api(f"git/ref/tags/{TAG}")
    before = api(f"releases/tags/{TAG}")
    assets = check_release(ref, before, crates)
    with tempfile.TemporaryDirectory() as tmp:
        # Never clobber an asset. Resume only if every existing digest matches.
        for name, data in files.items():
            if name not in assets:
                path = Path(tmp) / name
                path.write_bytes(data)
                gh("release", "upload", TAG, str(path), "--repo", REPO)
                print("Attached", name, PINS[name], flush=True)
    after = api(f"releases/tags/{TAG}")
    check_release(api(f"git/ref/tags/{TAG}"), after, crates, complete=True)
    need(after["id"] == before["id"] and after["body"] == before["body"], "prerelease changed")
    body = after["body"]
    if notes not in body:
        extended = body + ("\n" if body.endswith("\n") else "\n\n") + notes + "\n"
        gh("api", "--method", "PATCH", f"repos/{REPO}/releases/{after['id']}", "--input", "-",
           data=json.dumps({"body": extended}).encode())
    final = api(f"releases/tags/{TAG}")
    need(final["body"].startswith(body.rstrip()) and final["body"].count(notes) == 1, "notes mismatch")
    check_release(api(f"git/ref/tags/{TAG}"), final, crates, complete=True)


def fetch(url):
    """Use public URLs only. No GitHub token or authenticated HTTP session."""
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "RE2-public-release-check/1.1",
                                                            "Cache-Control": "no-cache"})
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read(64 * 1024 * 1024)
        except urllib.error.URLError:
            if attempt == 4:
                raise
            time.sleep(4 * (attempt + 1))


def public_assets(crates, run_dir):
    ref = json.loads(fetch(f"{API}/git/ref/tags/{TAG}"))
    notes = (HERE / "RELEASE_NOTES.md").read_text().strip()
    for attempt in range(6):
        release = json.loads(fetch(f"{API}/releases/tags/{TAG}"))
        if release["body"].count(notes) == 1 and len(release["assets"]) == len(PINS):
            break
        time.sleep(5)
    assets = check_release(ref, release, crates, complete=True)
    need(release["body"].count(notes) == 1, "public notes")
    files, rows = {}, []
    for name in sorted(assets):
        row = assets[name]
        data = fetch(row["browser_download_url"])
        need(row["size"] == len(data) and digest(data) == PINS[name], name)
        files[name] = data
        (run_dir / name).write_bytes(data)
        rows.append({k: row[k] for k in ("name", "browser_download_url", "size", "digest")})
        print("Verified", name, PINS[name], flush=True)
    validate(files)
    return release["published_at"], rows


def public_registry(registry, crates, work):
    need(registry.VERSION == VERSION and set(registry.PACKAGES) == set(crates), "manifest mismatch")
    rows = []
    for name, pin in crates.items():
        index = fetch(f"https://index.crates.io/{name[:2]}/{name[2:4]}/{name}")
        record, = (r for r in map(json.loads, index.splitlines()) if r["vers"] == VERSION)
        need(record["name"] == name and not record["yanked"] and record["cksum"] == pin, name)
        data = fetch(f"https://static.crates.io/crates/{name}/{name}-{VERSION}.crate")
        need(digest(data) == pin, name)
        url = f"https://docs.rs/{name}/{VERSION}/{registry.library_name(name)}/index.html"
        need(b'content="rustdoc"' in fetch(url), url)
        rows.append(dict(name=name, sha256=pin, bytes=len(data), index_checksum=record["cksum"],
                         yanked=record["yanked"], rustdoc=url))
        print("Verified", name, pin, flush=True)
    # Rebuild the publisher's consumer from the public registry with an empty Cargo home.
    app = work / "consumer"
    (app / "src").mkdir(parents=True)
    (app / "Cargo.toml").write_text(registry.registry_manifest())
    (app / "src/main.rs").write_bytes(registry.consumer_source())
    env = dict(os.environ, CARGO_HOME=str(work / "cargo"), CARGO_TARGET_DIR=str(work / "consumer-target"))
    subprocess.run(["cargo", "generate-lockfile"], cwd=app, env=env, check=True, timeout=180)
    locked = {p["name"]: p for p in registry.toml(app / "Cargo.lock")["package"]
              if p.get("source") == registry.REGISTRY}
    need(all(locked[k]["version"] == VERSION and locked[k]["checksum"] == v for k, v in crates.items()),
         "registry consumer used different bytes")
    subprocess.run(["cargo", "run", "--locked"], cwd=app, env=env, check=True, timeout=600)
    return rows


def installed(run_dir):
    for archive, folder in ((MCP, "mcp"), (FULL, "bundle"), (SDK, "sdk")):
        with ZipFile(run_dir / archive) as z:
            z.extractall(run_dir / folder)
    rebuilt = run_dir / "rebuilt"
    subprocess.run([sys.executable, "-IB", "-m", "pip", "wheel", "--no-cache-dir",
                    "--no-deps", "--wheel-dir", rebuilt, run_dir / SDIST],
                   cwd=run_dir, check=True, timeout=360)
    with ZipFile(run_dir / WHEEL) as original, ZipFile(rebuilt / WHEEL) as generated:
        need(len(set(original.namelist())) == len(original.namelist()) == len(generated.namelist())
             and sorted(original.namelist()) == sorted(generated.namelist())
             and all(original.read(f) == generated.read(f) for f in original.namelist()),
             "rebuilding the source distribution changed the wheel")
        wheel_count = len(original.namelist())
        print("Rebuilt wheel entries checked", wheel_count, flush=True)
    full, reviewer = run_dir / "full", run_dir / "reviewer"
    subprocess.run([sys.executable, "-IB", "install.py", "--wheel", WHEEL, "--dest", reviewer],
                   cwd=run_dir / "mcp", check=True, timeout=300)
    subprocess.run([sys.executable, "-IB", "install.py", "--bundle", ".", "--dest", full],
                   cwd=run_dir / "bundle", check=True, timeout=900)
    test = json.loads((full / "self-test.json").read_bytes())
    need(test["tools"] == len(set(test["passed"])) == 157 and test["unavailable"] == {} and test["ready"],
         "incomplete public installation")
    need(test["server"]["version"] == "0.10.0", "MCP version")
    names = set(test["passed"])
    profile_counts = {"full": len(names)}
    for profile, count in (("solver-composition", 12), ("solver", 9), ("linear", 27),
                           ("laws", 30), ("analysis", 27), ("formal", 18)):
        result = json.loads(subprocess.check_output(
            [full / "venv/bin/encabulator-mcp", "--profile", profile, "--check-full"],
            cwd=run_dir, timeout=360))
        need(result["server"]["version"] == "0.10.0" and result["ready"]
             and result["tools"] == len(result["passed"]) == len(set(result["passed"])) == count
             and not result["unavailable"], profile)
        profile_counts[profile] = count
        names.update(result["passed"])
    need(len(names) == 160 and "shtuka" in names, "incomplete catalogue")
    print("Verified installed profiles", profile_counts, flush=True)
    subprocess.run([full / "venv/bin/encabulator-mcp", "--example", "core_replay"],
                   cwd=run_dir, check=True, timeout=120)
    # Use the compiler provisioned from the pinned release. The wheel reviewer has no producer.
    lean = Path(json.loads((full / "venv/encabulator.json").read_bytes())["ENCABULATOR_LEAN"])
    python = reviewer / "venv/bin/python"
    need(lean.is_file() and not (reviewer / "venv/encabulator.json").exists(), "reviewer environment")
    app = run_dir / "sdk/application"
    env = {k: v for k, v in os.environ.items() if not k.startswith("ENCABULATOR_")}
    env["CARGO_TARGET_DIR"] = str(run_dir / "sdk-target")
    subprocess.run(["cargo", "fetch", "--locked"], cwd=app, env=env, check=True, timeout=180)
    result = subprocess.check_output(["cargo", "run", "--release", "--locked", "--offline", "--",
                                      python, lean], cwd=app, env=env, text=True, timeout=660).strip()
    need("External Rust application verified F2 in Lean and replayed the same receipt." in result,
         "missing SDK replay")
    print(result, flush=True)
    return dict(profile_counts=profile_counts, distinct_tools=len(names), rebuilt_wheel_entries=wheel_count,
                mcp_wheel_check=True, full_self_tests=len(test["passed"]), core_replay=True,
                sdk_entries=344, sdk_manifest_hashes=343, sdk_sha256=PINS[SDK],
                compiler=subprocess.check_output([lean, "--version"], text=True, timeout=15).strip(),
                offline_f2=result)


def verify(candidate, out, crates):
    need(not os.environ.get("GH_TOKEN") and not os.environ.get("GITHUB_TOKEN"), "expected public access")
    head = subprocess.check_output(["git", "-C", candidate, "rev-parse", "HEAD", "HEAD^{tree}"],
                                   text=True).splitlines()
    need(head == [COMMIT, TREE], "wrong verifier checkout")
    sys.path.insert(0, str(candidate / "verification"))
    import publish_crates as registry
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        published, downloads = public_assets(crates, work)
        rows = public_registry(registry, crates, work)
        replay = installed(work)
    result = dict(commit=COMMIT, tree=TREE, version=VERSION, tag=TAG, published_at=published,
                  publisher_run=int(os.environ["PUBLISHER_RUN"]), publisher_attempt=int(os.environ["PUBLISHER_ATTEMPT"]),
                  download_run=int(os.environ["GITHUB_RUN_ID"]), download_attempt=int(os.environ["GITHUB_RUN_ATTEMPT"]),
                  archives=rows, registry_consumer=True, assets=downloads, installed=replay)
    with out.open("x") as handle:
        print(json.dumps(result, indent=2), file=handle)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["deliver"]:
        deliver(check_inputs())
    elif len(sys.argv) == 4 and sys.argv[1] == "verify":
        verify(Path(sys.argv[2]).resolve(), Path(sys.argv[3]), check_inputs())
    else:
        raise SystemExit("use deliver or verify CANDIDATE_DIR OUTPUT_JSON")
