"""Transactional export of certificates and research bundles (issue #52, B12).

Standard library only, so fixture builders and checkers can load it by path without the
MCP dependencies. Nothing here is reachable from an MCP tool: callers on the wire never
choose output paths.

A `Bundle` publishes a fresh directory in five stages:

1. **Prepare.** The destination must not exist, not even as a dangling symlink. A private
   staging directory is made beside it, on the same filesystem.
2. **Generate.** Files are created exclusively, with validated relative paths, bounded
   sizes and no symlink traversal. Subprocesses run with checked status and a timeout.
3. **Read back.** Files are closed, reopened and compared with the exact expected
   inventory and digests.
4. **Verify.** The caller replays the reopened files with the independent checkers.
5. **Publish.** One no-replace rename: renameat2(RENAME_NOREPLACE) on Linux,
   renamex_np(RENAME_EXCL) on macOS, MoveFileEx without replacement on Windows. Other
   platforms are refused. Exactly one of two concurrent publishers can win.

Any failure before the rename removes only the staging directory this bundle created and
leaves the destination untouched. A failure to sync after the rename is reported as a
durability failure of a committed bundle. `replace_file` keeps the legacy single-file
overwrite contract: the old file survives until the checked replacement is renamed over it.

Every check is an explicit test, never an assert, so optimized Python runs it too.
"""
import ctypes
import ctypes.util
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile

MAX_FILE = 1 << 30


class ExportFailed(RuntimeError):
    """A typed export failure: the stage, the input and the invariant that failed."""

    def __init__(self, stage, invariant, input_id=None, committed=False):
        self.stage, self.invariant, self.input_id, self.committed = stage, invariant, input_id, committed
        where = f" ({input_id})" if input_id else ""
        super().__init__(f"{stage}{where}: {invariant}")


def _fail(stage, invariant, input_id=None):
    raise ExportFailed(stage, invariant, input_id)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _relative(path):
    """A safe relative POSIX path inside a bundle."""
    if not isinstance(path, str) or not path or "\\" in path or "\x00" in path:
        _fail("prepare", "a bundle path is a nonempty POSIX string", path)
    parts = tuple(path.split("/"))
    if PurePosixPath(path).is_absolute() or any(p in ("", ".", "..") or p.startswith(".") for p in parts):
        _fail("prepare", "bundle paths are relative, without empty or dot components", path)
    return parts


def _sync_directory(path):
    if os.name != "posix":
        return
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _libc():
    name = ctypes.util.find_library("c")
    return ctypes.CDLL(name, use_errno=True) if name else None


def rename_no_replace(source, destination):
    """Atomically rename source to destination, failing if destination exists."""
    source, destination = os.fsencode(source), os.fsencode(destination)
    if sys.platform.startswith("linux"):
        libc = _libc()
        fn = getattr(libc, "renameat2", None) if libc else None
        if fn is None:
            _fail("publish", "renameat2 is unavailable, so a no-replace rename cannot be guaranteed")
        fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        AT_FDCWD, RENAME_NOREPLACE = -100, 1
        if fn(AT_FDCWD, source, AT_FDCWD, destination, RENAME_NOREPLACE) != 0:
            err = ctypes.get_errno()
            raise FileExistsError(err, os.strerror(err), os.fsdecode(destination)) if err == 17 else \
                OSError(err, os.strerror(err), os.fsdecode(destination))
        return
    if sys.platform == "darwin":
        libc = _libc()
        fn = getattr(libc, "renamex_np", None) if libc else None
        if fn is None:
            _fail("publish", "renamex_np is unavailable, so a no-replace rename cannot be guaranteed")
        fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        RENAME_EXCL = 4
        if fn(source, destination, RENAME_EXCL) != 0:
            err = ctypes.get_errno()
            raise FileExistsError(err, os.strerror(err), os.fsdecode(destination)) if err == 17 else \
                OSError(err, os.strerror(err), os.fsdecode(destination))
        return
    if os.name == "nt":
        os.rename(source, destination)  # MoveFileEx without MOVEFILE_REPLACE_EXISTING
        return
    _fail("publish", f"no atomic no-replace rename is known on {sys.platform}")


