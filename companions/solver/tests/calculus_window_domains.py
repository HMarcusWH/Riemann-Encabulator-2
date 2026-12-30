"""Cross-check selection, replay floors and centered operator dimensions."""
from copy import deepcopy
from fractions import Fraction as Q
from math import ceil, isqrt, log
from pathlib import Path
import sys

import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calculus as direct
from calculus_bernoulli import question
from calculus_composition import v, api, object_of
import calculus_roles as roles
import check_solver_calculus as catalogue

LIMITS = dict(direct.LIMITS, construct_work=10**9, replay_work=10**9)


def leaf(subject, name, tag, facts):
    row = v.CALCULUS[subject["kind"]]["roles"][name]
    item = roles.application(subject, row, name, tag, facts)
    return dict(item, mode="direct", limits=LIMITS)


def check(binary, req, valid=True):
    g = req["goal"]
    schema = catalogue.KINDS[g["kind"]]["schema"]
    assert jsonschema.Draft202012Validator(schema).is_valid(g) is valid
    answer = direct.invoke(binary, "solve", req, fail=not valid)
    if not valid:
        # Even with no schema validator, the independent evaluator must
        # refuse the out-of-range dimension before computing anything.
        try:
            catalogue._reconstruct(g, {"proof":{"witness":{}}, "conclusion":{}},
                                   65536, max_work=10**9, limit_error=OverflowError)
        except ValueError:
            return
        raise AssertionError("independent reviewer accepted an oversized operator")
    assert answer["status"] == "checked"
    return direct.reviewer.check(g, answer["evidence"], max_work=10**9)[0]


def blocked(native, req, reason):
    calls = []

    def plan_only(provider, operation, obj):
        calls.append((provider, operation))
        assert calls == [("composition", "plan")]
        return native(provider, operation, obj)

    answer = api.solve(req, plan_only)
    assert answer["status"] == "open" and answer["missing"] == [reason], answer
    assert answer["proof"] is None and answer["objective_met"] is False
    assert answer["work"] == dict(attempts=0, construct=0, replay=0)
    assert len(calls) == 1


def selection(binary, native):
    for layout in ("shared", "expanded"):
        for after in (0, 207**3):
            q = question(layout, 307)
            s = object_of(q)
            d = s["data"]
            d["selection"].update(origin=7, stride=100, after_X=after)
            assert not api.plan(q, native)["missing"]
            claim = check(binary, leaf(s, "selection", "C06", {}))
            assert claim["hit"] == 307
            scale = roles.window_input("C06", "scale", d, {"selection":claim})
            assert scale["level"] == 307
            for other in (207, 289, 306, 308, None, "307"):
                try:
                    roles.window_input("C06", "scale", d, {"selection":dict(claim, hit=other)})
                except ValueError:
                    continue
                raise AssertionError(("wrong hit", other))
            for cap in (207, 288, 306):
                d["selection"]["cap"] = cap
                blocked(native, q, "no_common_hit")
        for method, first, last in (("direct_cells", 5, 16), ("projected_cells", 5, 28),
                                    ("finite_bernoulli", 289, 400)):
            for n, lower in enumerate((5, 8, 13, 21, 34, 55, 91, 149, 245, 404), 1):
                q = question(layout, last)
                d = object_of(q)["data"]
                d.update(n=n, method=method)
                d["selection"].update(origin=5, stride=1)
                expected = max(first, lower)
                if expected > last:
                    blocked(native, q, "no_common_hit")
                else:
                    assert roles.selected_level(d) == expected
                    assert not api.plan(q, native)["missing"]
                    d["selection"]["after_X"] = last**3
                    blocked(native, q, "no_common_hit")
            d.update(n=1)
            d["selection"].update(origin=last, cap=400, after_X=last**3-1)
            assert roles.selected_level(d) == last
            d["selection"]["after_X"] += 1
            blocked(native, q, "no_common_hit")
    print("Both layouts agree on method ranges, aperture, cap, strict floor and first hit.")


