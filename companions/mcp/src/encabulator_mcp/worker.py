"""One-shot execution. Nothing here is shared between tool calls."""
from contextlib import redirect_stdout
from functools import partial
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

from pydantic import ValidationError

from .backends import KEYS, option_values
from .failures import Code, ToolFailure
from .fallbacks import advise
from .registry import TOOLS, group_for, load_group, model, modules

from .limits import REQUEST_LIMIT, RESULT_LIMIT, decode, encode  # noqa: F401  (re-exported for callers)
TIMEOUT = 25
PARALLEL_WORKERS = 2
# The path argument is derived exclusively from this installation. -I also
# excludes the caller's working directory, PYTHONPATH and user site packages.
_BOOT = ("import sys; sys.path.insert(0,sys.argv[1]); "
         "from encabulator_mcp.worker import run; run(sys.argv[2])")


def deadline(name):
    if name == "replay_study":
        return 420
    if name in {"lean_recurrence", "lean_replay", "linked_review", "shtuka"}:
        return 180
    if name in {"screened_recurrence", "study_records", "recheck_theorem"}:
        return 45
    if name.startswith("linear_") or name in {"case_replay", "case_propose", "verify_sparse_linear", "composition_solve"}:
        return 90
    if name.startswith("polynomial_") or name == "parametric_solve":
        return 60
    return TIMEOUT


def _limits(name):
    heavy = deadline(name) > TIMEOUT
    if sys.platform.startswith("linux"):
        import resource
        # Even Lean --version reserves more than 1.5 GiB of virtual address
        # space. Probe it with the same address limit as a real kernel check.
        # Keep the normal file and time limits for engine_status.
        probes_lean = name == "engine_status" and bool(os.environ.get("ENCABULATOR_LEAN"))
        memory_mib = 8192 if heavy or probes_lean else 1536
        for key, bound in ((resource.RLIMIT_AS, memory_mib * 1024**2),
                           (resource.RLIMIT_FSIZE, (64 if heavy else 4) * 1024**2),
                           (resource.RLIMIT_CPU, deadline(name))):
            soft, hard = resource.getrlimit(key)
            limit = min(v for v in (bound, soft, hard) if v != resource.RLIM_INFINITY)
            resource.setrlimit(key, (limit, limit))


def _run(group):
    try:
        # Keep legacy diagnostics away from the single result pipe.
        with redirect_stdout(sys.stderr):
            name, arguments = json.loads(sys.stdin.buffer.read(REQUEST_LIMIT + 1))
            _limits(name)
            # Load only this implementation and its actual dependencies. The parent
            # has already resolved the complete catalogue and rejected unknown tools.
            load_group(group)
            if name not in TOOLS or group_for(name) != group:
                raise ValueError("Unknown tool in this group")
            params = model(name).model_validate(arguments, strict=True)
            try:
                result = TOOLS[name](**params.model_dump())
            except ToolFailure as failure:
                return encode(advise(name, arguments, failure).packet())
            if not isinstance(result, dict):
                raise TypeError("expected structured result")
            output = encode({"ok": result})
    except ValidationError as exc:
        issue = exc.errors(include_input=False, include_context=False)[0]
        field = ".".join(map(str, issue["loc"]))[:96]
        message = f"Invalid {field or 'arguments'}: {issue['msg'][:240]}"
        output = encode(ToolFailure(Code.INVALID, message).packet())
    except (ValueError, ArithmeticError) as exc:
        output = encode({"error": str(exc)[:320] or "Invalid exact input"})
    except (MemoryError, RecursionError):
        output = encode(ToolFailure(Code.LIMIT, "Resource budget exceeded").packet())
    except Exception:
        output = encode({"error": "Computation failed. Check the tool example and required runtimes."})
    return output


def run(group):
    output = _run(group)
    if len(output) > RESULT_LIMIT:
        output = encode(ToolFailure(Code.LIMIT, "Result exceeds 512 KiB. Reduce the problem size.").packet())
    sys.stdout.buffer.write(output)


def stop(proc):
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        elif proc.returncode is None:
            proc.kill()
    except ProcessLookupError:
        pass


async def _finish(future):
    """Keep the cleanup owner alive through repeated cancellation requests."""
    import asyncio
    while not future.done():
        try:
            await asyncio.shield(future)
        except asyncio.CancelledError:
            continue
    return future.result()


