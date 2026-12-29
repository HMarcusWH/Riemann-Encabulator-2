"""Rebuild the support law, witnesses and finite decision list from retained input."""
from math import gcd, lcm
from fractions import Fraction

PAGES = ("filtered_page_ranks", "schur_pages", "boardman_pages", "family_pages")


def _block(c, pair, record, stable, chain, step):
    c.need(type(record) is dict, "expected block report")
    goal = pair["goal"]
    source = goal["complex"]
    answer = pair["evidence"]["result"]["conclusion"]
    first = answer["stable_from"]
    report = dict(stable_from=first, stable_by_met=first <= stable)
    if not source["degrees"]:
        report.update(scope="empty_block", chain_bound=0, chain_at_most_met=True)
        if step is not None:
            report.update(translation=dict(status="empty_block"))
        c.same(record, report)
        return
    d = c.columns(source["d"], 12, 12)
    factor = lcm(*(x.denominator for col in d for x in col))
    c.need(factor.bit_length() <= 4096, "denominator scale too large")
    values = [int(x * factor) for col in d for x in col]
    if any(abs(x) > 1_000_000 for x in values):
        factor = Fraction(factor, gcd(*values))
    sign = -1 if source["grading"] == "chain" else 1
    law = dict(type="differential", degrees=[sign * k for k in source["degrees"]],
               matrix=[[int(x * factor) for x in row] for row in zip(*d, strict=True)])
    family = dict(kind="parametric", ring="Z", index="N", grading="cochain", assembly="product",
                  filtration="tail", target="chain_bound", variables=[], law=law)
    root = record["root"]
    claim, met = c.load("check_composition_conditions").check(family, root, 63, 2_000_000)
    c.need(met and claim["status"] == "certified", "uncovered differential")
    bound = claim["certificate"]["bound"]
    report.update(scope="selected_block", subject=family, root=root, scale=str(factor),
                  active_pages=[r for r, _, rank in answer["pages"] if rank],
                  chain_bound=bound, chain_at_most_met=bound <= chain)
    if step is not None:
        tower = dict(format=goal["format"], kind="convergence.strong", method="boardman_whole",
                     ring="Q", complex=source, filtration=goal["filtration"], step=step, compute_W=True)
        c.load("check_shtuka_bridges").compare_tower(tower, pair, record["translation"], c)
        report.update(translation=record["translation"])
    c.same(record, report)


def _conditions(c, op, data, result):
    if op == "compressed_tower":
        c.fields(data, "source block step stable_by chain_at_most")
        method, question = "schur_pages", dict(source=data["source"], block=data["block"])
        step = c.integer(data["step"], 0, 4096)
    else:
        c.fields(data, "operation data stable_by chain_at_most")
        method, question, step = data["operation"], data["data"], None
        c.need(method in PAGES, "expected page operation")
    stable = c.integer(data["stable_by"], 0, 33)
    chain = c.integer(data["chain_at_most"], 0, 12)
    c.fields(result, "subject original" + (" reduced" if method == "schur_pages" else ""))
    subject = result["subject"]
    c.replay(method, question, subject)
    _block(c, subject["pages"], result["original"], stable, chain, step)
    if method == "schur_pages":
        _block(c, subject["reduced_pages"], result["reduced"], stable, chain, step)


def _select(c, data, result):
    partial = "partial" in data
    c.fields(data, "operation candidates threshold" + (" partial start limit" if partial else ""))
    c.fields(result, "metric scope decisions witnesses" + (" covered complete next" if partial else ""))
    if partial:
        c.need(data["partial"] is True, "partial mode must be enabled")
    op = data["operation"]
    candidates, witnesses = data["candidates"], result["witnesses"]
    c.need(type(candidates) is list and 1 <= len(candidates) <= (256 if partial else 16) and type(witnesses) is list,
           "expected a bounded candidate list")
    rules = {
        "jets_erasure": ("common_dimension_at_least", 0, 12, lambda w: w["common_dimension"] >= t),
        "filtered_defect": ("shift_at_least", -33, 33,
                            lambda w: w["greatest_shift"] is None or w["greatest_shift"] >= t),
        "division_inclusion": ("nonvacuous_inclusion", 1, 1, lambda w: w["status"] == "included"),
        "realize_legs": ("realizable", 1, 1, lambda w: w["status"] == "realized"),
    }
    if op in PAGES + ("transport_page","discover_conditions","compressed_tower"):
        metric, lo, hi = "stable_by", 0, 33

        def test(w):
            if op in ("discover_conditions","compressed_tower"):
                w = w["subject"]
            return w["pages"]["evidence"]["result"]["conclusion"]["stable_from"] <= t
    else:
        c.need(op in rules, "unsupported candidate family")
        metric, lo, hi, test = rules[op]
    t = c.integer(data["threshold"], lo, hi)
    c.same([result["scope"], result["metric"]], ["listed_candidates", metric])
    ids, decisions = {}, []
    start = c.integer(data["start"],0,len(candidates)-1) if partial else 0
    end = min(len(candidates),start+c.integer(data["limit"],1,16)) if partial else len(candidates)
    covered = 0
    for index in range(start,end):
        item = candidates[index]
        if partial:
            row = result["decisions"][index-start]
            if row["status"] == "unresolved":
                # A refusal certifies nothing about the candidate, including why it failed.
                c.need(row["reason"] in ("capacity","outside_contract"), "unknown producer refusal")
                decisions.append(dict(index=index,status="unresolved",reason=row["reason"]))
                continue
        covered += 1
        key = c.digest(item)
        if key not in ids:
            c.need(len(ids) < len(witnesses), "missing candidate witness")
            ids[key] = len(ids)
            c.replay(op, item, witnesses[ids[key]])
        i = ids[key]
        witness = witnesses[i]
        status = "pass" if test(witness) else "fail"
        if op == "division_inclusion" and witness["status"] == "vacuous":
            status = "vacuous"
        decisions.append(dict(witness=i, status=status))
        if partial:
            decisions[-1]["index"]=index
    if partial:
        c.same([result["covered"],result["complete"],result["next"]],
               [covered,covered==len(candidates),end if end<len(candidates) else None])
    c.need(len(ids) == len(witnesses), "unbound candidate witness")
    c.same(result["decisions"], decisions)


def check(op, data, result, common):
    c = common
    if op in ("discover_conditions", "compressed_tower"):
        return _conditions(c, op, data, result)
    if op == "select_candidates":
        return _select(c, data, result)
    c.fields(data, "goal")
    c.need(data["goal"]["method"] == op, "wrong method")
    key = "joint" if op == "flag_joint" else "pages"
    c.fields(result, key)
    pair = result[key]
    c.fields(pair, "goal evidence")
    c.same(pair["goal"], data["goal"])
    c.solver_leaf(data["goal"], pair["evidence"])
