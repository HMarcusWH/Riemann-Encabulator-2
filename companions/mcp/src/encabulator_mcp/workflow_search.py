"""Deterministic guide lookup. Examples are operands, never inferred claims."""
from collections import Counter
from functools import lru_cache
import math
import re
import unicodedata

from .failures import Code, ToolFailure

STOP = set("""a an all also am and any are as ask at be been before both but by can could did do does
each either every for from get give given had has have help here how i if in into is it its just like
look make me my need of on one only or other our out please should show so some such than that the
their them then there these they this those to us use using want was way we what when where which who
will with would you your have under compute find check tell know still result test prove same""".split())


COMMON = set("next term local model observation look measurement step procedure failed bound false "
             "answer result set work smaller smallest possible try help separate old replay see "
             "come give previous starting value time action thing know true mean please question".split())
OUTSIDE = re.compile(r"\b(weather|rain|captions?|translat(?:e|ing|ion) (?!filtration|map|operator|tower)|"
                     r"stock price|lyrics?|recipe|paint|travel|speech|printer|flight|train (?:from|to)|"
                     r"restaurant|email|summarize the news)\b", re.I)


def tokens(text):
    text = unicodedata.normalize("NFKC", text.replace("ℤ", " integer ").replace("ℚ", " rational ").casefold())
    text = re.sub(r"\blim\s*\^?\s*1\b", "lim1", text)
    words = re.findall(r"[^\W_]+", text)
    return [w[:-1] if len(w)>4 and w.endswith("s") and not w.endswith(("ss","is")) else w
            for w in words if w not in STOP and (len(w) >= 2 or w in ("q","z"))]


@lru_cache(maxsize=1)
def _index():
    from .workflows import _book
    docs, phrases, freq = {}, {}, Counter()
    for key, w in _book()["workflows"].items():
        labels = [word for ids in w["links"].values() for word in ids]
        aliases = w["aliases"]
        phrases[key] = [tuple(tokens(s)) for s in aliases]
        text = " ".join([w["title"]]*3 + [w["inputs"]]*2 + aliases*3 +
                        [w["actions"], w["review"], *w["tools"], *labels])
        docs[key] = Counter(tokens(text))
        freq.update(docs[key].keys())
    return docs, phrases, {w: math.log((len(docs)+1)/(n+0.5)) for w,n in freq.items()}



# Only complete intents select a mathematical operation. Keep generic language
# in the ordinary ranking (e.g. "jet" may mean a kernel moment or Taylor data).
SHTUKA_TASKS = {
    "absolute shtuka": "compressed_tower",
    "shtuka": "compressed_tower",
    "shtuka schur compression": "schur_pages",
    "schur compression": "schur_pages",
    "schur cancellation": "schur_pages",
    "compare schur pages": "schur_pages",
    "independent review of shtuka": "compressed_tower",
    "independent absolute shtuka review": "compressed_tower",
    "nonuniform convergence of pages": "family_pages",
    "schur page comparison": "schur_pages",
    "integral schur pages": "schur_pages",
    "weighted jets": "jets_lift",
    "weighted taylor jets": "jets_lift",
    "jets at infinity": "jets_lift",
    "recover jets after a known erasure": "jets_erasure",
    "weighted jet erasure": "jets_erasure",
    "jet erasure recovery": "jets_erasure",
    "nonuniform convergence": "family_pages",
    "nonuniform page convergence": "family_pages",
    "nonuniform family": "family_pages",
    "filtration interval intersections": "interval_intersections",
    "independent shtuka review": "compressed_tower",
    "independent review of absolute shtuka": "compressed_tower",
}


def _shtuka_task(question):
    from .shtuka import _checker
    text = " ".join(question.casefold().replace("-", " ").replace("_", " ").split())
    review = text.startswith(("independent ", "replay ", "review ", "check "))
    clean = re.sub(r"^(?:(?:independent )?review(?: of)?|replay|check) ", "", text)
    clean = clean.removeprefix("shtuka:").strip()
    op = SHTUKA_TASKS.get(text) or SHTUKA_TASKS.get(clean) or clean.replace(" ", "_")
    if op in _checker().catalogue():
        return op, review
    return None


def _shtuka_match(profile, op, review):
    from .registry import advertised
    from .service import capabilities
    from .shtuka import describe
    target = profile if "shtuka" in advertised(profile) else "solver"
    entry = describe(op)["operations"][op]
    row = dict(id="shtuka:" + op, guide="shtuka:" + op, operation=op, title=entry["description"],
               profile=target, status="reconnect")
    if profile == target:
        actions = capabilities(profile, ["shtuka"], subject=op, shtuka_data=entry["example"]["data"],
                               action="check" if review else None)["tools"]["shtuka"]["actions"]
        check_only = review or not actions["solve"]
        row.update(actions=actions, status="checker_only" if check_only else "ready",
                   tool="shtuka", arguments=entry["example"] if not check_only else
                   dict(action="catalogue", operation=op))
        if check_only:
            row.update(example=entry["example"], next_action="Keep the original operation and data. "
                       "Use action=check with those inputs and the complete evidence.")
    else:
        row["example"] = entry["example"]
    return dict(profile=profile, status="matched", candidates=[row])


