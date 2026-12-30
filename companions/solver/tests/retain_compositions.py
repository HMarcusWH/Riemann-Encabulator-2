"""Retain the 18 bounded requests with their own B, C and E controls."""
import argparse
from copy import deepcopy
from pathlib import Path
import runpy

helpers = runpy.run_path(str(Path(__file__).with_name("calculus_composition.py")))
api, v, read, root, qa, repin = (helpers[k] for k in ("api", "v", "read", "ROOT", "QA", "repin"))


def retain(key, info, base, native, lean):
    question = base["request"]
    subject = helpers["object_of"]
    result = api.solve(question, native, lean=lean)
    assert result["status"] == "checked" and result["objective_met"]
    assert v.raw(result["proof"]) == v.raw(base["proof"])
    work = result["work"]
    spent = work["replay"] + work["structural_replay"]
    second = helpers["unmet"](key, question, info)
    if key == "C01":
        # At level 8 the intervals overlap, unlike the offline level 28 row.
        subject(second)["target"] = info["goal"]
    alt = api.solve(second, native, lean=lean)
    assert alt["status"] == "checked" and alt["objective_met"] is False
    missed = dict(action="check", request=second, proof=alt["proof"])
    altered = deepcopy(base)
    if key == "C06":
        nodes = {n["id"]: n["evidence"] for n in altered["proof"]["candidate"]["nodes"]}
        nodes["green"]["subject"]["data"]["level"] += 1
    else:
        helpers["mutate"](key, altered["proof"])
    repin(question, altered["proof"])
    helpers["expect_error"](ValueError, v.check, question, altered["proof"], lean=lean)
    tight = deepcopy(base)
    tight["request"]["limits"]["replay_work"] = spent - 1
    repin(tight["request"], tight["proof"])
    helpers["expect_error"](OverflowError, v.check, tight["request"], tight["proof"], lean=lean)
    return dict(B=missed, C=altered, E=tight, replay_work=spent,
                receipt_sha256=v.digest(alt["verification"]), original_sha256=v.digest(question))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("solver", type=Path)
    args.add_argument("--lean", required=True)
    args.add_argument("--out", type=Path, required=True)
    args.add_argument("--only", nargs="*")
    opts = args.parse_args()
    opts.out.mkdir(exist_ok=True, parents=True)
    native = api.backend(opts.solver.resolve())
    fixtures = read(root/"companions/mcp/src/encabulator_mcp/reviews.json")
    failed = []
    for key, info in read(qa/"compositions.json").items():
        if opts.only and key not in opts.only:
            continue
        try:
            doc = retain(key, info, fixtures[info["kind"]]["arguments"], native, opts.lean)
            (opts.out/(key+".json")).write_bytes(v.raw(doc))
            print(key, doc["replay_work"], v.digest(doc), flush=True)
        except Exception as error:
            import traceback
            traceback.print_exc(limit=4)
            failed.append(key)
            print("FAIL", key, type(error).__name__, str(error)[:350], flush=True)
    assert not failed, failed