def budget(native):
    # Independent dense sieve, distinct from both sparse quotient sieves.
    maximum = 400**3
    table = bytearray(b"\x01")*(maximum+1)
    table[:2] = bytes(2)
    for p in range(2, isqrt(maximum)+1):
        if table[p]:
            table[p*p::p] = bytes((maximum-p*p)//p+1)
    cursor = count = refused = 0
    for level in range(289,401):
        x = level**3
        count += table.count(1, cursor, x+1)
        cursor = x+1
        assert roles.primes_through(x) == count
        scan = x+2048+20*count
        width = 2*ceil((2*log(level))**4)+1
        for layout in ("expanded", "shared"):
            q = question(layout, level)
            subject = object_of(q)
            plan = api.plan(q, native)
            choice, = plan["alternatives"]
            reserve = choice["estimate"]["min_replay_work"]
            framing = len(choice["slots"])*(32+ceil(len(v.raw(subject))/16))
            if layout == "expanded":
                facts = dict(selection={"hit":level}, scale={"dimension":width})
                spec = v.CALCULUS[subject["kind"]]["roles"]
                children = [roles.nested(q, "C06", key, spec[key], subject["data"], facts, v.REGISTRY)
                            for key in ("energy","spectral","green")]
                for field in ("replay_work","construct_work"):
                    allocated = sum(c["limits"][field] for c in children)
                    assert allocated == 7*(1_000_000+5*x//2)+128*(width+level**2)
                    assert reserve == framing + allocated + 2*scan
                if level >= 354:
                    reason = "expanded_budget_try_shared_cells_v1"
                    assert reserve > 10**9 and plan["missing"] == [reason]
                    if level in (354,400):
                        blocked(native, q, reason)
                    refused += 1
                    continue
            else:
                assert reserve == framing + 3*scan
            assert reserve <= 10**9 and not plan["missing"]
            if level in (289, 307, 353, 400):
                for field in ("replay_work","construct_work"):
                    q["limits"][field] = reserve-1
                    blocked(native, q, field)
                    q["limits"][field] = 10**9
    assert refused == 47
    print("112 Bernoulli levels, 224 layout checks, 47 impossible expanded plans stopped.")


def dimensions(binary):
    for r, width in ((382,39985), (383,40055), (400,41239)):
        q = question("shared", r)
        s = object_of(q)
        facts = dict(selection=dict(hit=r))
        facts["scale"] = check(binary, leaf(s, "scale", "C06", facts))
        assert facts["scale"]["dimension"] == width
        row = v.CALCULUS[s["kind"]]["roles"]["spectral"]
        child = object_of(roles.nested(q,"C06","spectral",row,s["data"],facts,v.REGISTRY))
        build = leaf(child, "source", "C02", facts)
        facts["source"] = check(binary, build)
        assert facts["source"]["d"] == ["1"]*width and facts["source"]["psi"] == ["0"]*width
        action = leaf(child, "action", "C02", facts)
        got = check(binary, action)
        assert got["value"] == action["goal"]["vector"] and got["residual"] == "0"
    # Check the general packed product as well as the affine fast path.
    for n in (42001,42002):
        b, a = deepcopy(build), deepcopy(action)
        b["goal"].update(basis=list(map(str,range(n))), shift="0")
        z = ["1"]+["0"]*(n-1)
        op = dict(d=["1"]*n, psi=z)
        b["goal"]["source"] = dict(op, kind="explicit")
        a["goal"].update(vector=z, operator=op, precision_bits=8)
        source = check(binary, b, n==42001)
        claim = check(binary, a, n==42001)
        if n == 42001:
            assert source["dimension"] == n and source["psi"] == z
            error, y = Q(claim["residual"]), claim["value"]
            assert len(y) == n and Q(y[0]) == 1 and 0 <= error <= Q(1,128)
            assert all(abs(Q(y[i])+Q(1,i))<=error for i in range(1,n))
    print("C02 build/apply at 382, 383 and 400, packed action at 42001 and refusals at 42002.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    exe = Path(sys.argv[1]).resolve(strict=True)
    call = api.backend(exe)
    selection(exe, call)
    budget(call)
    dimensions(exe)