def rank(question):
    """Return possible tasks, never a proof rule. Domain ambiguity may need clarification."""
    from .workflows import _book
    rows = _book()["workflows"]
    key = question.strip().upper()
    if key in rows:
        return [key]
    # Exact contract names and registered aliases take precedence over a
    # corpus-dependent keyword score. A shared alias stays ambiguous.
    normalized = " ".join(re.split(r"[ _-]+", key))
    exact = [k for k, row in rows.items() if any(
        normalized == " ".join(re.split(r"[ _-]+", a.upper())) for a in row["aliases"])]
    if len(exact) == 1 and rows[exact[0]].get("selector","").startswith("composition:"):
        return exact
    if re.fullmatch(r"[WFJ]\d+", key):
        return []
    if OUTSIDE.search(question):
        return []
    task = _shtuka_task(question)
    if task:
        return ["shtuka:" + task[0]]
    query = tokens(question)
    # A generic mention of observations, measurements or a model supplies no
    # mathematical task. Require an object or operation specific to a guide.
    if not set(query) - COMMON:
        return []
    docs, phrases, idf = _index()
    seen = set(query)
    values = []
    for key, doc in docs.items():
        matches = set(doc).intersection(seen) - COMMON
        phrase = max((len(p) for p in phrases[key] if p and (len(p) > 1 or idf.get(p[0],0) >= 2.5) and
                      any(tuple(query[i:i+len(p)]) == p for i in range(len(query)))), default=0)
        if not matches or (not phrase and len(matches) < 2 and max(idf[w] for w in matches) < 3.5):
            continue
        score = sum(idf[w]*doc[w]/(doc[w]+1.4) for w in sorted(matches)) + 2.8*phrase
        values.append((-score,key))
    return [key for score,key in sorted(values)[:3] if score <= -2.7]


def search(profile, question):
    from .workflows import _book, _handoff
    from .service import capabilities
    if not isinstance(question,str) or not 1 <= len(question.strip()) <= 1024:
        raise ToolFailure(Code.INVALID, "Provide one mathematical task of 1–1024 characters.")
    book = _book()
    key = question.strip().upper()
    if key in book["journeys"]:
        return dict(profile=profile, status="matched", candidates=[
            dict(id=key, title=book["journeys"][key]["title"], guide="journey:"+key)])
    ids = rank(question)
    if ids and ids[0].startswith("shtuka:"):
        return _shtuka_match(profile, *_shtuka_task(question))
    rows = book["workflows"]
    example = None
    if re.search(r"\b(review|replay|stored|existing|recheck|check.only)\b", question, re.I):
        # Users may have no producer or only a question about a packaged example.
        # A name selects an example, never a proof for caller-supplied data.
        kinds = {s for row in rows.values() for s in row["links"].get("compositions", [])}
        matches = [s for s in sorted(kinds) if re.search(
            r"\b" + re.escape(s).replace("_", r"[ _-]") + r"\b", question, re.I)]
        if len(matches) == 1:
            example = dict(profile="solver-composition", guide="review:" + matches[0],
                scope="Separate computational example only. Check its own question and proof together.")
            if not ids and not OUTSIDE.search(question):
                ids = ["W59"]
    if not ids:
        out = bool(OUTSIDE.search(question))
        return dict(profile=profile, status="outside_scope" if out else "clarify", candidates=[],
                    next_action="No matching mathematical workflow." if out else
                    "Supply the original object, domain, requested conclusion and any failed check or proof.")
    candidates = []
    for key in ids:
        row = rows[key]
        target = _handoff(profile, row)["profile"]
        item = dict(id=key, title=row["title"], guide="workflow:"+key,
                    inputs=row["inputs"], profile=target)
        if row["status"] == "offline":
            item.update(status="offline")
        elif target != profile:
            item.update(status="reconnect")
        else:
            kind = row["links"].get("compositions", [None])[0]
            live = capabilities(profile, row["tools"], subject=kind)["tools"]
            check = live.get("composition_solve", {}).get("actions")
            item.update(status="ready" if all(r["available"] for r in live.values()) else
                        "checker_only" if check and check["check"] else "inspect_actions",
                        actions=check or {name: r["available"] for name,r in live.items()})
        candidates.append(item)
    result = dict(profile=profile,status="matched",candidates=candidates)
    if example is not None:
        result["stored_example"] = example
    if ids[0] == "W17":
        result["clarify"] = "Which ring and shared variable order? Is a decision sufficient or must the proof join every panel?"
    elif len(tokens(question)) <= 2 and not re.fullmatch(r"[WF]\d\d", question.strip().upper()):
        result["clarify"] = "Which object and target do you mean? Supply " + rows[ids[0]]["inputs"] + "."
    return result
