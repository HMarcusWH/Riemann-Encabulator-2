"""Rebuild the standalone interactive study from the published evidence."""
import csv
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
ARMS = 'native single plain sympy hybrid'.split()


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def rows(path):
    with (ROOT / path).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def package():
    reg = read('data/registry.json')
    inputs = {q['id']: q for q in read('data/public.json')}
    follow = read('data/followup.json')
    bank, proofs, index = {}, [], {}

    def intern(x):
        y = {k: x.get(k) for k in ['status', 'candidate', 'proof', 'witness', 'bytes', 'copied', 'error'] if x.get(k)}
        key = json.dumps(y, sort_keys=True)
        if key not in index:
            index[key] = len(proofs)
            proofs.append(y)
        return index[key]

    for row in rows('data/outcomes.csv'):
        i, arm = row['id'], row['arm']
        item = reg[i + '/' + arm]
        assert item['status'] == row['status']
        if i not in bank:
            bank[i] = {k: row[k] for k in ['id','family','domain','kind','split','category','description']}
            bank[i].update(goal=inputs[i].get('goal'), runs={}, follow=follow.get(i))
        bank[i]['runs'][arm] = [intern(item)] + [
            int(row[k]) if row[k] else None for k in
            ('wall','construction','verify','cache','attempts','ops','bits','core')]
    for i, obj in read('data/bm.json').items():
        bank[i]['runs']['bm'] = [intern(obj)]
    for t in read('data/transfer.json'):
        bank[t['id']]['reuse'] = [t['source'].split('/')[0], t['attempts'], int(median(t['ns']))]
    full = list(bank.values())
    assert len(full) == 71 and all(set(ARMS) <= set(r['runs']) for r in full)
    native = [(r, proofs[r['runs']['native'][0]]) for r in full]
    yes = [(r,p) for r,p in native if p['status'] == 'proved']
    assert len(yes) == 50 and sum(bool(p.get('copied')) for r,p in yes) == 2
    assert sum(r['category']=='known' and not p.get('copied') for r,p in yes) == 36
    assert sum(r['split']=='holdout' for r,p in yes) == 7
    scale = {}
    for name, exp in [('implicit','m'),('explicit','p')]:
        scale[name] = data = {}
        for row in rows(f'scale/evidence/{name}.csv'):
            pack = data.setdefault(row[exp], {})
            pack.setdefault(row['method'], []).append(int(row['ns']))
            if name == 'implicit':
                pack['bits'] = int(row['z_bits'])
            elif row['method']=='scan':
                pack['count'] = int(row['value'])
    cert = read('spectral/evidence/cert.json')
    outcomes = [r[2] for r in cert['real']]
    assert outcomes.count('pass') == 164 and outcomes.count('fail') == 76
    assert [r[0] for r in cert['real']] == list(range(1,241))
    assert len(cert['finite']) == 672
    return dict(cases=full, proofs=proofs, scale=scale, intervals=[int(r=='pass') for r in outcomes],
                finite=[[r[0],r[3],r[4],r[7]] for r in cert['finite']])


PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Encabulator · Theorem discovery</title>
<style>
:root{--ink:#162d30;--dim:#516669;--paper:#f8f7f2;--line:#d8deda;--yes:#147363;--copy:#67b2a4;--no:#c65736;--unknown:#d7dfdf;--support:#dfa735;--green:#e6f1ea;--mono:ui-monospace,Consolas,"Liberation Mono",monospace}
*{box-sizing:border-box}body{margin:0;background:var(--paper);font:15px/1.5 system-ui,sans-serif;color:var(--ink);font-variant-numeric:tabular-nums}
h1,h2,h3,p{margin:0}h1,h2,h3{font:normal 48px/1.09 Georgia,serif;letter-spacing:-.033em}h2{font-size:30px}h3{font-size:24px}p{max-width:80ch}small,.small{font-size:13px;color:var(--dim)}
header{background:var(--ink);color:white}header>div,main,footer{max-width:1220px;margin:auto;padding:0 4%}
header>div,.row,.between,.key,.tabs,.brand{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.between,header>div{justify-content:space-between}.brand{font:21px Georgia,serif;letter-spacing:.01em}nav{display:flex;gap:22px}nav button{background:none;color:#c2d9d5;padding:20px 0 16px;border-radius:0;border:none;border-bottom:4px solid transparent;font-weight:500}nav button[aria-current=true]{color:white;border-color:#75d6b6}nav button:hover{background:none;color:white}
button,input,select{border:1px solid #c6d1ce;border-radius:6px;background:white;font:500 13px/1.35 system-ui;color:var(--ink);padding:9px 11px;max-width:100%;cursor:pointer}button:hover,button[aria-pressed=true]{background:var(--green);border-color:#88b3a6}button:disabled{opacity:.35;cursor:auto}input[type=search]{cursor:text}input[type=range]{accent-color:var(--yes);padding:0;margin:0;width:100%}button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #1377bd;outline-offset:2px}
main{padding-top:34px}section{display:grid;gap:21px}section[hidden],[hidden]{display:none!important}
.intro{display:grid;gap:9px}.intro p{font-size:16px;color:var(--dim);max-width:87ch}
.eyebrow,.label{font:600 11px/1.45 var(--mono);text-transform:uppercase;letter-spacing:.09em;color:var(--yes)}
.stats{display:grid;grid-template-columns:repeat(4,1fr);padding:16px 0;border-block:1px solid #bdc9c5}
.stat{padding:0 22px;border-right:1px solid var(--line);font-size:13px;color:var(--dim)}.stat:first-child{padding-left:0}.stat:last-child{border:0}.stat b{font:37px/1.16 Georgia,serif;display:block;color:var(--ink)}.stat em{font:23px Georgia;color:#667a77}
.box{padding:22px 25px;background:#fff;border:1px solid var(--line);border-radius:10px;min-width:0}
.stack{display:grid;gap:14px;align-content:start;min-width:0}.key{gap:8px 17px;font-size:12px;color:var(--dim)}.key span,.badge{display:inline-flex;gap:6px;align-items:center;font-size:12px;white-space:nowrap}.key i,.badge i{width:11px;height:11px;border-radius:2px;flex:none}
.proved{background:var(--yes)}.copied{background:repeating-linear-gradient(120deg,#6cb6a8,#6cb6a8 3px,#bfe2d7 3px,#bfe2d7 5px)}.supported{background:var(--support)}.falsified{background:var(--no)}.unresolved{background:var(--unknown)}
.arm{display:grid;grid-template-columns:114px 1fr 66px 95px;align-items:center;gap:12px;min-height:38px;padding:0 5px 0 0}.arm.active{background:#eef6f1;border-radius:5px}
.arm button.name{text-align:left;padding:7px 8px;font-weight:600;border:1px solid transparent;background:none}.name:hover{text-decoration:underline}.arm.active button.name{color:var(--yes)}.bar{display:flex;gap:0;height:23px;background:#eef1ef}.bar button{border:0;border-right:1px solid #fff;border-radius:0;padding:0;min-width:0;color:white;font:600 12px var(--mono);overflow:hidden}.bar .unresolved,.bar .supported{color:var(--ink)}.bar button:hover{filter:brightness(.9)}.arm.head{min-height:20px;font-size:11px;color:var(--dim)}.arm span:nth-last-child(-n+2){text-align:right}.number{font:13px var(--mono)}.rule{border-top:1px solid var(--line);padding-top:12px}.muted{color:var(--dim)}.filters{display:flex;flex-wrap:wrap;gap:8px}.grid{display:grid;grid-template-columns:1.1fr 1fr;gap:16px;align-items:start;min-width:0}.grid>*{min-width:0}
#ledger{scroll-margin-top:18px}.ledgerList{background:#fff;border:1px solid var(--line);border-radius:9px;overflow:hidden}.case{border:none;border-bottom:1px solid #e4e7e4;display:flex;width:100%;align-items:center;justify-content:space-between;border-radius:0;padding:10px 13px;text-align:left;gap:8px}.case small{display:block;font:11px var(--mono);margin-top:4px}.case[aria-pressed=true]{box-shadow:inset 4px 0 var(--yes)}.case:last-child{border:0}.case .badge{font-weight:400}.pill{background:var(--green);color:#13584e;padding:3px 8px;border-radius:4px}
pre,code,.mono{font:13px/1.5 var(--mono);overflow-wrap:anywhere;white-space:pre-wrap}pre{background:#eff4f1;padding:12px;max-height:245px;overflow:auto;border-radius:5px}summary{cursor:pointer;font-size:14px;font-weight:600}summary+p{margin-top:7px}.math{font:19px/1.6 Georgia,serif;background:#eff4f1;padding:10px 14px;overflow-wrap:anywhere;border-radius:5px}.math sub,.math sup{font-size:70%}
#detail{overflow-wrap:anywhere}.compact{gap:8px}#detail p,.bodycopy{font-size:14px}.red{color:#a23f25}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.metrics b{display:block;font:14px var(--mono);margin-top:4px}.metrics div{font-size:12px;color:var(--dim)}
.tabs{gap:6px}.tabs button{font-size:12px;padding:6px 9px}.tabs button[aria-pressed=true]{background:var(--ink);color:white;border-color:var(--ink)}
footer{margin:31px auto 36px;color:var(--dim);font-size:12px}footer p{border-top:1px solid var(--line);padding-top:14px;max-width:none}.readout{font:24px Georgia,serif}#curve{width:100%;display:block}.swatch{background:var(--ink)}#sim{display:flex;gap:4px;flex-wrap:wrap}#sim button{flex:1;padding:8px 4px;font:15px var(--mono)}.heads{color:var(--yes);font-weight:bold}.heat{display:grid;grid-template-columns:repeat(24,1fr);gap:3px}.heat span{aspect-ratio:1.3;border-radius:2px;cursor:crosshair}.heat .chosen{outline:2px solid var(--ink);outline-offset:1px}.ruler{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px}.ruler :last-child{text-align:right}.ruler :nth-child(2){text-align:center}
@media(max-width:850px){.grid{grid-template-columns:1fr}.stats{grid-template-columns:1fr 1fr;row-gap:16px}.stat:nth-child(2n){border:0}.stat:nth-child(3){padding-left:0}.stat{padding-right:10px}.box{padding:17px}.arm{grid-template-columns:86px 1fr 53px 70px;gap:6px}.arm .number{font-size:12px}.arm button.name{font-size:12px}.heat{gap:2px}}
@media(max-width:620px){header>div{gap:0;padding-top:13px}nav{width:100%;gap:0;justify-content:space-between}nav button{padding:13px 0 9px}main{padding-top:24px}h1{font-size:36px}h2{font-size:26px}.stat b{font-size:31px}.stat{font-size:12px}.intro p{font-size:14px}.filters>*{flex:auto}.box{padding:14px}.arm{grid-template-columns:60px 1fr 41px 59px;gap:4px}.arm button.name{padding:7px 2px}.arm .number{font-size:11px}.arm.head{font-size:10px}.bar button{font-size:10px}.grid{gap:12px}.case{padding:10px}.case small{font-size:10px}.metrics{grid-template-columns:1fr 1fr}.heat span{aspect-ratio:.85}.key{gap:5px 12px}.readout{font-size:21px}}
@media print{header,nav{background:white;color:var(--ink)}nav{display:none}*{print-color-adjust:exact}section[hidden]{display:grid!important;break-before:page}.box,.stats{break-inside:avoid}}
</style></head><body>
<header><div><div class="brand"><svg width="31" height="31" viewBox="0 0 32 32" aria-hidden="true"><path fill="none" stroke="#8edcbf" stroke-width="1.4" d="M16 2 29 9 29 23 16 30 3 23 3 9Z M16 2V17L3 23 M16 17 29 23 M3 9 16 17 29 9"/><circle cx="16" cy="17" r="3" fill="#ffefda"/></svg> Encabulator</div>
<nav aria-label="Study sections"><button data-view="blind" aria-current="true">Blind study</button><button data-view="rings">Scaling</button><button data-view="spectral">Spectral test</button></nav></div></header>
<main>
<section id="blind">
<div class="intro"><div class="eyebrow">01 &nbsp; / &nbsp; Frozen benchmark &nbsp; · &nbsp; 13 Dec 2026</div>
<h1>From predictions to proofs</h1>
<p>The native search produced 50 independently checked results across 71 tasks. Two repeated a supplied law. Single-pass and hybrid search each proved one more case than native recursion.</p></div>
<div class="stats">
<div class="stat"><b>50 <em>/ 71</em></b>Native proofs, including repeats</div>
<div class="stat"><b>36 <em>/ 44</em></b>Known laws rediscovered, repeats excluded</div>
<div class="stat"><b>7 <em>/ 13</em></b>Held-out tasks proved</div>
<div class="stat"><b>6 <em>/ 46</em></b>Sequence cases with a refutation</div>
</div>
<div class="box stack">
<div class="between"><h2>Five searches, same cases</h2><div class="filters"><select id="kind" aria-label="Task type"><option value="">All task types</option><option value="seq">Sequences</option><option value="ode">Differential equations</option></select>
<select id="split" aria-label="Split"><option value="">All splits</option><option value="main">Main</option><option value="holdout">Held out</option><option value="transfer">Transfer destinations</option></select>
<select id="category" aria-label="Category"><option value="">All categories</option><option value="known">Known</option><option value="hidden">Hidden</option><option value="false">False supplied claim</option></select></div></div>
<div class="key" id="legend"></div><div id="chart"></div>
<div class="between small"><span id="selectedCounts" aria-live="polite"></span><button id="different" aria-pressed="false">Only disagreements</button></div>
<div class="small rule">Select a bar segment to inspect its cases. Proof totals include exact repeats. Search times are medians of three-run case medians, excluding proof work. The four figures above always show the full native study.</div>
<details><summary>What each search could try</summary><p class="small">Native and single-pass share up to 16 sequence solves. Both try lags 1–8 and ratios through degree 3. Native then tries differences and parity subsequences, while single-pass tries lags 9–12. Plain uses direct big integers. SymPy uses exact nullspaces. Hybrid adds rational generating-function search when native abstains on a sequence. The extra hybrid work falls outside the matched budget.</p>
<p class="small">For each sequence, the search saw 32 terms. The checker tested 48 further terms before attempting a proof for all indices against the disclosed law. The differential-equation search sought a separating polynomial integral of degree at most 3 or a positive quadratic with a specified rate of decay.</p></details>
</div>
<div id="ledger" class="stack"><div class="between"><h2>Case ledger</h2><span id="total" class="small" aria-live="polite"></span></div>
<div class="filters"><select id="arm" aria-label="Search method"></select><select id="outcome" aria-label="Result"><option value="">All results</option></select><input type="search" id="find" aria-label="Search ledger" placeholder="Family, field or ID"><button id="reset">Clear filters</button></div>
<div class="grid"><div class="stack"><div class="ledgerList" id="list"></div><div class="between"><button id="previous">← Previous</button><span id="page" class="small"></span><button id="next">Next →</button></div></div>
<aside class="box stack" id="detail" aria-label="Case evidence" tabindex="-1"></aside></div></div>
<details class="box"><summary>Separate controls and interpretation</summary>
<p class="bodycopy">The checker rejected 7 of 9 supplied claims. On an eight-case subset, AI alone and AI with native proposals each obtained 6 proofs, one falsification and one abstention. The sample was small and model budgets were uncontrolled.</p>
<p class="bodycopy">After scoring, a library of 20 verified source laws yielded proofs on all four transfer destinations with fresh destination checks. The separate Berlekamp–Massey control proved 25 of 46 sequence cases, supported 2 and failed on 19. Select an applicable case in the ledger for these records.</p>
<p class="bodycopy">These are task counts. Some models and laws recur. A proof applies to the disclosed mathematical model. Scientific validity, historical novelty and performance of the unmodified release remain separate questions.</p></details>
</section>
<section id="rings" hidden>
<div class="intro"><div class="eyebrow">02 &nbsp; / &nbsp; Binary rings &nbsp; · &nbsp; Separate nonblind study</div><h1>One count survives every update</h1>
<p>A Rust search found the number S of cyclic 10 boundaries for rules 12 and 14. The later proof allows either rule at every site and every step. The positions can change while the count stays fixed.</p></div>
<div class="grid">
<div class="stack box"><h2>Try a cyclic word</h2><p class="small">Toggle any bit. The last bit connects to the first. Apply one simultaneous update to the whole word or alternate the rule by site.</p>
<div id="sim"></div><div id="simout" class="readout" aria-live="polite"></div><div class="tabs" id="steps"><button data-step="12">Rule 12</button><button data-step="14">Rule 14</button><button data-step="mix">Mixed sites</button><button data-step="reset">Reset</button></div>
<div class="math">yᵢ (1 − yᵢ₊₁) = (1 − xᵢ₋₁) xᵢ</div>
<p class="bodycopy">Each output 10 corresponds to an input 01 one position earlier. On a ring the two counts agree. The local identity therefore proves conservation at any time.</p></div>
<div class="stack box"><div class="eyebrow">After the search &nbsp; / &nbsp; Paper proof</div><h2>Rule 14 stability</h2>
<p class="bodycopy">Let h be the average of a real function over cyclic windows of width r ≥ 2. Test the one-step change under rule 14 only on words of length at most 36r with 4S equal to their length. Call the largest absolute change δ.</p>
<div class="math">|h(x) − a − 2(b − a) S(x)/n| ≤ 1950 r δ</div>
<p class="bodycopy">Here a = h(0) and b = h(01). If δ vanishes, the two reference values determine the average on every ring. The linear dependence on r is necessary, though the constant may improve.</p>
<p class="small rule">AI-assisted reasoning supplied this extension. Lean checks local steps only. Independent specialist review and priority checks remain open.</p></div>
</div>
<div class="stack box">
<div class="between"><h2>Measured scaling</h2><div class="tabs"><button id="explicit" aria-pressed="true">Explicit word</button><button id="implicit" aria-pressed="false">Weighted ensemble</button></div></div>
<div class="grid"><div class="stack compact"><div class="key" id="series"></div><svg id="curve" role="img" aria-label="Timing curves by word size"></svg><span class="small">Both axes use logarithmic scales. Lines show the mean of two passes.</span></div>
<div class="stack"><div id="size" class="readout"></div><input type="range" id="scaleSlide" min="0" aria-label="Input size"><div id="runs" class="stack compact"></div><p class="bodycopy" id="scaleText"></p></div></div>
</div>
<p class="small">The scale search compared 256 rules at three widths. All 768 kernels agreed with the length-nine control. Of 722 trial vectors from length-three samples, 611 failed on other rings. The run law is a rediscovery. The scan used a research adapter independent of the release crate.</p>
</section>
<section id="spectral" hidden>
<div class="intro"><div class="eyebrow">03 &nbsp; / &nbsp; Zeta-23 &nbsp; · &nbsp; Exploratory, unscored</div><h1>The upper bound remains open</h1>
<p>The real-coefficient test passed at 164 indices and failed at 76. The missing argument needs passes at arbitrarily large indices. These finite checks leave the Riemann hypothesis unresolved.</p></div>
<div class="grid">
<div class="box stack"><h2>240 interval decisions</h2><div class="key"><span><i class="proved"></i>164 pass</span><span><i class="falsified"></i>76 fail</span><span>0 undecided</span></div>
<div class="heat" id="heat" role="img" aria-label="Results in order from index 1 through 240, 24 per row"></div>
<div class="between"><span class="small">Read left to right, 24 per row</span><button id="nextFailure">Next failure →</button></div>
<input type="range" min="1" max="240" value="31" id="index" aria-label="Coefficient index">
<div class="readout" id="spectralOut" aria-live="polite"></div>
<div class="math">L T(n + 1) ≤ (L + 1) T(n)</div><p class="small">T is the unfiltered rank-one Gram determinant of weighted differences. Hold L = ⌊√n⌋ fixed on both sides. The first failure occurs at n = 31 and the last at n = 240.</p></div>
<div class="box stack"><h2>How close is the diagonal sum?</h2><p class="bodycopy">Across five finite models, two exact formulas for the full determinant T agreed in every test. The diagonal approximation Z differed in every test, in both directions.</p>
<div class="filters"><select id="model" aria-label="Finite spectrum"><option value="">All models</option></select><select id="width" aria-label="Difference width"><option value="">All widths</option></select></div>
<div class="bar" id="diag"></div><div id="diagKey" class="key"></div><p class="bodycopy">For the specified zeta divisor and each fixed rank k, the paper argument gives a relative bound uniform in the starting index and filter degree.</p>
<div class="math">|T − Z| ≤ Cₖ ηₖᴸ Z, &nbsp; 0 &lt; ηₖ &lt; 1</div>
<p class="small">The constants depend on the divisor. Near-colliding sites can keep the error large at finite widths. Lean covers two polynomial identities. The analytic argument and the open upper bound require separate scrutiny.</p>
</div></div>
<p class="small">A separate test with known finite order found the two ratio estimates within 0.001 in 10 of 25 trials. Prony recovered all 25 exact annihilating polynomials. The outputs differ, and the infinite divisor has no supplied finite order.</p>
</section>
</main>
<footer><p>Encabulator &nbsp; / &nbsp; Frozen research record &nbsp; · &nbsp; Offline edition. Counts describe this case bank. No claim of novelty. The accompanying study contains the proofs, evidence and replay scripts.</p></footer>
<script>
"use strict";
const D=__STUDY__, $=id=>document.getElementById(id), all=s=>[...document.querySelectorAll(s)];
const labels={native:"Native",single:"Single-pass",plain:"Plain",sympy:"SymPy",hybrid:"Hybrid",claim:"Supplied",cold:"AI alone",assisted:"AI assisted",bm:"Berlekamp–Massey",transfer:"Reuse"};
const arms=Object.keys(labels).slice(0,5);
const states={proved:"Proved",copied:"Proved repeat",supported:"Finite support",falsified:"Falsified",unresolved:"Unresolved"};
const lsplit={main:"Main",transfer:"Transfer",holdout:"Held out"};
const esc=x=>String(x).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
const proof=(r,a)=>D.proofs[r.runs[a][0]], status=(r,a)=>{const p=proof(r,a);return p.copied&&p.status==="proved"?"copied":p.status};
const badge=s=>`<span class="badge"><i class="${s}"></i>${states[s]}</span>`;
const fmt=n=>n.toLocaleString('en-US');
const time=t=>t==null?"—":t>=1e9?(t/1e9).toFixed(2)+" s":t>=1e6?(t/1e6).toFixed(2)+" ms":t>=1000?(t/1000).toFixed(t>=100000?0:1)+" µs":t+" ns";
const med=a=>{a.sort((x,y)=>x-y);let i=a.length>>1;return a.length%2?a[i]:(a[i]+a[i-1])/2};
const opt=(k,v)=>`<option value="${k}">${v}</option>`;
const press=(e,v)=>e.setAttribute("aria-pressed",String(v));
let focusID="",page=0,unlike=false,which="native",filtered=[];
const v=k=>$(k).value;
$("legend").innerHTML=Object.keys(states).map(badge).join("");
$("arm").innerHTML=arms.map(a=>opt(a,labels[a])).join("");
$("outcome").innerHTML+=Object.entries(states).map(([k,s])=>opt(k,s)).join("");
function draw(){
 const rows=D.cases.filter(r=>["kind","category","split"].every(k=>!v(k)||r[k]===v(k))&&(!unlike||new Set(arms.map(a=>status(r,a))).size>1));
 const n=rows.length, a=v("arm");
 $("chart").innerHTML=`<div class="arm head"><span>Method</span><span>${n} tasks</span><span>Proofs</span><span>Search</span></div>`+arms.map(b=>{
 const counts=Object.keys(states).map(k=>[k,rows.filter(r=>status(r,b)===k).length]);
 let segments=counts.filter(x=>x[1]).map(([s,t])=>`<button class="${s}" data-arm="${b}" data-s="${s}" title="${labels[b]} · ${states[s]} · ${t}" aria-label="${labels[b]}, ${states[s]}, ${t}" style="width:${100*t/n}%">${t/n>.12?t:""}</button>`).join("");
 return `<div class="arm ${a===b?'active':''}"><button class="name" data-arm="${b}">${labels[b]}</button><div class="bar">${segments}</div><span class="number">${counts[0][1]+counts[1][1]}/${n}</span><span class="number">${n?time(med(rows.map(r=>r.runs[b][1]))):'—'}</span></div>`}).join("");
 $("selectedCounts").textContent=labels[a]+" · "+Object.entries(states).map(([k,s])=>rows.filter(r=>status(r,a)===k).length+" "+(k==="copied"?"proved repeats":s.toLowerCase())).join("  ·  ");
 const q=v("find").trim().toLowerCase();
 filtered=rows.filter(r=>(!v("outcome")||status(r,a)===v("outcome"))&&[r.family,r.id,r.domain,r.description].join(" ").toLowerCase().includes(q));
 page=0;renderList();
}
function renderList(){
 const a=v("arm"), n=filtered.length, here=filtered.slice(page*8,page*8+8);
 focusID=here[0]?.id;which=a;
 $("total").textContent=labels[a]+" · "+n+(n===1?" case":" cases");
 $("page").textContent=n?`${page*8+1}–${page*8+here.length} of ${n}`:"No cases";
 $("previous").disabled=!page;$("next").disabled=(page+1)*8>=n;
 $("list").innerHTML=here.map(r=>`<button class="case" data-id="${r.id}" aria-pressed="${r.id===focusID}"><span>${esc(r.family)}<small>${r.id.slice(0,6)} · ${r.kind.toUpperCase()} · ${lsplit[r.split]}</small></span>${badge(status(r,a))}</button>`).join("")||'<div class="box">No matching cases. Clear filters to see all 71.</div>';
 detail();
}
function poly(terms){
 return terms.filter(([c])=>c!=="0").map(([c,m],i)=>{
 let minus=c[0]==="-",abs=minus?c.slice(1):c;
 return (minus?" − ":i?" + ":"")+(m&&abs==="1"?"":abs)+m;
 }).join("")||"0"
}
function formula(c){
 if(!c)return "";
 if(c.form==="poly"){
 let f=poly(c.terms.map(([z,e])=>[z,e.map((m,i)=>m?`x<sub>${i}</sub>${m>1?'<sup>'+m+'</sup>':''}`:"").join("")]));
 return c.den==="1"?f:"("+f+") / "+c.den;
 }
 if(c.form==="rec")return poly(c.v.map((x,i)=>[x,`a<sub>n${i?'+'+i:''}</sub>`]))+" = 0";
 const p=t=>poly(t.map((x,i)=>[x,i===0?"":i===1?"n":"n<sup>"+i+"</sup>"])),d=c.v.length/2;
 return `(${p(c.v.slice(0,d))}) a<sub>n</sub> + (${p(c.v.slice(d))}) a<sub>n+1</sub> = 0`
}
function explain(p){
 if(p.witness)return `<strong class="red">First failure at index ${p.witness[0]}</strong> · residual ${p.witness[1]}. Indices start at zero.`;
 if(p.status==="supported")return "The candidate passed all 48 unseen terms. The checker did not establish a universal proof.";
 if(!p.proof)return "No candidate from this search. Other methods or higher degrees may still work.";
 let t=p.proof;
 if(t.orbit)return `<b>Cayley–Hamilton.</b> The checker reconstructed ${t.orbit.length} orbit terms. The matrix identity propagates the zero residual to all shifts.`;
 if(t.left)return "<b>Polynomial identity.</b> Cross-multiplying the proposed and disclosed ratios cancels every coefficient. The denominator stays positive for n ≥ 0.";
 if(t.minors)return `<b>Lyapunov function.</b> The numerator Hessian has positive leading minors (${t.minors.join(", ")}). The derivative is −Σ xᵢ².`;
 return `<b>First integral.</b> The Lie derivative vanishes identically. The numerator takes distinct values ${t.numerators.join(" and ")} at the requested points.`
}
function follow(r){
 const f=r.follow;
 if(!f)return "";
 if(f.rank)return `Native witness degree ${f.degree}. Its gradient span has rank ${f.rank} in ${f.n} dimensions. This is the minimum linear readout dimension for this polynomial on real inputs.`;
 if(f.orig)return `Native recurrence order ${f.orig}. Factor removal gave order ${f.final}, with Hankel rank ${f.hankel}.`;
 if(f.period)return "A separate derivation used the disclosed staircase period "+f.period+".";
 if(Array.isArray(f)){
 const c=f.find(t=>t.candidate);
 return c?"A higher-degree search found the integral "+formula(c.candidate)+".":f.some(t=>t.decision)?"The quotient x₁/x₀ was rejected because its domain excludes a requested point.":"The extension through degree five found no separating integral."
 }
 return "";
}
function detail(){
 const r=filtered.find(x=>x.id===focusID), box=$("detail");box.hidden=!r;if(!r)return;
 const a=which,p=proof(r,a),t=r.runs[a],f=follow(r),u=r.reuse;
 const buttons=Object.keys(labels).filter(k=>r.runs[k]).map(k=>`<button data-a="${k}" aria-pressed="${k===a}">${labels[k]}</button>`).join("");
 const mt=[["Search",time(t[1])],["Construction",time(t[2])],["Verification",time(t[3])],["Cache replay",time(t[4])],["Attempts",t[5]],["Certificate",p.bytes?fmt(p.bytes)+" B":null],["Scalar updates",t[6]?fmt(t[6]):null],["Peak bits",t[7]],["Core",time(t[8])]].filter(z=>z[1]&&z[1]!=="—");
 box.innerHTML=`<div class="stack compact"><div class="between"><span class="eyebrow">${esc(r.domain)}</span>${badge(status(r,a))}</div>
 <h3>${esc(r.family)}</h3><span class="small">${lsplit[r.split]} · ${r.category==="false"?"false supplied claim":r.category} · ${r.goal||"sequence"} · ${r.id}</span><p>${esc(r.description)}</p></div>
 <div class="tabs">${buttons}</div>
 ${p.candidate?'<div class="math">'+formula(p.candidate)+'</div>':''}
 <p>${explain(p)}${p.copied&&a!=="claim"?" The proposal repeats the supplied relation.":""}</p>
 ${mt.length?'<div class="metrics rule">'+mt.map(([k,z])=>`<div>${k}<b>${z}</b></div>`).join("")+'</div>':''}
 ${p.candidate?'<details><summary>Exact proposal and evidence</summary><pre>'+esc(JSON.stringify(p,null,2))+'</pre></details>':''}
 ${f?`<p class="small rule"><b>After scoring.</b> ${f}</p>`:""}
 ${u?`<p class="small">Reuse from ${u[0].slice(0,6)} required ${u[1]} attempts across 20 available laws. Median lookup took ${time(u[2])} before destination verification.</p>`:""}`;
}
for(const k of ["kind","category","split","arm","outcome","find"]) $(k).oninput=draw;
$("different").onclick=()=>{unlike=!unlike;press($("different"),unlike);draw()};
$("reset").onclick=()=>{for(const k of ["kind","category","split","outcome","find"])$(k).value="";unlike=false;press($("different"),false);$("arm").value="native";draw()};
$("previous").onclick=()=>{page--;renderList()};$("next").onclick=()=>{page++;renderList()};
$("chart").onclick=e=>{let b=e.target.closest("[data-arm]");if(!b)return;$("arm").value=b.dataset.arm;$("outcome").value=b.dataset.s||"";$("find").value="";draw();if(b.dataset.s)$("ledger").scrollIntoView()};
$("list").onclick=e=>{let b=e.target.closest("[data-id]");if(!b)return;focusID=b.dataset.id;which=v("arm");all(".case").forEach(t=>press(t,t===b));detail();if(innerWidth<851)$("detail").focus()};
$("detail").onclick=e=>{if(e.target.dataset.a){which=e.target.dataset.a;detail();$("detail").querySelector('[aria-pressed=true]').focus({preventScroll:true})}};
let bits="011101000110";
function sim(last=""){
 const count=[...bits].filter((b,i)=>b==="1"&&bits[(i+1)%bits.length]==="0").length;
 $("sim").innerHTML=[...bits].map((b,i)=>`<button aria-label="Bit ${i+1}" aria-pressed="${b==='1'}" data-i="${i}">${b}</button>`).join("");
 $("simout").textContent="S = "+count+(last?"   ·   "+last:"");
}
$("sim").onclick=e=>{if(e.target.dataset.i!==undefined){let i=+e.target.dataset.i;bits=bits.slice(0,i)+(bits[i]==="0"?1:0)+bits.slice(i+1);sim();$("sim").children[i].focus()}};
$("steps").onclick=e=>{const a=e.target.dataset.step;if(!a)return;if(a==="reset"){bits="011101000110";sim();return}
 bits=[...bits].map((b,i)=>+((bits.at(i-1)==="0")&&(b==="1"||((a==="14"||a==="mix"&&i%2===1)&&bits[(i+1)%bits.length]==="1")))).join("");sim(e.target.textContent)};
let type="explicit";
const colors=["#147363","#c65736","#485e87","#887436"],methods={scan:"Count 10",direct:"Two steps",reverse:"Count 01",generate:"Ones only",reuse:"Reuse",sequential:"Sequential"};
function scale(init=false){
 const explicit=type==="explicit", names=explicit?["scan","direct","reverse","generate"]:["reuse","sequential"],
 data=D.scale[type],keys=Object.keys(data).map(Number),s=$("scaleSlide");
 if(init){s.max=keys.length-1;s.value=s.max}
 const power=keys[+s.value],entry=data[power],num=2**power;
 const avg=(p,k)=>med([...data[p][k]]),W=Math.max(310,$("curve").parentNode.clientWidth),H=255,
 a=Math.floor(Math.log10(Math.min(...names.flatMap(k=>keys.map(p=>avg(p,k)))))),
 b=Math.ceil(Math.log10(Math.max(...names.flatMap(k=>keys.map(p=>avg(p,k)))))),
 X=p=>55+(p-keys[0])/(keys.at(-1)-keys[0])*(W-73),Y=t=>14+(b-Math.log10(t))/(b-a)*(H-49);
 const tag=(x,y,t,pos="middle")=>`<text x="${x}" y="${y}" fill="#516669" font-size="11" text-anchor="${pos}">${t}</text>`;
 let lines="";
 for(let i=a;i<=b;i++){let y=Y(10**i);lines+=`<path d="M55 ${y}H${W-18}" stroke="#dde3e2"/>`+tag(48,y+4,time(10**i).replace(/\.0+(?= )/,""),"end")}
 lines+=`<path d="M${X(power)} 14V${H-35}" stroke="#647a78" stroke-dasharray="3 4"/>`;
 let last=-1;for(const p of keys)if(X(p)-last>21){lines+=tag(X(p),H-19,p);last=X(p)}
 lines+=tag(W/2,H-2,"log₂ (word length)");
 names.forEach((k,i)=>{const c=colors[i],pts=keys.map(p=>[X(p),Y(avg(p,k))]);
 lines+=`<polyline points="${pts.map(t=>t.join(",")).join(" ")}" stroke="${c}" fill="none" stroke-width="2"/>`;
 pts.forEach(([x,y],j)=>lines+=`<circle cx="${x}" cy="${y}" r="${keys[j]===power?5:3}" fill="${c}" stroke="white" data-point="${j}" style="cursor:pointer"><title>${methods[k]} · ${fmt(2**keys[j])} · ${time(avg(keys[j],k))}</title></circle>`)});
 $("curve").setAttribute("viewBox",`0 0 ${W} ${H}`);$("curve").innerHTML=lines;
 $("series").innerHTML=names.map((k,i)=>`<span><i style="background:${colors[i]}"></i>${methods[k]}</span>`).join("");
 $("size").textContent=fmt(num)+" sites";
 $("runs").innerHTML='<div class="small">Method and time for each pass</div>'+names.map(k=>`<div class="between rule"><span>${methods[k]}</span><span class="number">${entry[k].map(time).join(" / ")}</span></div>`).join("");
 $("scaleText").textContent=explicit?`S = ${fmt(entry.count)}. All four methods read every bit. Counting 01 checks the same law in reverse. The direct method evolves two updates. The generation control only counts ones.`:`The weighted sum covers 2^${fmt(num)} formal states by reusing repeated matrix products. It takes ${2*power+1} joins versus ${fmt(num)} sequential joins. The partition sum has ${fmt(entry.bits)} bits. Conventional methods can use the same structure.`;
}
for(const k of ["explicit","implicit"])$(k).onclick=()=>{type=k;for(const b of ["explicit","implicit"])press($(b),b===k);scale(true)};
$("scaleSlide").oninput=()=>scale();
$("curve").onclick=e=>{if(e.target.dataset.point!==undefined){$("scaleSlide").value=e.target.dataset.point;scale()}};
window.addEventListener("resize",()=>{if(!$("rings").hidden)scale()});
$("heat").innerHTML=D.intervals.map((p,i)=>`<span title="n = ${i+1} · ${p?'Pass':'Fail'}" data-n="${i+1}" class="${p?'proved':'falsified'}"></span>`).join("");
function showInterval(){
 const n=+v("index");$("spectralOut").textContent=`n = ${n}   ·   L = ${Math.floor(Math.sqrt(n))}   ·   ${D.intervals[n-1]?'Pass':'Fail'}`;
 all("#heat span").forEach((e,i)=>e.classList.toggle("chosen",i===n-1))
}
$("heat").onclick=e=>{if(e.target.dataset.n){$("index").value=e.target.dataset.n;showInterval()}};
$("index").oninput=showInterval;
$("nextFailure").onclick=()=>{let i=D.intervals.indexOf(0,+v("index"));$("index").value=1+(i<0?D.intervals.indexOf(0):i);showInterval()};
for(const [id,c] of [["model",0],["width",1]])$(id).innerHTML+=[...new Set(D.finite.map(r=>r[c]))].map(k=>opt(k,c?"L = "+k:k.replace("_"," "))).join("");
function diag(){
 const f=D.finite.filter(([m,l])=>(!v("model")||v("model")===m)&&(!v("width")||+v("width")===l)),n=f.length,below=f.filter(r=>r[3]===-1).length;
 $("diag").innerHTML=`<div style="width:${100*below/n}%" class="proved"></div><div style="flex:1" class="swatch"></div>`;
 $("diagKey").innerHTML=`<span><i class="proved"></i>${below} with T &lt; Z</span><span><i class="swatch"></i>${n-below} with T &gt; Z</span><span>${n} comparisons</span>`;
}
$("width").oninput=$("model").oninput=diag;
all("nav button").forEach(b=>b.onclick=()=>{all("nav button").forEach(z=>z.setAttribute("aria-current",z===b));all("main section").forEach(t=>t.hidden=t.id!==b.dataset.view);if(b.dataset.view==="rings")scale(!$("scaleSlide").max)});
draw();sim();showInterval();diag();
</script></body></html>
'''


def main():
    payload = json.dumps(package(), separators=(',', ':'), ensure_ascii=False)
    page = PAGE.replace('__STUDY__', payload.replace('<', r'\u003c'))
    (ROOT / 'Encabulator-Theorems.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    main()
