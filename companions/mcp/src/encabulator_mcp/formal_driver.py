"""Kernel driver for the Rust client. This program never loads a native producer."""
import json
from pathlib import Path
import sys

from .solver_composition import CHECKER, COORDINATOR, _load

MAX_BYTES = 64 << 20


def main():
    if len(sys.argv)!=2 or not Path(sys.argv[1]).is_absolute():
        raise ValueError("expected an absolute trusted Lean path")
    lean=sys.argv[1]
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise OverflowError("input byte limit")
    v=_load(CHECKER)

    def unique(items):
        obj=dict(items)
        v.need(len(obj)==len(items),"duplicate key")
        return obj

    data=json.loads(raw,object_pairs_hook=unique)
    v.strict(data)
    q=data["request"]
    v.validate(q)
    v.need(q["objective"].get("formal") is True,"formal question required")
    if "proof" in data:
        v.fields(data,"request proof")
        proof=data["proof"]
        check=v.check(q,proof,lean=lean)
    else:
        v.fields(data,"request answer plan")
        co=_load(COORDINATOR)

        def submitted(provider,action,arg):
            v.need(provider=="composition" and v.raw(q)==v.raw(arg),"unbound provider request")
            return {"plan":data["plan"],"solve":data["answer"]}[action]

        result=co.solve(q,submitted,lean=lean)
        v.need(result["status"]=="checked" and
               v.raw(result["proof"]["candidate"])==v.raw(data["answer"]["candidate"]),
               "no formal instance for submitted candidate")
        check,proof=result["verification"],result["proof"]
    v.need(check.get("formal") is True and proof.get("formal_receipt"),"unverified receipt")
    out=v.raw(dict(proof=proof,verification=check))
    if len(out)>min(MAX_BYTES,q["limits"]["max_result_bytes"]):
        raise OverflowError("result byte limit")
    sys.stdout.buffer.write(out)


if __name__=="__main__":
    main()