class Bundle:
    """A fresh directory staged beside its destination and published by one rename."""

    def __init__(self, destination, request):
        self.destination = Path(destination).absolute()
        self.request = request
        parent = self.destination.parent
        if os.path.lexists(self.destination):
            _fail("prepare", "the destination already exists", str(self.destination))
        if not parent.is_dir() or parent.is_symlink():
            _fail("prepare", "the destination's parent must be an existing directory", str(parent))
        self.stage = Path(tempfile.mkdtemp(prefix=f".{self.destination.name}.stage-", dir=parent))
        # Holding the directory open keeps its inode allocated, so a directory created later
        # at the same path can never match this identity and abort never removes it.
        # Windows cannot open a directory this way; there the path identity is used alone.
        self._handle = os.open(self.stage, os.O_RDONLY | os.O_DIRECTORY) if hasattr(os, "O_DIRECTORY") else None
        self._identity = os.fstat(self._handle) if self._handle is not None else os.lstat(self.stage)
        mask = os.umask(0o022)
        os.umask(mask)
        os.chmod(self.stage, 0o777 & ~mask)  # mkdtemp is private; publish with ordinary permissions
        self.written = {}
        self.committed = False

    def __enter__(self):
        return self

    def __exit__(self, kind, value, trace):
        if not self.committed:
            self.abort()
        return False

    def _owned(self):
        try:
            now = os.lstat(self.stage)
        except FileNotFoundError:
            return False
        return (now.st_dev, now.st_ino) == (self._identity.st_dev, self._identity.st_ino)

    def _release(self):
        if self._handle is not None:
            os.close(self._handle)
            self._handle = None

    def abort(self):
        """Remove only the staging directory this bundle created."""
        try:
            if not self.committed and self._owned():
                shutil.rmtree(self.stage)
        finally:
            self._release()

    def _target(self, path, create_parents):
        parts = _relative(path)
        here = self.stage
        for part in parts[:-1]:
            here = here / part
            if create_parents and not os.path.lexists(here):
                os.mkdir(here)
            if here.is_symlink() or not here.is_dir():
                _fail("generate", "bundle directories may not be symlinks", path)
        return here / parts[-1]

    def path(self, relative):
        """A staged path for a subprocess to write; recorded by `adopt` afterwards."""
        return self._target(relative, create_parents=True)

    def write(self, relative, data, limit=MAX_FILE):
        if not isinstance(data, bytes) or len(data) > limit:
            _fail("generate", f"file content is bytes of at most {limit} bytes", relative)
        target = self._target(relative, create_parents=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        fd = os.open(target, flags, 0o644)
        try:
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
            os.fsync(fd)
        finally:
            os.close(fd)
        self.written[relative] = sha256(data)
        return target

    def adopt(self, relative, limit=MAX_FILE):
        """Record a file a subprocess wrote into the stage, after reading it back."""
        data = self.read(relative, limit)
        self.written[relative] = sha256(data)
        return data

    def read(self, relative, limit=MAX_FILE):
        target = self._target(relative, create_parents=False)
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        try:
            fd = os.open(target, flags)
        except FileNotFoundError:
            _fail("read back", "a required file is missing", relative)
        except OSError:
            _fail("read back", "a bundle file is not a regular file", relative)
        try:
            size = os.fstat(fd).st_size
            if size > limit:
                _fail("read back", f"the file exceeds {limit} bytes", relative)
            chunks, total = [], 0
            while True:
                chunk = os.read(fd, 1 << 20)
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > limit:
                    _fail("read back", f"the file exceeds {limit} bytes", relative)
        finally:
            os.close(fd)
        return b"".join(chunks)

    def read_json(self, relative, limit=MAX_FILE):
        data = self.read(relative, limit)

        def unique(pairs):
            keys = [k for k, _ in pairs]
            if len(keys) != len(set(keys)):
                _fail("read back", "duplicate JSON keys", relative)
            return dict(pairs)
        try:
            return json.loads(data, object_pairs_hook=unique)
        except ValueError:
            _fail("read back", "the file is not complete JSON", relative)

    def inventory(self):
        files = []
        for root, dirs, names in os.walk(self.stage, followlinks=False):
            for name in dirs + names:
                full = Path(root) / name
                if full.is_symlink():
                    _fail("read back", "the bundle contains a symlink", str(full.relative_to(self.stage)))
            files.extend(str((Path(root) / n).relative_to(self.stage).as_posix()) for n in names)
        return sorted(files)

    def verify_inventory(self, expected=None):
        """The staged files are exactly those written, with unchanged digests."""
        expected = sorted(self.written) if expected is None else sorted(expected)
        if self.inventory() != expected:
            _fail("read back", f"the files are {self.inventory()}, expected {expected}")
        for relative, digest in self.written.items():
            if sha256(self.read(relative)) != digest:
                _fail("read back", "a file changed after it was written", relative)

    def run(self, argv, timeout, input_id=None):
        """Run a subprocess with a checked exit status and a timeout. Returns stdout."""
        try:
            done = subprocess.run([str(a) for a in argv], capture_output=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            _fail("generate", f"timed out after {timeout} s", input_id)
        except OSError as error:
            _fail("generate", f"cannot run {argv[0]}: {error}", input_id)
        if done.returncode != 0:
            _fail("generate", f"exit status {done.returncode}: {done.stdout[-400:]!r} {done.stderr[-400:]!r}", input_id)
        return done.stdout

    def publish(self, durable=True):
        """Commit with one no-replace rename. Returns the destination."""
        self.verify_inventory()
        if durable:
            for root, _, names in os.walk(self.stage):
                _sync_directory(root)
        try:
            rename_no_replace(self.stage, self.destination)
        except FileExistsError:
            _fail("publish", "another publisher created the destination first", str(self.destination))
        self.committed = True
        self._release()
        if durable:
            try:
                _sync_directory(self.destination.parent)
            except OSError as error:
                raise ExportFailed("durability", f"the bundle is published but not synced: {error}",
                                   str(self.destination), committed=True) from None
        return self.destination


def replace_file(path, data, check=None):
    """Legacy single-file overwrite: stage, sync, read back, check, then rename over path."""
    path = Path(path).absolute()
    if path.is_symlink() or (path.exists() and not path.is_file()):
        _fail("prepare", "the destination is not a regular file", str(path))
    fd, temp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        with open(temp, "rb") as stream:
            back = stream.read()
        if back != data:
            _fail("read back", "the staged file differs from what was written", str(path))
        if check is not None:
            check(Path(temp))
        os.replace(temp, path)
    except BaseException:
        if os.path.lexists(temp):
            os.unlink(temp)
        raise
    _sync_directory(path.parent)
    return path


def canonical_json(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n").encode()


def export_linear(command, operands, destination, linear, checker=None, options=(), timeout=600):
    """Run `encabulator-linear COMMAND` on operands in a fresh bundle and publish it checked.

    operands maps file names to JSON documents, in the command's positional order. The
    bundle holds the operands, certificate.json and manifest.json, written last. The
    certificate is replayed on the reopened files by `encabulator-linear check` and, when
    checker names verification/check_linear.py, by the independent checker as well.
    """
    names = list(operands)
    request = {"command": command, "operands": names, "options": list(options)}
    with Bundle(destination, request) as bundle:
        for name, doc in operands.items():
            bundle.write(name, canonical_json(doc))
        files = [bundle.path(n) for n in names]
        summary = json.loads(bundle.run([linear, command, *files, *options, "--out", bundle.path("certificate.json")],
                                        timeout, command))
        certificate = bundle.adopt("certificate.json")
        for name, doc in operands.items():
            if bundle.read_json(name) != doc:
                _fail("read back", "an operand changed on disk", name)
        native = json.loads(bundle.run([linear, "check", bundle.path("certificate.json"), *files, *options],
                                       timeout, "check"))
        if native.get("checked") is not True or native.get("replay") != summary.get("replay"):
            _fail("verify", "the native replay of the reopened certificate differs from the summary")
        checks = [{"checker": "encabulator-linear check", "replay": native["replay"]}]
        if checker is not None:
            independent = json.loads(bundle.run([sys.executable, "-IB", checker, bundle.path("certificate.json"),
                                                 *files, *options], timeout, "independent"))
            if independent.get("checked") is not True or independent.get("replay") != native["replay"]:
                _fail("verify", "the independent replay disagrees with the native one")
            checks.append({"checker": "verification/check_linear.py", "replay": independent["replay"]})
        manifest = {"format": "encabulator/linear-export-v1", "request": request,
                    "files": {n: bundle.written[n] for n in sorted(bundle.written)},
                    "certificate_sha256": sha256(certificate), "checks": checks}
        bundle.write("manifest.json", canonical_json(manifest))
        bundle.verify_inventory()
        return bundle.publish(), manifest


# --- offline export of support and LP results (issue #52, U3) ---------------------------------

OFFLINE_FORMAT = "encabulator/linear-offline-export-v1"
OFFLINE_TOOLS = ("linear_support", "linear_exclude", "linear_program")


def _revision(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                             timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() or None


def export_request(request, destination, *, sparse_goal=None, sparse_policy=None):
    """Recompute a support, exclusion or LP result without transport trimming and publish it checked.

    The request is {"tool": "linear_support" | "linear_exclude" | "linear_program", "arguments": {...}}. The bundle
    holds the request, the problem documents, certificate.json, replay.json, for an LP the
    proof-v1 packet with its goal and policy, and manifest.json with sizes and SHA-256 digests
    of every file. The reopened files are replayed by verification/check_linear.py and, for
    an LP, by verification/check_proof_v1.py under the version 2 policy. For U8 supply
    sparse_goal and sparse_policy as independent canonical bytes or include both as
    objects in the original sparse=true request. If present in both places they must agree.
    """
    from .linear import _exclude_core, _proof, _load_oracle, _program_core, _support_core
    from .registry import ROOT, model
    from . import linear
    if not isinstance(request, dict) or set(request) != {"tool", "arguments"} or request["tool"] not in OFFLINE_TOOLS:
        _fail("prepare", "the request is {tool: linear_support | linear_exclude | linear_program, arguments}")
    params = model(request["tool"]).model_validate(request["arguments"], strict=True).model_dump()
    params.pop("detail", None)
    root = ROOT
    sparse = params.get("sparse") or sparse_goal is not None or sparse_policy is not None
    if params.get("sparse_goal") is not None or params.get("sparse_policy") is not None:
        if not params["sparse"] or params["sparse_goal"] is None or params["sparse_policy"] is None:
            _fail("prepare", "include sparse=true with both sparse_goal and sparse_policy")
        canonical = _load_oracle().canonical
        retained = canonical(params["sparse_goal"]), canonical(params["sparse_policy"])
        if (sparse_goal is not None or sparse_policy is not None) and (sparse_goal, sparse_policy) != retained:
            _fail("prepare", "sparse goal or policy differs from the original request")
        sparse_goal, sparse_policy = retained
    if sparse and (request["tool"] != "linear_program" or type(sparse_goal) is not bytes
                   or type(sparse_policy) is not bytes):
        _fail("prepare", "sparse export requires an LP, an independent goal and a sparse policy")
    checker = root / "verification" / "check_linear.py"
    oracle_path = root / "verification" / "check_proof_v1.py"
    with Bundle(destination, request) as bundle:
        bundle.write("request.json", canonical_json(request))
        if request["tool"] == "linear_support":
            certificate, result = _support_core(params["matrix"], params["target"], params["max_size"], False)
            problem = {"matrix.json": params["matrix"], "target.json": params["target"]}
        elif request["tool"] == "linear_exclude":
            certificate, result = _exclude_core(params["matrix"], params["target"], params["through_size"], False)
            problem = {"matrix.json": params["matrix"], "target.json": params["target"]}
        else:
            certificate, (m, cost, b, body), result = _program_core(params["objective"], params["constraints"],
                                                                    params["rhs"], False, dense_export=not sparse)
            problem = {"matrix.json": params["constraints"], "rhs.json": params["rhs"],
                       "objective.json": params["objective"]}
        for name, doc in problem.items():
            bundle.write(name, canonical_json(doc))
        bundle.write("certificate.json", canonical_json(certificate))
        bundle.write("replay.json", canonical_json(result["replay"]))
        checks = []
        independent = json.loads(bundle.run([sys.executable, "-IB", str(checker), bundle.path("certificate.json"),
                                             *[bundle.path(n) for n in problem]], 600, "independent"))
        if independent.get("checked") is not True or independent.get("replay") != result["replay"]:
            _fail("verify", "the independent replay of the reopened certificate differs")
        checks.append({"checker": "verification/check_linear.py", "replay": independent["replay"]})
        recipe = "python -m encabulator_mcp.linear_export --request request.json --out NEW_DIR"
        if sparse:
            doc = linear._sparse_document(m, cost, b, body)
            cap = 1 << 20
            proof = _load_oracle().canonical(doc)
            bundle.write("proof.json", proof, cap)
            bundle.write("goal.json", sparse_goal, cap)
            bundle.write("policy.json", sparse_policy, cap)
            replay = json.loads(bundle.run(
                [sys.executable, "-IB", checker.with_name("check_sparse_linear.py"),
                 bundle.path("proof.json"), bundle.path("goal.json"), bundle.path("policy.json")], 600, "sparse"))
            if replay.get("status") != "established" or replay.get("goalSha256") != sha256(sparse_goal):
                _fail("verify", "sparse proof does not establish the supplied goal")
            checks.append({"checker": "verification/check_sparse_linear.py", "replay": replay})
            recipe += " --sparse-goal goal.json --sparse-policy policy.json"
        elif request["tool"] == "linear_program" and result["proof"].get("export", {}).get("status") == "omitted":
            checks.append({"checker": "verification/check_proof_v1.py --linear-policy",
                           "status": "rejected", "output": result["proof"]["export"]})
        elif request["tool"] == "linear_program":
            oracle = _load_oracle()
            proof, statement = _proof(m, cost, b, body)
            policy = {"format": oracle.LINEAR_POLICY, "allowedAssumptions": [],
                      "allowedRules": list(oracle.LINEAR_RULES), "limits": dict(oracle.LINEAR_LIMITS)}
            # proof-v1 wire form: sorted keys, two-space indent, final LF (the oracle refuses others).
            wire = lambda doc: (json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()  # noqa: E731
            for name, doc in (("proof.json", proof), ("goal.json", statement), ("policy.json", policy)):
                bundle.write(name, wire(doc))
            run = subprocess.run([sys.executable, "-IB", str(oracle_path), "--linear-policy", bundle.path("policy.json"),
                                  bundle.path("proof.json"), bundle.path("goal.json")],
                                 capture_output=True, text=True, timeout=600, check=False)
            checks.append({"checker": "verification/check_proof_v1.py --linear-policy",
                           "status": "passed" if run.returncode == 0 else "rejected",
                           "output": (run.stdout or run.stderr).strip()[:320]})
        manifest = {"format": OFFLINE_FORMAT, "request_sha256": sha256(canonical_json(request)),
                    "revision": _revision(root),
                    "regenerate": recipe,
                    "files": {n: {"bytes": len(bundle.read(n)), "sha256": bundle.written[n]}
                              for n in sorted(bundle.written)},
                    "certificate_sha256": sha256(canonical_json(certificate)), "checks": checks}
        bundle.write("manifest.json", canonical_json(manifest))
        bundle.verify_inventory()
        return bundle.publish(), manifest


def verify_offline(directory):
    """Replay a published offline export after it was moved: digests, then the independent checker."""
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_bytes())
    if manifest.get("format") != OFFLINE_FORMAT:
        _fail("verify", "not an offline linear export")
    for name, meta in manifest["files"].items():
        data = directory.joinpath(*_relative(name)).read_bytes()
        if len(data) != meta["bytes"] or sha256(data) != meta["sha256"]:
            _fail("verify", "a file differs from its manifest digest", name)
    request = json.loads((directory / "request.json").read_bytes())
    problem = ["matrix.json", "target.json"] if request["tool"] in ("linear_support", "linear_exclude") else \
        ["matrix.json", "rhs.json", "objective.json"]
    from .registry import ROOT
    checker = ROOT / "verification" / "check_linear.py"
    run = subprocess.run([sys.executable, "-IB", str(checker), str(directory / "certificate.json"),
                          *[str(directory / n) for n in problem]], capture_output=True, text=True, timeout=600,
                         check=False)
    if run.returncode != 0:
        _fail("verify", "the independent checker rejected the certificate: " + run.stdout.strip()[:200])
    verdict = json.loads(run.stdout)
    if canonical_json(verdict["replay"]) != (directory / "replay.json").read_bytes():
        _fail("verify", "replay.json differs from the independent replay")
    if request["tool"] == "linear_program":
        _verify_lp_export(directory, request["arguments"], manifest, checker)
    return verdict


def _verify_lp_export(directory, args, manifest, checker):
    """Bind the reopened proof to the checked LP, including after a manifest refresh."""
    from . import linear
    for label, key in (("matrix", "constraints"), ("rhs", "rhs"), ("objective", "objective")):
        if (directory / f"{label}.json").read_bytes() != canonical_json(args[key]):
            _fail("verify", "LP differs from the original request", key)
    cert = json.loads((directory / "certificate.json").read_bytes())
    if cert["kind"] != "lp" or sha256(canonical_json(cert)) != manifest["certificate_sha256"]:
        _fail("verify", "LP certificate differs from the published result")
    _, m, (cost, b) = linear._read(args["constraints"], (args["objective"], "columns"), (args["rhs"], "rows"))
    inputs = m, cost, b, cert["certificate"]
    oracle = linear._load_oracle()
    check = manifest["checks"][-1]
    paths = [directory / name for name in ("proof.json", "goal.json", "policy.json")]
    if args.get("sparse") or check["checker"] == "verification/check_sparse_linear.py":
        if not all(path.is_file() for path in paths):
            _fail("verify", "the sparse proof, goal and policy are required")
        proof, goal, policy = (path.read_bytes() for path in paths)
        if proof != oracle.canonical(linear._sparse_document(*inputs)):
            _fail("verify", "sparse proof differs from the checked LP certificate")
        for key, wire in (("sparse_goal", goal), ("sparse_policy", policy)):
            if args.get(key) is not None and oracle.canonical(args[key]) != wire:
                _fail("verify", "sparse admission input differs from the request", key)
        run = subprocess.run([sys.executable, "-IB", checker.with_name("check_sparse_linear.py"), *paths],
                             capture_output=True, text=True, timeout=600, check=False)
        if run.returncode or json.loads(run.stdout) != check.get("replay"):
            _fail("verify", "the independent sparse admission differs from the retained receipt")
        return
    if max(linear._dense_wire_sizes(*inputs)) > oracle.MAX_BYTES:
        if check.get("status") != "rejected" or any(path.exists() for path in paths):
            _fail("verify", "inconsistent oversized dense proof export")
        return
    proof, goal = linear._proof(*inputs)
    policy = {"format": oracle.LINEAR_POLICY, "allowedAssumptions": [],
              "allowedRules": list(oracle.LINEAR_RULES), "limits": dict(oracle.LINEAR_LIMITS)}
    for path, doc in zip(paths, (proof, goal, policy)):
        if not path.is_file() or path.read_bytes() != oracle.canonical(doc):
            _fail("verify", "dense proof differs from the checked LP certificate", path.name)
    run = subprocess.run([sys.executable, "-IB", checker.with_name("check_proof_v1.py"),
                          "--linear-policy", paths[2], *paths[:2]],
                         capture_output=True, text=True, timeout=600, check=False)
    if ("passed" if run.returncode == 0 else "rejected") != check.get("status"):
        _fail("verify", "the independent dense admission differs from the published status")


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Export a linear_support, linear_exclude or linear_program result "
                                             "offline, checked.")
    ap.add_argument("--request", type=Path, help="{tool, arguments} JSON")
    ap.add_argument("--out", type=Path, help="a new directory")
    ap.add_argument("--verify", type=Path, help="replay a published export instead")
    ap.add_argument("--sparse-goal", type=Path, help="retained canonical sparse LP goal")
    ap.add_argument("--sparse-policy", type=Path, help="explicit sparse rule allowlist")
    args = ap.parse_args(argv)

    def bounded(path):
        if path is None:
            return None
        with path.open("rb") as stream:
            return stream.read((1 << 20) + 1)

    try:
        if args.verify:
            if args.sparse_goal or args.sparse_policy:
                ap.error("use check_sparse_linear.py with the independent goal and policy for sparse replay")
            print(json.dumps(verify_offline(args.verify), sort_keys=True))
            return 0
        if not (args.request and args.out):
            ap.error("--request and --out are required")
        published, manifest = export_request(json.loads(args.request.read_bytes()), args.out,
                                             sparse_goal=bounded(args.sparse_goal), sparse_policy=bounded(args.sparse_policy))
    except ExportFailed as error:
        print(json.dumps({"error": str(error), "stage": error.stage}), file=sys.stderr)
        return 1
    except ValueError as error:  # ToolFailure and validation errors carry a typed code or message
        print(json.dumps({"error": str(error)[:320], "code": str(getattr(error, "code", "INVALID_INPUT"))}),
              file=sys.stderr)
        return 1
    print(json.dumps({"published": str(published), "files": len(manifest["files"]),
                      "checks": [c["checker"] for c in manifest["checks"]]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