async def execute(name, arguments, *, profile="full"):
    """Apply the same allowlist, environment and deadline on both transports."""
    import asyncio
    modules()
    if name not in TOOLS:
        raise ValueError("Unknown tool")
    raw = encode([name, arguments])
    if len(raw) > REQUEST_LIMIT:
        raise ToolFailure(Code.LIMIT, "Arguments exceed 256 KiB")
    allowed = ("PATH", "SystemRoot", "WINDIR", "LANG", "LC_ALL", "LOCALAPPDATA")
    env = {k: os.environ[k] for k in allowed if k in os.environ}
    # Pure reviewers operate on supplied evidence and the installed checkers.
    # Keep even operator-configured producer binaries out of their environments.
    reviewer = name in {"linked_review", "case_replay", "verify_proof", "verify_sparse_linear",
                        "check_analysis_graph"} or (
        name == "composition_solve" and isinstance(arguments, dict) and arguments.get("action") == "check")
    if name == "shtuka":
        items = arguments.get("batch", [arguments]) if isinstance(arguments, dict) else []
        reviewer = not (isinstance(items, list) and any(
            isinstance(item, dict) and item.get("action") in ("solve","compose") for item in items))
    if name in {"composition_solve","linked_review","shtuka"}:
        # Lean may create auxiliary threads even with a single task worker.
        # Bound each stack to 64 MiB inside the unchanged 8 GiB address limit.
        env.update(LEAN_NUM_THREADS="1", LEAN_IMPORT_WORKERS="1",
                   LEAN_STACK_SIZE_KB="65536", MALLOC_ARENA_MAX="2")
    if reviewer and "ENCABULATOR_LEAN" in os.environ and isinstance(arguments,dict):
        question = arguments.get("request")
        objective = question.get("objective") if isinstance(question,dict) else None
        proof = arguments.get("proof")
        objects = question.get("objects") if isinstance(question, dict) else None
        key = question.get("subject") if isinstance(question, dict) else None
        subject = objects.get(key) if isinstance(objects, dict) and isinstance(key, str) else None
        child = (isinstance(subject, dict) and isinstance(objective, dict)
                 and (subject.get("kind"), objective.get("required_rule")) in
                 (("lag_tail","lag_tail_v1"), ("integral_moment_lift","integral_moment_lift_v1")))
        link = arguments.get("question")
        if ((name=="shtuka" and any(isinstance(item,dict) and (
                item.get("action")=="review" or
                (item.get("action")=="evaluate" and isinstance(item.get("evidence"),dict)
                 and item["evidence"].get("format")=="encabulator/shtuka-composition-v1"))
                for item in items))
                or (name=="composition_solve" and isinstance(objective,dict)
                    and (objective.get("formal") is True or child))
                or (name=="linked_review" and isinstance(proof,dict) and isinstance(link,dict)
                    and link.get("format")=="encabulator/linked-question-v2"
                    and (link.get("journey")=="J05" or (link.get("journey")=="J06"
                         and proof.get("format")=="encabulator/composition-proof-v1")))):
            env["ENCABULATOR_LEAN"] = os.environ["ENCABULATOR_LEAN"]
    if not reviewer:
        env.update({k: os.environ[k] for k in KEYS if k in os.environ})
    # The operator may lower the budget of a configured Lean worker. Keep
    # diagnostic output directories private to offline replay.
    if "ENCABULATOR_LEAN" in env and name in {"composition_solve", "linked_review", "shtuka"}:
        if "ENCABULATOR_LEAN_WORK_BYTES" in os.environ:
            env["ENCABULATOR_LEAN_WORK_BYTES"] = os.environ["ENCABULATOR_LEAN_WORK_BYTES"]
    try:
        env.update(option_values(group_for(name)))
    except ValueError as error:
        raise ToolFailure(Code.INVALID, str(error)) from None
    if name in {"engine_status", "case_adapters"}:
        # Set only by the server, never inherited or read from client arguments.
        env["ENCABULATOR_WORKER_PROFILE"] = profile
    if name == "engine_status":
        # Probe the same provider as the active server, including invalid overrides.
        try:
            env.update(option_values("algebra"))
        except ValueError:
            env["ENCABULATOR_POLYNOMIAL_PROPOSER"] = "invalid"
    env.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    with tempfile.TemporaryDirectory(prefix="encabulator-") as cwd:
        env.update(TEMP=cwd, TMP=cwd, TMPDIR=cwd)
        # asyncio.run cancels every pending task on shutdown, including asyncio's
        # private subprocess pipe connector. Cancelling that before it starts can
        # strand a child forever. Executor futures survive until cleanup awaits them.
        loop = asyncio.get_running_loop()
        spawn = loop.run_in_executor(None, partial(
            subprocess.Popen, [sys.executable, "-IB", "-X", "utf8", "-c", _BOOT,
                               str(Path(__file__).resolve().parents[1]), group_for(name)],
            env=env, cwd=cwd, start_new_session=os.name == "posix",
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        ))
        drain = None
        try:
            proc = await asyncio.shield(spawn)
            drain = loop.run_in_executor(None, proc.communicate, raw)
            stdout, _ = await asyncio.wait_for(asyncio.shield(drain), timeout=deadline(name))
        except (TimeoutError, asyncio.CancelledError) as exc:
            proc = await _finish(spawn)
            stop(proc)
            # Keep a single pipe reader and reap before removing the sandbox.
            if drain is None:
                drain = loop.run_in_executor(None, proc.communicate)
            await _finish(drain)
            if isinstance(exc, asyncio.CancelledError):
                raise
            raise ToolFailure(Code.TIMEOUT, f"Computation exceeded {deadline(name)} seconds") from None
    if proc.returncode or not stdout or len(stdout) > RESULT_LIMIT:
        raise ValueError("Worker failed or exceeded its resource budget")
    try:
        reply = decode(stdout)
        if isinstance(reply, dict) and set(reply) == {"ok"} and isinstance(reply["ok"], dict):
            return reply["ok"]
        if isinstance(reply, dict) and "ok" not in reply and isinstance(reply.get("error"), str):
            raise ToolFailure.from_packet(reply)
    except ToolFailure:
        raise
    except (ValueError, TypeError, RecursionError):
        pass
    raise ToolFailure(Code.FAILED, "Invalid worker reply")
