"""Build the standalone key-recovery research results dashboard.

The dashboard deliberately keeps modern known-answer tests in a separate data
section.  A passing KAT demonstrates compatible computation; it is never counted
as hidden-key recovery.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Iterable, Mapping


KAT_BOUNDARY = (
    "Compatibility checks validate cryptographic computation only. "
    "They are not key recovery, cryptanalysis, or evidence that production "
    "cryptography was broken."
)

_NUMERIC_FIELDS = {
    "operations",
    "total_operations",
    "preprocessing_operations",
    "certificate_operations",
    "execution_time_ns",
    "wall_ns",
    "time_ns",
    "execution_time_ms",
    "wall_ms",
    "memory_peak_bytes",
    "peak_memory_bytes",
    "peak_rss_bytes",
    "keyspace_size",
    "candidate_count",
    "repetition",
    "trial",
}
_BOOLEAN_FIELDS = {
    "success",
    "exact_recovery",
    "key_recovered",
    "certificate_correct",
    "certificate_verified",
    "reproducible",
    "passed",
}


def _coerce_cell(name: str, value: str) -> Any:
    """Coerce only documented measurement columns, preserving identifiers."""

    value = value.strip()
    if value == "":
        return None
    lowered = value.lower()
    if name in _BOOLEAN_FIELDS and lowered in {"true", "false", "yes", "no", "1", "0"}:
        return lowered in {"true", "yes", "1"}
    if name in _NUMERIC_FIELDS:
        try:
            return int(value)
        except ValueError:
            try:
                return float(value)
            except ValueError:
                return value
    return value


def read_results(path: str | Path) -> list[dict[str, Any]]:
    """Read raw benchmark CSV while retaining any unrecognised columns."""

    source = Path(path)
    with source.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError(f"results CSV has no header: {source}")
        rows = [
            {name: _coerce_cell(name, value or "") for name, value in row.items() if name is not None}
            for row in reader
        ]
    return rows


def read_json(path: str | Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as stream:
        return json.load(stream)


def _kat_rows(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [dict(row) for row in value if isinstance(row, Mapping)]
    if isinstance(value, Mapping):
        for key in ("tests", "vectors", "results", "known_answer_tests"):
            rows = value.get(key)
            if isinstance(rows, list):
                return [dict(row) for row in rows if isinstance(row, Mapping)]
        # A map keyed by algorithm is also accepted.
        rows = []
        for algorithm, result in value.items():
            if isinstance(result, Mapping):
                rows.append({"algorithm": algorithm, **dict(result)})
        return rows
    raise ValueError("KAT results must be a JSON object or array")


def _json_for_script(value: Any) -> str:
    """Serialize data for a script element without permitting tag termination."""

    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return (
        encoded.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


_TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark light">
<title>__TITLE__</title>
<style>
:root{--bg:#08111f;--panel:#111d2f;--panel2:#17263d;--ink:#f4f7fb;--muted:#b7c5d8;--line:#38516f;--accent:#65d5c7;--accent2:#8ab4ff;--good:#6ee7a2;--bad:#ff8c93;--warn:#ffd166;--shadow:0 12px 30px #0005;font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
*{box-sizing:border-box}body{margin:0;background:linear-gradient(145deg,#07101c,#0d1930 60%,#0a1424);color:var(--ink);line-height:1.5}.skip{position:absolute;left:-9999px}.skip:focus{left:1rem;top:1rem;z-index:20;background:#fff;color:#000;padding:.7rem;border-radius:.3rem}.wrap{max-width:1480px;margin:auto;padding:1.2rem}.hero{padding:2.4rem 0 1.4rem}.eyebrow{letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:750;font-size:.78rem}h1{font-size:clamp(2rem,4vw,4.2rem);line-height:1.02;max-width:16ch;margin:.4rem 0 1rem}h2{font-size:1.35rem;margin:0 0 .9rem}h3{font-size:1rem}.lede{max-width:74ch;color:var(--muted);font-size:1.08rem}.boundary{border-left:.42rem solid var(--warn);background:#352c16;padding:1rem 1.2rem;border-radius:.35rem;margin:1.2rem 0;color:#fff4ce}.panel{background:linear-gradient(145deg,var(--panel),var(--panel2));border:1px solid var(--line);border-radius:.7rem;padding:1rem;box-shadow:var(--shadow);margin:1rem 0}.filters{display:grid;grid-template-columns:repeat(4,minmax(9rem,1fr));gap:.8rem}.filters label{font-size:.82rem;color:var(--muted);font-weight:700}.filters select{display:block;width:100%;margin-top:.28rem;background:#091526;color:var(--ink);border:1px solid #587394;border-radius:.35rem;padding:.62rem}.cards{display:grid;grid-template-columns:repeat(6,minmax(8rem,1fr));gap:.8rem;margin:1rem 0}.card{background:#0d192a;border:1px solid var(--line);border-radius:.55rem;padding:.8rem;min-height:6.4rem}.card .value{font-size:1.5rem;font-variant-numeric:tabular-nums;font-weight:780}.card .label{font-size:.78rem;color:var(--muted)}.split{display:grid;grid-template-columns:1fr 1fr;gap:1rem}.chart{width:100%;height:280px;background:#091526;border:1px solid var(--line);border-radius:.4rem}.scroll{overflow:auto;max-height:34rem;border:1px solid var(--line);border-radius:.4rem}table{width:100%;border-collapse:collapse;font-size:.84rem}caption{text-align:left;padding:.6rem;color:var(--muted)}th,td{text-align:left;padding:.55rem .65rem;border-bottom:1px solid #304762;white-space:nowrap}th{position:sticky;top:0;background:#14243a;z-index:1}tbody tr:hover{background:#1b304b}.yes{color:var(--good);font-weight:750}.no{color:var(--bad);font-weight:750}.muted{color:var(--muted)}button{background:var(--accent);color:#061316;border:0;border-radius:.35rem;padding:.65rem .9rem;font-weight:800;cursor:pointer}button:focus,select:focus{outline:3px solid var(--accent2);outline-offset:2px}.assessment{white-space:pre-wrap;color:var(--muted)}code{color:#d5e5ff}footer{color:var(--muted);padding:2rem 0}.empty{padding:1rem;color:var(--muted)}
@media(max-width:980px){.cards{grid-template-columns:repeat(3,1fr)}.filters,.split{grid-template-columns:1fr 1fr}}
@media(max-width:580px){.cards,.filters,.split{grid-template-columns:1fr}.wrap{padding:.75rem}h1{font-size:2.2rem}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}
@media print{body{background:#fff;color:#111}.panel,.card{box-shadow:none;background:#fff;border-color:#aaa}.filters,button,.chart{display:none}.scroll{max-height:none;overflow:visible}.boundary{color:#111}.muted,.lede,.assessment,footer{color:#333}}
</style>
</head>
<body>
<a class="skip" href="#main">Skip to results</a>
<header class="wrap hero">
  <div class="eyebrow">Blinded inverse-problem experiment</div>
  <h1>Riemann Encabulator key-recovery challenge</h1>
  <p class="lede">Exact hidden-key recovery is compared with exhaustive search and applicable conventional educational solvers. Filters update every metric from the raw rows; preprocessing and certificate costs remain in scope.</p>
  <div class="boundary" role="note"><strong>Strict interpretation boundary.</strong> __KAT_BOUNDARY__</div>
</header>
<main id="main" class="wrap">
  <section class="panel" aria-labelledby="filter-title">
    <h2 id="filter-title">Key-recovery results</h2>
    <div class="filters">
      <label>Cipher<select id="cipherFilter"><option value="">All ciphers</option></select></label>
      <label>Difficulty<select id="difficultyFilter"><option value="">All difficulties</option></select></label>
      <label>Solver<select id="solverFilter"><option value="">All solvers</option></select></label>
      <label>Control type<select id="controlFilter"><option value="">All controls</option></select></label>
    </div>
    <div id="metrics" class="cards" aria-live="polite"></div>
    <button id="downloadButton" type="button">Download filtered CSV</button>
  </section>
  <div class="split">
    <section class="panel" aria-labelledby="success-title"><h2 id="success-title">Exact recovery by solver</h2><canvas id="successChart" class="chart" width="720" height="280" role="img" aria-describedby="successDescription"></canvas><p id="successDescription" class="muted"></p></section>
    <section class="panel" aria-labelledby="scaling-title"><h2 id="scaling-title">Scaling behaviour</h2><canvas id="scalingChart" class="chart" width="720" height="280" role="img" aria-describedby="scalingDescription"></canvas><p id="scalingDescription" class="muted"></p></section>
  </div>
  <section class="panel" aria-labelledby="raw-title"><h2 id="raw-title">Raw benchmark rows</h2><div class="scroll"><table id="resultsTable"><caption>Filtered key-recovery measurements</caption><thead></thead><tbody></tbody></table><div id="emptyResults" class="empty" hidden>No rows match the active filters.</div></div></section>
  <section class="panel" aria-labelledby="kat-title">
    <h2 id="kat-title">Modern cryptographic compatibility — separate known-answer tests</h2>
    <p class="boundary"><strong>Not a breaking result.</strong> __KAT_BOUNDARY__</p>
    <div class="scroll"><table id="katTable"><caption>Public known-answer vector results</caption><thead></thead><tbody></tbody></table></div>
  </section>
  <section class="panel" aria-labelledby="assessment-title"><h2 id="assessment-title">Final assessment and limitations</h2><div id="assessment" class="assessment"></div></section>
  <noscript><p class="boundary">JavaScript is required to filter the embedded data. The raw CSV and JSON files remain the authoritative results.</p></noscript>
</main>
<footer class="wrap">Standalone report: all styles, code and result data are embedded. No remote asset or analytics request is made.</footer>
<script id="researchPayload" type="application/json">__PAYLOAD__</script>
<script>
"use strict";
const payload=JSON.parse(document.getElementById("researchPayload").textContent);
const rawRows=Array.isArray(payload.results)?payload.results:[];
const kats=Array.isArray(payload.kats)?payload.kats:[];
const $=id=>document.getElementById(id);
const pick=(row,names,fallback="")=>{for(const n of names){if(row[n]!==undefined&&row[n]!==null&&row[n]!=="")return row[n]}return fallback};
const text=v=>v===null||v===undefined?"":String(v);
const bool=v=>v===true||v===1||["true","yes","pass","passed","accepted","verified","recovered","success"].includes(String(v).toLowerCase());
const finite=v=>{if(v===null||v===undefined)return null;if(typeof v==="string"&&v.trim()==="")return null;const n=Number(v);return Number.isFinite(n)?n:null};
const cipher=r=>text(pick(r,["cipher","family","cipher_family","system"]));
const difficulty=r=>text(pick(r,["difficulty","level","difficulty_level"]));
const solver=r=>text(pick(r,["solver","method","route"]));
const control=r=>text(pick(r,["control","control_type","case_type"],"challenge"));
const success=r=>bool(pick(r,["exact_recovery","key_recovered","success","recovered"]));
const operations=r=>finite(pick(r,["total_operations","operations","mathematical_operations"]));
const memory=r=>finite(pick(r,["peak_memory_bytes","memory_peak_bytes","peak_rss_bytes"]));
const keyspace=r=>finite(pick(r,["keyspace_size","candidate_count","search_space"]));
const timeNs=r=>{let v=finite(pick(r,["execution_time_ns","wall_ns","time_ns"]));if(v!==null)return v;v=finite(pick(r,["execution_time_ms","wall_ms"]));return v===null?null:v*1e6};
const cert=r=>pick(r,["certificate_correct","certificate_verified","certificate_status","certificate"],null);
const fmtInt=v=>v===null?"—":Math.round(v).toLocaleString("en-US");
const fmtBytes=v=>{if(v===null)return"—";const u=["B","KiB","MiB","GiB"];let i=0;while(v>=1024&&i<u.length-1){v/=1024;i++}return `${v.toFixed(i?1:0)} ${u[i]}`};
const fmtTime=ns=>{if(ns===null)return"—";if(ns<1e3)return`${ns.toFixed(0)} ns`;if(ns<1e6)return`${(ns/1e3).toFixed(1)} µs`;if(ns<1e9)return`${(ns/1e6).toFixed(2)} ms`;return`${(ns/1e9).toFixed(2)} s`};
const median=values=>{const a=values.filter(v=>v!==null).sort((a,b)=>a-b);if(!a.length)return null;const m=Math.floor(a.length/2);return a.length%2?a[m]:(a[m-1]+a[m])/2};
const escapeCsv=v=>{const s=text(v);return /[",\r\n]/.test(s)?`"${s.replaceAll('"','""')}"`:s};
function unique(fn){return[...new Set(rawRows.map(fn).filter(Boolean))].sort((a,b)=>a.localeCompare(b,undefined,{numeric:true}))}
function fillFilter(id,values){const select=$(id);for(const value of values){const option=document.createElement("option");option.value=value;option.textContent=value;select.append(option)}}
fillFilter("cipherFilter",unique(cipher));fillFilter("difficultyFilter",unique(difficulty));fillFilter("solverFilter",unique(solver));fillFilter("controlFilter",unique(control));
const filters=["cipherFilter","difficultyFilter","solverFilter","controlFilter"];
function filtered(){const wanted=filters.map(id=>$(id).value);return rawRows.filter(r=>(!wanted[0]||cipher(r)===wanted[0])&&(!wanted[1]||difficulty(r)===wanted[1])&&(!wanted[2]||solver(r)===wanted[2])&&(!wanted[3]||control(r)===wanted[3]))}
function metric(label,value){const d=document.createElement("div");d.className="card";const v=document.createElement("div");v.className="value";v.textContent=value;const l=document.createElement("div");l.className="label";l.textContent=label;d.append(v,l);return d}
function renderMetrics(rows){const recovered=rows.filter(success).length;const certificateRows=rows.filter(r=>cert(r)!==null);const certOk=certificateRows.filter(r=>bool(cert(r))).length;const totalOps=rows.map(operations).filter(v=>v!==null).reduce((a,b)=>a+b,0);const peak=rows.map(memory).filter(v=>v!==null);const box=$("metrics");box.replaceChildren(metric("Exact keys recovered",`${recovered} / ${rows.length}`),metric("Success rate",rows.length?`${(100*recovered/rows.length).toFixed(1)}%`:"—"),metric("Median total time",fmtTime(median(rows.map(timeNs)))),metric("Total measured operations",fmtInt(totalOps)),metric("Peak measured memory",fmtBytes(peak.length?Math.max(...peak):null)),metric("Correct certificates",certificateRows.length?`${certOk} / ${certificateRows.length}`:"—"))}
function drawAxes(ctx,w,h,xlabel,ylabel){ctx.strokeStyle="#7892b2";ctx.fillStyle="#c5d2e4";ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(48,12);ctx.lineTo(48,h-40);ctx.lineTo(w-12,h-40);ctx.stroke();ctx.font="12px system-ui";ctx.fillText(xlabel,w/2-35,h-10);ctx.save();ctx.translate(14,h/2+30);ctx.rotate(-Math.PI/2);ctx.fillText(ylabel,0,0);ctx.restore()}
function canvas(id){const c=$(id);const ratio=window.devicePixelRatio||1;const width=Math.max(300,c.clientWidth);const height=280;c.width=width*ratio;c.height=height*ratio;const ctx=c.getContext("2d");ctx.scale(ratio,ratio);ctx.clearRect(0,0,width,height);return[c,ctx,width,height]}
function renderSuccess(rows){const groups=new Map();for(const r of rows){const key=solver(r)||"unspecified";const g=groups.get(key)||[0,0];g[1]++;if(success(r))g[0]++;groups.set(key,g)}const entries=[...groups].sort((a,b)=>a[0].localeCompare(b[0]));const[,ctx,w,h]=canvas("successChart");drawAxes(ctx,w,h,"solver","exact recovery %");const span=Math.max(1,w-78);const bw=entries.length?Math.max(8,Math.min(70,span/entries.length*.62)):0;entries.forEach(([name,[ok,n]],i)=>{const x=55+(i+.5)*span/entries.length;const rate=ok/n;const bh=rate*(h-62);ctx.fillStyle="#65d5c7";ctx.fillRect(x-bw/2,h-40-bh,bw,bh);ctx.fillStyle="#f4f7fb";ctx.textAlign="center";ctx.fillText(`${(rate*100).toFixed(0)}%`,x,h-46-bh);ctx.save();ctx.translate(x,h-32);ctx.rotate(-.35);ctx.fillText(name.slice(0,18),0,0);ctx.restore()});$("successDescription").textContent=entries.length?entries.map(([n,[ok,total]])=>`${n}: ${ok} of ${total}`).join("; "):"No matching recovery rows."}
function renderScaling(rows){const points=rows.map(r=>({x:keyspace(r),y:timeNs(r),s:solver(r)||"unspecified"})).filter(p=>p.x>0&&p.y>0);const[,ctx,w,h]=canvas("scalingChart");drawAxes(ctx,w,h,"log10 keyspace","log10 time (ns)");if(!points.length){$("scalingDescription").textContent="No matching rows contain both keyspace size and execution time.";return}const xs=points.map(p=>Math.log10(p.x)),ys=points.map(p=>Math.log10(p.y));const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);const colors=["#65d5c7","#8ab4ff","#ffd166","#ff8c93","#caa8ff","#72d6ff"];const solvers=[...new Set(points.map(p=>p.s))].sort();points.forEach(p=>{const x=48+(Math.log10(p.x)-xmin)/(xmax-xmin||1)*(w-64);const y=h-40-(Math.log10(p.y)-ymin)/(ymax-ymin||1)*(h-56);ctx.beginPath();ctx.fillStyle=colors[solvers.indexOf(p.s)%colors.length];ctx.arc(x,y,4,0,Math.PI*2);ctx.fill()});$("scalingDescription").textContent=`${points.length} measurements plotted. Colours, in order: ${solvers.join(", ")}. Axes use base-10 logarithms.`}
function cell(value){const td=document.createElement("td");if(typeof value==="boolean"){td.textContent=value?"yes":"no";td.className=value?"yes":"no"}else if(value&&typeof value==="object")td.textContent=JSON.stringify(value);else td.textContent=text(value);return td}
function renderTable(rows){const table=$("resultsTable"),head=table.tHead,body=table.tBodies[0];head.replaceChildren();body.replaceChildren();const preferred=["case_id","cipher","family","difficulty","solver","control_type","exact_recovery","success","keyspace_size","operations","total_operations","execution_time_ns","wall_ns","peak_memory_bytes","certificate_correct"];const present=new Set(rows.flatMap(r=>Object.keys(r)));const columns=[...preferred.filter(k=>present.has(k)),...[...present].filter(k=>!preferred.includes(k)).sort()];if(columns.length){const tr=document.createElement("tr");for(const name of columns){const th=document.createElement("th");th.scope="col";th.textContent=name.replaceAll("_"," ");tr.append(th)}head.append(tr)}for(const row of rows){const tr=document.createElement("tr");for(const name of columns)tr.append(cell(row[name]));body.append(tr)}$("emptyResults").hidden=rows.length!==0;table.hidden=rows.length===0}
function katPass(row){return bool(pick(row,["passed","success","match","verified","status"]))}
function renderKats(){const table=$("katTable"),head=table.tHead,body=table.tBodies[0];const preferred=["algorithm","variant","vector_id","source","passed","status","expected","actual"];const present=new Set(kats.flatMap(r=>Object.keys(r)));const columns=[...preferred.filter(k=>present.has(k)),...[...present].filter(k=>!preferred.includes(k)).sort()];const tr=document.createElement("tr");for(const name of columns){const th=document.createElement("th");th.scope="col";th.textContent=name.replaceAll("_"," ");tr.append(th)}head.append(tr);for(const row of kats){const line=document.createElement("tr");for(const name of columns){const td=cell(row[name]);if(["passed","status","success","match","verified"].includes(name)){td.className=katPass(row)?"yes":"no"}line.append(td)}body.append(line)}}
function assessmentText(){const s=payload.summary||{};const d=payload.decision||{};const values=[];if(d.classification||d.reason){values.push(`DECISION\n${text(d.classification||"inconclusive")}\n${text(d.reason||"")}`)}if(d.criteria){values.push(`SEVEN-CRITERIA GATE\n${JSON.stringify(d.criteria,null,2)}`)}for(const key of ["limitations","negative_results"]){if(s[key]!==undefined){const value=typeof s[key]==="string"?s[key]:JSON.stringify(s[key],null,2);values.push(`${key.replaceAll("_"," ").toUpperCase()}\n${value}`)}}return values.join("\n\n")||"Inconclusive. Consult the raw benchmark data and research report."}
function update(){const rows=filtered();renderMetrics(rows);renderSuccess(rows);renderScaling(rows);renderTable(rows)}
for(const id of filters)$(id).addEventListener("change",update);window.addEventListener("resize",()=>{const rows=filtered();renderSuccess(rows);renderScaling(rows)});
$("downloadButton").addEventListener("click",()=>{const rows=filtered();const cols=[...new Set(rows.flatMap(r=>Object.keys(r)))];const csv=[cols.map(escapeCsv).join(","),...rows.map(r=>cols.map(c=>escapeCsv(r[c])).join(","))].join("\r\n");const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));a.download="filtered-key-recovery-results.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)});
$("assessment").textContent=assessmentText();renderKats();update();
</script>
</body>
</html>
'''


def build_dashboard(
    summary: Mapping[str, Any],
    results: Iterable[Mapping[str, Any]],
    kats: Any,
    *,
    title: str = "Riemann Encabulator — Key-Recovery Results",
) -> str:
    """Return a deterministic, self-contained interactive HTML document."""

    if not isinstance(summary, Mapping):
        raise TypeError("summary must be a mapping")
    from .report import assess as assess_report
    safe_summary = {key: value for key, value in summary.items()
                    if key not in {"verdict", "final_assessment", "assessment"}}
    classification, reason, raw_criteria = assess_report(safe_summary)
    criterion_names = (
        "correctness_not_worse", "certificates_valid", "cost_interval_below_one",
        "full_cost_included", "independent_rerun_same_direction",
        "ablation_supports_mathematics", "leakage_excluded",
    )
    decision = {"classification": classification, "reason": reason,
                "criteria": {name: raw_criteria.get(name) for name in criterion_names}}
    payload = {
        "format": "encabulator-key-recovery-dashboard-v1",
        "summary": safe_summary,
        "decision": decision,
        "results": [dict(row) for row in results],
        "kats": _kat_rows(kats),
        "interpretation_boundary": KAT_BOUNDARY,
    }
    return (
        _TEMPLATE.replace("__TITLE__", title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        .replace("__KAT_BOUNDARY__", KAT_BOUNDARY)
        .replace("__PAYLOAD__", _json_for_script(payload))
    )


def generate_dashboard(
    summary_path: str | Path,
    results_path: str | Path,
    kats_path: str | Path,
    output_path: str | Path,
    *,
    title: str = "Riemann Encabulator — Key-Recovery Results",
) -> Path:
    """Load result artifacts and write the standalone dashboard."""

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    document = build_dashboard(
        read_json(summary_path), read_results(results_path), read_json(kats_path), title=title
    )
    output.write_text(document, encoding="utf-8", newline="\n")
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--kats", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--title", default="Riemann Encabulator — Key-Recovery Results")
    args = parser.parse_args(argv)
    generate_dashboard(args.summary, args.results, args.kats, args.out, title=args.title)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
