"""Build the offline case explorer directly from the frozen study and interventions.
From any working directory run python -B accumulation/dashboard.py.
"""
from pathlib import Path
import json, gzip
from collections import Counter
from verify import validate, need, program

ROOT=Path(__file__).resolve().parent
def read(name,folder='run/original'):
    path=ROOT/folder/name
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes())

def collect():
    S=read('scores.json')
    H=read('history.json.gz','run/interventions')
    K=read('final.frozen.json.gz')
    cert=read('certificates.json.gz')
    rows=read('final.json','bank/data')
    dev={x['id']:x for i in range(1,11) for x in read(f'{i:02}.json','bank/data')}
    snap=[read(f'G{i:02}.json') for i in range(11)]
    timing=read('timing.json.gz')
    integ=read('integrations.json.gz')
    arms='ABCD'
    rows.sort(key=lambda x:(x['family'],len(x['reference']),x['id']))
    ids=[x['id'] for x in rows]
    for x in list(dev.values())+rows:
        validate(x,x['reference'],cert[x['id']])
    for k,y in K.items():
        need(set(y)==set(ids))
        for i,v in y.items():
            need(S[k][i] is (v['v']==cert[i]['law']))
    for k,y in H.items():
        for i,v in y['final'].items():
            need(v['ok'] is (v['v']==cert[i]['law']))
    # Only accepted proposals are scored. An attempted route is kept even when rejected.
    def count(key):
        return sum(S[key].values())
    def ms(key):
        return round(sum(t for k,i,m,t in timing if k==key and not i)/1e6,1)
    def usage(key,data):
        z=data[key]
        return [sum(len(t['calls']) for t in z.values()),sum(bool(t['calls']) for t in z.values()),sum(t['reads'] for t in z.values()),sum(t['kernels'] for t in z.values())]
    def summary(g,a):
        state=snap[g][a]
        key=f'f{g:02}-{a}'
        d=f'd{g:02}-{a}'
        n=Counter(t['kind'] for t in state['programs'])
        if g:
            need({t['admitted'] for t in integ[d] if 'admitted' in t}=={t['id'] for t in state['programs']}-{t['id'] for t in snap[g-1][a]['programs']})
        return dict(score=count(key),facts=len(state['facts']),support=n['support'],filter=n['filter'],time=ms(key),use=usage(key,K),
                    dev=[count(d),ms(d),*usage(d,read(f'{g:02}.frozen.json.gz'))] if g else [])
    history=[{a:summary(g,a) for a in arms} for g in range(11)]
    st=snap[-1]['C']
    facts={f['id']:f for f in st['facts']}
    ops={p['id']:p for p in st['programs']}
    for v in ops.values():program(v,st['sources'])
    def source(key):
        p=ops.get(key)
        f=facts[p['source'] if p else key]
        x=dev[f['from_case']]
        return dict(kind=p['kind'] if p else 'law',g=f['admit'],family=x['family'],domain=x['domain'],id=x['id'],v=f['v'],
                    via=f['via'],value=p['value'] if p else None,scale=p['scale'] if p else None)
    used={i for k,z in K.items() if k.startswith('f') and k.endswith('-C') for t in z.values() for i in [t['via'],*t['calls']] if i in ops or i in facts}
    used.update(k[8:] for k in H if k.startswith('C-block-'))
    used.update(k[9:] for k in S if k.startswith('ancestor-'))
    used.update(p['source'] for p in ops.values() if p['id'] in used)
    for i in list(used):
        while i in ops or i in facts:
            used.add(i)
            i=ops[i]['source'] if i in ops else facts[i]['via']
    def mask(d):
        return ''.join(str(int(d[i])) for i in ids)
    def brief(g,i):
        k=f'f{g:02}-C'
        t=K[k][i]
        return [t['via'],t['calls'],t['reads'],t['kernels'],t['v'] if t['v'] and not S[k][i] else None,t['error']]
    cases=[dict(id=x['id'],group=x['family'],domain=x['domain'],law=x['reference'],dim=len(x['x']),det=cert[x['id']]['det'],start=list(map(str,x['train'][:6])),
                traces=[brief(g,x['id']) for g in range(11)]) for x in rows]
    outcomes={k:mask(v) for k,v in S.items() if len(v)==len(rows)}
    outcomes.update({k:mask({i:t['ok'] for i,t in v['final'].items()}) for k,v in H.items()})
    need([history[-1][a]['score'] for a in arms]==[29,27,34,47])
    need(sum(c=='1' and a=='0' for c,a in zip(outcomes['f10-C'],outcomes['f10-A']))==8)
    need(count('wide')==count('BM')==50)
    return dict(hist=history,rows=cases,ops={q:source(q) for q in sorted(used)},out=outcomes,controls={k:[count(k),ms(k)] for k in ['wide','BM','mirror']})

PAGE=r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Encabulator · Ten generations of recurrence search</title>
<style>
:root{--ink:#112f37;--muted:#52666c;--line:#c9d4cf;--bg:#f6f5ef;--green:#006453;--pale:#d2e9dc;--red:#a83c26;--rust:#f9e0d5;--gold:#f6cf77;--mono:ui-monospace,"Courier New",monospace}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif;font-variant-numeric:tabular-nums}
header,main,footer{width:min(1150px,92%);margin:auto}
header,nav,.row,.brand{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
header{padding:20px 0;border-bottom:2px solid var(--ink)}.brand{font-weight:760;letter-spacing:-.5px;font-size:20px;gap:10px}a{color:inherit;text-underline-offset:4px}nav a{font-size:14px;text-decoration:none}nav a:hover{text-decoration:underline}
h1,h2,h3,p{margin:0}h1,h2,.big{font-family:Georgia,serif;font-weight:400;letter-spacing:-.045em;line-height:1.06;text-wrap:balance}
h1{font-size:clamp(40px,5vw,76px);margin:12px 0 20px}h2{font-size:clamp(30px,3.1vw,46px);margin:6px 0 12px}h3{font-size:18px;line-height:1.28}p{max-width:78ch}small,.note{font-size:14px;line-height:1.5;color:var(--muted);display:block}
.eyebrow{font:700 12px/1.4 var(--mono);text-transform:uppercase;letter-spacing:.12em;color:var(--green)}.hero{display:grid;grid-template-columns:2.5fr 1fr;gap:6%;align-items:center;padding:46px 0 38px}.lead{font-size:clamp(16px,1.5vw,20px);line-height:1.45;max-width:67ch}
.hero aside{padding-left:30px;border-left:1px solid var(--line)}.big{font-size:clamp(45px,6vw,84px)}.hero .big{color:var(--green)}.positive{color:var(--green)}.negative{color:var(--red)}
section{padding:38px 0;border-top:1px solid var(--line)}.panel{background:#fffefa;border:1px solid var(--line);border-radius:6px;padding:clamp(14px,2vw,24px);min-width:0}
.g2{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(0,1fr);gap:24px;align-items:start}
.column{display:grid;gap:16px;min-width:0}.top{margin-top:18px}.sp{margin-top:10px}
button,select,input{color:inherit;font:inherit;accent-color:var(--green)}button,select{background:#fffefa;border:1px solid #a4b5b3;border-radius:4px;cursor:pointer;padding:7px 10px;max-width:100%}
button:hover,select:hover{background:#e6eee7}button[aria-pressed=true]{background:var(--ink);color:white;border-color:var(--ink)}:focus-visible{outline:3px solid #ac6900;outline-offset:2px}
input[type=range]{display:block;width:100%;cursor:pointer;margin:0}select{font-size:15px}svg{display:block;width:100%;overflow:visible}.brand svg{width:35px}
table{border-spacing:0;border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:right;border-bottom:1px solid #dde4de;padding:8px 5px}th:first-child,td:first-child{text-align:left}th{font-weight:550;color:var(--muted);font-size:13px}tr:last-child td{border:0}.focus{background:#e0f1e7;color:var(--green);font-weight:bold}
.rule{height:1px;background:var(--line)}.keys{display:flex;gap:8px 18px;flex-wrap:wrap;font-size:14px}.keys b{font-size:17px}.dark{background:var(--ink);color:#fffefa;border-color:var(--ink)}.dark small,.dark .note,.dark th{color:#d4e1df}.dark .eyebrow,.dark .big{color:var(--gold)}.dark td,.dark th{border-color:#466169}
code,.mono{font-family:var(--mono);overflow-wrap:anywhere;font-size:.93em}details{border-top:1px solid var(--line);padding:12px 0}summary{font-weight:620;cursor:pointer}details p{margin-top:8px;font-size:15px}
label{display:block;font-size:14px;font-weight:650}label select{display:block;margin-top:5px;font-weight:400;width:100%}
#grid{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:5px}#grid button{padding:9px 1px;font-size:14px;font-weight:600}#grid button[aria-pressed=true]{outline:2px solid var(--ink);outline-offset:1px}
.gain{background:var(--pale);color:var(--green);border-color:#9bbeb2}.loss{background:var(--rust);color:var(--red);border-color:#dcab99}.both{background:#e7eae4;border-color:#d8dcd5}.miss{background:transparent;color:#68787c;border-style:dashed}
.scroll{overflow-x:auto;max-width:100%}.compact th,.compact td{padding:6px;font-size:13px;white-space:nowrap}#impact tr.selected{background:var(--pale)}#impact button{border:0;background:transparent;padding:4px;text-align:left;text-decoration:underline;text-underline-offset:3px;font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.kpis b{display:block;font:34px/1.2 Georgia,serif}.tag{font:600 12px var(--mono);color:var(--green)}.formula{font:22px/1.5 Georgia,serif;color:var(--green)}footer{padding:16px 0 42px;border-top:2px solid var(--ink)}
@media(max-width:850px){.g2,.hero{grid-template-columns:1fr;gap:20px}.hero aside{border:0;padding:0}.hero{padding:28px 0}.hero aside .big{float:left;margin-right:16px}.hero aside .eyebrow{margin-bottom:4px}section{padding:28px 0}nav{gap:12px}.panel{padding:15px}#grid{grid-template-columns:repeat(10,minmax(0,1fr))}}
.narrow{display:none}
@media(max-width:540px){.narrow{display:block}.wide{display:none}.narrow th,.narrow td{font-size:12px;padding:6px 2px}#grid{grid-template-columns:repeat(5,minmax(0,1fr))}.row{gap:9px}nav a{font-size:13px}td,th{padding:6px 3px;font-size:13px}.panel{padding:12px}.g2{gap:14px}.keys{gap:4px 10px;font-size:13px}header{gap:8px}.kpis b{font-size:28px}}
@media print{body{background:white;font-size:12px}.panel,.hero,table{break-inside:avoid}.dark{background:white;color:black}.dark small,.dark .eyebrow,.dark .note,.dark th,.dark .big{color:var(--ink)}nav{display:none}*{print-color-adjust:exact}}
</style></head>
<body><header id="top"><div class="brand"><svg viewBox="0 0 35 35" aria-hidden="true"><path fill="#006453" d="M0 0h35v35H0z"/><path stroke="#f6cf77" stroke-width="3" fill="none" d="M6 26h7V15h8V9h8M6 18V9h8M21 19v7h8"/></svg>Encabulator</div><nav><a href="#trajectory">Scores</a><a href="#growth">Architecture</a><a href="#cases">Cases</a><a href="#ablate">Ablations</a><a href="#rule">Rule 14</a></nav></header>
<main><div class="hero"><div><div class="eyebrow">Exact recurrence inference &nbsp; / &nbsp; 10 generations</div><h1>What did the solver learn?</h1>
<p class="lead">The native solver finished with 34 verified laws on 50 held-out problems, up from 29 at the start. Two static methods solved all 50. The gain depends on the original search schedule.</p></div>
<aside><div class="eyebrow">G10 &nbsp; / &nbsp; C versus A</div><div class="big">+5</div><b>additional proofs</b><p><span class="positive">8 gains</span> &nbsp;·&nbsp; <span class="negative">3 losses</span></p></aside></div>
<section id="trajectory"><div class="g2">
<div class="column"><div><div class="eyebrow">01 &nbsp; / &nbsp; Performance</div><h2>One test for every snapshot</h2>
<p>Each solver saw 32 integers per problem. A point requires the shortest exact recurrence and an independent proof that it holds for every future term.</p></div>
<div class="panel column"><div class="keys" id="legend"></div><div id="plot"></div>
<div class="row"><label for="gen">Inspect a frozen generation</label><b class="mono" id="glabel"></b></div>
<input id="gen" type="range" min="0" max="10" step="1" value="10" aria-label="Generation"><small>Use the slider or select a point. The same 50 cases appear at every generation. All snapshots were locked before final scoring.</small></div></div>
<div class="column"><div class="panel dark"><div class="row"><div class="eyebrow" id="at"></div><small>Verified / 50</small></div><div id="summary" aria-live="polite"></div>
<div class="top"><div class="eyebrow">Static controls</div><div id="controls"></div></div>
<small class="sp">A wider Hankel solve and rational Berlekamp–Massey both reach the ceiling without any development batches.</small></div>
<div><h3>How the arms differ</h3>
<p class="note sp"><b>A</b> resets to PR 23’s 16-kernel search. <b>B</b> checks stored laws first. <b>C</b> also uses up to four learned programs in place of ratio attempts. <b>D</b> learns independently and can fall back to rational Berlekamp–Massey.</p></div></div></div>
<details class="top"><summary>Exact scores and elapsed times across generations</summary><div id="allscore" class="scroll"></div><p class="note">Times include proposals and scoring for each final batch. Each arm had 90 seconds per snapshot. Development batches had 30 seconds including integration. Times are observations on one machine.</p></details></section>
<section id="growth"><div class="eyebrow">02 &nbsp; / &nbsp; Architecture</div><h2>Stored programs and actual use</h2>
<p>Each batch contains eight new problems. The solver admits laws only after proof and tests each derived program on an impulse orbit before admission. It can use the new program from the next batch onward.</p>
<div class="row top"><label for="arch">Inspect one arm</label><select id="arch" aria-label="Architecture arm"></select></div>
<div class="g2 top"><div class="panel column"><div id="stock"></div><div class="keys"><span>■ Stored laws</span><span class="positive">■ Support programs</span><span style="color:#8f5220">■ Filters</span></div><small>The bars show cumulative counts at the end of each generation. Select a bar to inspect the corresponding snapshot.</small></div><div class="panel column" id="usage"></div></div>
<details open class="top"><summary>Development and final-bank calls by generation</summary><div class="scroll" id="activity"></div><p class="note">Calls count only executed derived programs, including failures. Cases count distinct problems with at least one call. Development uses the previous snapshot. Final testing uses the snapshot in that row. A support program refits coefficients at selected powers. A filter removes a known factor before fitting the rest.</p></details></section>
<section id="cases"><div class="eyebrow">03 &nbsp; / &nbsp; Case comparison</div><h2 id="ctitle">Which cases changed?</h2>
<div class="g2 top"><div class="column"><div class="row"><label for="cg">Generation</label><select id="cg"></select></div>
<div class="keys" id="counts"></div><div id="grid"></div><small>Choose any case. A plus marks a C-only proof, a minus marks an A-only proof, a dot marks both, and a dash marks neither. Case numbers follow family, order and ID.</small>
<div class="panel" id="routes"></div></div><div class="panel column" id="casebox" aria-live="polite"></div></div></section>
<section id="ablate"><div class="eyebrow">04 &nbsp; / &nbsp; Removal tests</div><h2>Which strategies mattered?</h2><p>Removing a program from the frozen G10 snapshot tests its immediate contribution. Rerunning all ten batches without it lets other programs take its place. The reruns were designed after the scores were known.</p>
<div class="g2 top"><div class="column"><label>Choose a strategy or control<select id="strategy"></select></label><div class="panel column" id="impact"></div></div><div id="explain" class="panel column"></div></div>
<details class="top"><summary>Study design and limits</summary><p>Each sequence comes from an integer matrix of dimension at most 16. The verifier regenerates its prefix from the matrix, checks one residual per dimension and proves minimal order with a nonzero Hankel determinant. Cayley–Hamilton extends those zero residuals to the full orbit.</p>
<p>The controller separates proposals and scoring in a shared environment. The bank was deliberately constructed. The counts describe these families only. A prewritten grammar supplies both program types, and training results determine their ranking. Every removal is an independent comparison with the original score. Effects can overlap.</p>
<p>Each native search has a ceiling of 16 exact kernels per case. The discrepancy method has 32 steps. The conventional mirror uses C’s acquired programs through symbolic computation, with a direct fallback limited to low ranks.</p></details></section>
<section id="rule">__RULE__</section></main>
<footer class="note row"><div>Encabulator &nbsp; / &nbsp; Frozen study · 13 December 2026</div><a href="#top">Back to top ↑</a></footer>
<script>
'use strict';
const {hist,rows,ops,out,controls}=__DATA__;

const $=id=>document.getElementById(id), put=(id,s)=>$(id).innerHTML=s, arms=['A','B','C','D'],names=['Reset','Laws','Programs','Conventional'],colors=['#435268','#b04428','#006453','#7560a4'];
let g=10,a='C',ix=rows.findIndex(x=>x.id.startsWith('4439d'));
const fmt=n=>String(n).padStart(2,'0'),key=(a,generation=g)=>'f'+fmt(generation)+'-'+a, ok=(k,i)=>out[k][i]==='1', opt=(v,t)=>'<option value="'+v+'">'+t+'</option>', sum=k=>[...out[k]].filter(c=>c==='1').length;
const table=(cols,data,sel=-1)=>'<table><thead><tr>'+cols.map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+data.map((row,i)=>'<tr class="'+(i===sel?'focus':'')+'">'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
const values=arr=>'<div class="kpis">'+arr.map(([n,t])=>'<div><b>'+n+'</b><small>'+t+'</small></div>').join('')+'</div>';
put('legend',arms.map((v,i)=>'<span style="color:'+colors[i]+'"><b>'+v+'</b> '+names[i]+'</span>').join(''));
put('cg',hist.map((_,i)=>opt(i,'G'+i)).join(''));
put('arch',arms.map((v,i)=>opt(v,v+' · '+names[i])).join(''));$('arch').value=a;
put('controls',table(['Method','Proofs','ms'],['wide','BM'].map((k,i)=>[['Wide Hankel','Berlekamp–Massey'][i],...controls[k]])));
function chart(stock){
 const el=$(stock?'stock':'plot'),w=Math.max(276,el.clientWidth),h=stock?190:238,left=31,right=w-19,dx=(right-left)/10,top=18,bottom=h-30,x=i=>left+dx*i,ceil=stock?Math.max(20,...hist.map(d=>Math.ceil(Math.max(d[a].facts,d[a].support+d[a].filter)/20)*20)):50,lo=stock?0:20,y=v=>top+(ceil-v)/(ceil-lo)*(bottom-top);
 let s='<svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="'+(stock?'Stored laws and derived programs by generation':'Verified counts on the final bank by generation. The vertical scale starts at 20.')+'"><g font-family="system-ui,sans-serif" font-size="12" fill="#506367">';
 for(let i=lo;i<=ceil;i+=stock?20:5)s+='<path d="M'+left+' '+y(i)+'H'+right+'" stroke="#dfe4df"/><text text-anchor="end" x="'+(left-8)+'" y="'+(y(i)+4)+'">'+i+'</text>';
 s+='<rect x="'+(x(g)-dx*.4)+'" y="5" width="'+(.8*dx)+'" height="'+(bottom+4)+'" fill="#d9eae0" opacity=".72"/>';
 hist.forEach((d,i)=>{s+='<text x="'+x(i)+'" y="'+(h-7)+'" text-anchor="middle" font-weight="'+(g===i?800:400)+'">'+(w>400?'G':'')+i+'</text>';
 if(stock){let v=d[a];[[v.facts,0,-.34,'#112f37'],[v.support,0,.03,'#006453'],[v.filter,v.support,.03,'#b47237']].forEach(([n,b,z,c])=>s+='<rect x="'+(x(i)+z*dx)+'" y="'+y(n+b)+'" width="'+(.3*dx)+'" height="'+(y(b)-y(n+b))+'" fill="'+c+'"/>')}})
 if(!stock) for(let j of [0,1,2,3]){
 const points=hist.map((d,i)=>[x(i),y(d[arms[j]].score)]),c=colors[j];
 s+='<polyline points="'+points.join(' ')+'" stroke="'+c+'" stroke-width="'+(j===2?3:2.3)+'" fill="none" '+(j===1?'stroke-dasharray="5 5"':'')+'/>';
 points.forEach(([u,v],i)=>s+=j===1?'<rect x="'+(u-3)+'" y="'+(v-3)+'" width="6" height="6" stroke="'+c+'" fill="#fffefa"/>':'<circle cx="'+u+'" cy="'+v+'" r="'+(i===g?5:3.5)+'" fill="'+c+'" stroke="white" stroke-width="1"/>')}
 hist.forEach((d,i)=>s+='<rect data-gen="'+i+'" x="'+(x(i)-dx/2)+'" width="'+dx+'" y="0" height="'+h+'" style="cursor:pointer" fill="transparent"><title>G'+i+' · '+(stock?d[a].facts+' laws, '+d[a].support+' supports, '+d[a].filter+' filters':arms.map(b=>b+' '+d[b].score).join(' · '))+'</title></rect>');
 el.innerHTML=s+'</g></svg>';
 el.onclick=e=>{if(e.target.dataset.gen!==undefined)render(+e.target.dataset.gen)};
}
function architecture(){
 const t=hist[g][a],p=t.filter+t.support;
 chart(true);
 put('usage','<div class="eyebrow">G'+g+' &nbsp; / &nbsp; Arm '+a+'</div>'+values([[t.facts,'Laws'],[t.support,'Supports'],[t.filter,'Filters']])+'<div class="rule"></div>'+values([[t.use[0],'Final calls'],[t.use[1],'Cases reached'],[t.score,'Verified']])+'<p class="note">'+t.use[2].toLocaleString('en')+' dictionary entries checked on the final bank. '+(a==='C'?'C already earned 35 proofs with 28 programs at G1. Its 94 programs at G10 yielded 34 proofs.':'This arm stored '+p+' executable programs at G'+g+'.')+'</p>');
 put('activity','<div class="wide">'+table(['Gen','Laws','Programs','Dev / 8','Dev calls','Dev cases','Final / 50','Final calls','Final cases'],hist.map((d,i)=>{const z=d[a],t=z.dev;return ['G'+i,z.facts,z.support+z.filter,t[0]??'–',t[2]??'–',t[3]??'–',z.score,z.use[0],z.use[1]]}),g)+'</div><div class="narrow">'+table(['Gen','Dev / 8','Calls / cases','Final / 50','Calls / cases'],hist.map((d,i)=>{const z=d[a],v=z.dev;return ['G'+i,v[0]??'–',i?v[2]+' / '+v[3]:'–',z.score,z.use[0]+' / '+z.use[1]]}),g)+'</div>');
}
const type=i=>ok(key('C'),i)?ok(key('A'),i)?2:0:ok(key('A'),i)?1:3,labels=['C only','A only','Both','Neither'],classes=['gain','loss','both','miss'];
const code=v=>'<code>['+v.join(', ')+']</code>';
const source=(id)=>{let s=ops[id];return s?'<div><div class="tag">G'+s.g+' · '+s.kind.toUpperCase()+' · '+id+'</div><b>'+s.family+'</b><small>'+s.domain+' · '+s.id+'</small>'+(s.value?'<p class="note sp">'+(s.kind==='support'?'Allowed powers':'Filter coefficients')+' '+code(s.value)+'</p>':'')+'<p class="note">Source law '+code(s.v)+'</p></div>':''};
function cases(){
 const n=[0,0,0,0],r={direct:0,law:0,support:0,filter:0},cells=rows.map((x,i)=>{const t=type(i),v=x.traces[g][0];n[t]++;if(ok(key('C'),i))r[ops[v]?.kind||v]++;
 return '<button data-case="'+i+'" class="'+classes[t]+'" aria-pressed="'+(i===ix)+'" title="'+x.group+' · '+labels[t]+'" aria-label="Case '+(i+1)+' '+labels[t]+'">'+fmt(i+1)+['+','−','·','–'][t]+'</button>'}).join('');
 put('grid',cells);put('counts',n.map((v,j)=>'<span><b>'+v+'</b> '+labels[j]+'</span>').join(''));
 put('routes','<h3>How C earned its '+hist[g].C.score+' proofs</h3>'+table(['Method','Verified'],Object.keys(r).map((k,i)=>[['Direct fit','Law lookup','Support program','Filter program'][i],r[k]]))+'<small class="sp">A program can succeed on a case already solved directly by A. Its total use therefore differs from the number of gains.</small>');
 const x=rows[ix],[via,calls,reads,kernels,failed,err]=x.traces[g];
 put('casebox','<div><div class="eyebrow">G'+g+' &nbsp; / &nbsp; Case '+fmt(ix+1)+' &nbsp; / &nbsp; '+labels[type(ix)]+'</div><h3 class="sp">'+x.group+'</h3><small>'+x.domain+' · order '+(x.law.length-1)+'</small></div><div class="keys">'+arms.map(b=>'<b class="'+(ok(key(b),ix)?'positive':'negative')+'">'+b+' '+(ok(key(b),ix)?'✓':'×')+'</b>').join('')+'</div><div><b>C '+(ok(key('C'),ix)?'verified':failed?'rejected':'missed')+'</b> via '+(ops[via]?.kind||via)+'<small>'+reads+' law checks · '+kernels+' kernels · '+calls.length+' program calls</small></div>'+(failed?'<p class="negative">A stored law fit all 32 terms but was longer than necessary. Rejected coefficients '+code(failed)+'</p>':err?'<small>'+err+'</small>':'')+source(via)+'<details><summary>Proof record and call trace</summary><p>Case ID <code>'+x.id+'</code></p><p>First six inputs '+code(x.start)+'</p><p>Exact law in ascending powers '+code(x.law)+'</p><p>All '+x.dim+' required residuals vanish. The Hankel determinant is <code>'+x.det+'</code>.</p><p>Calls in order <code>'+(calls.join(' → ')||'none')+'</code></p></details>');
}
function render(j){
 g=j;$('gen').value=g;$('cg').value=g;put('glabel','G'+g+' / 10');put('at','Snapshot G'+g);
 put('summary',table(['Arm','Proofs','ms'],arms.map((v,i)=>[v+' · '+names[i],'<b>'+hist[g][v].score+'</b>',hist[g][v].time])));
 put('allscore',table(['Gen',...arms,...arms.map(b=>b+' ms')],hist.map((d,i)=>['G'+i,...arms.map(b=>d[b].score),...arms.map(b=>d[b].time)]),g));
 chart(false);architecture();cases();
}
$('gen').oninput=e=>render(+e.target.value);$('cg').onchange=e=>render(+e.target.value);$('arch').onchange=e=>{a=e.target.value;architecture()};
$('grid').onclick=e=>{if(e.target.dataset.case!==undefined){ix=+e.target.dataset.case;cases();$('grid').children[ix].focus({preventScroll:true})}};
window.addEventListener('resize',()=>{chart(false);chart(true)});

const active=Object.keys(out).filter(k=>k.startsWith('C-block-')).map(k=>k.slice(8)).sort((p,q)=>ops[q].g-ops[p].g);
const choices=[...active.map(p=>[p,'G'+ops[p].g+' · '+ops[p].kind+' · order '+(ops[p].kind==='support'?ops[p].value.at(-1):ops[p].value.length-1)+' · '+p.slice(0,6)]),['all','All program families and ranking'],['lookup','Dictionary and rank checks'],['prior','Static alternatives and mirror'],['source','Source laws and descendants']];
put('strategy',choices.map(([v,t])=>opt(v,t)).join(''));
function impact(){
 const id=$('strategy').value,s=ops[id],q=s?[['drop-'+id,'Remove from G10'],['C-block-'+id,'Block ID in training'],['C-shape-'+id,'Block shape in training']].filter(z=>z[0] in out):
 id==='all'?[['no-knowledge','Reset all memory'],['no-programs','Remove programs'],['no-support','Remove supports'],['no-filter','Remove filters'],['no-policy','Reset ranking'],['C-omit-support','Retrain without supports'],['C-omit-filter','Retrain without filters'],['C-omit-policy','Retrain without ranking']]:
 id==='lookup'?[['no-lookup','Remove lookup'],...['B','C','D'].map(b=>[b+'-guard','Rank check · '+b,b])]:
 id==='prior'?[['C-even','Even powers first'],['mirror','Conventional mirror'],['wide','Wide Hankel'],['BM','Rational BM']]:
 Object.keys(out).filter(k=>k.startsWith('ancestor-')).map(k=>[k,'G'+ops[k.slice(9)].g+' · '+k.slice(9,16)]);
 const buttons=[];
 const data=q.map(([k,label,b='C'],j)=>{let base=key(b,10),lost=[],gained=[];rows.forEach((x,i)=>{if(ok(k,i)!==ok(base,i))(ok(k,i)?gained:lost).push(i)});
 buttons.push([k,label,lost,gained,b]);return ['<button data-j="'+j+'">'+label+'</button>',sum(k),'<span class="positive">+'+gained.length+'</span>','<span class="negative">−'+lost.length+'</span>']});
 put('impact','<small>Each row compares the run with G10 of the same arm. Select a row to inspect changes.</small>'+table(['Comparison','Proofs','Gains','Losses'],data)+'<div id="changed"></div>');
 function show(j){
 const [k,label,lost,gained,b]=buttons[j];
 Array.from($('impact').querySelectorAll('tbody tr')).forEach((tr,i)=>tr.classList.toggle('selected',i===j));
 const chips=(r,m)=>r.map(i=>'<button class="'+(m==='+'?'gain':'loss')+'" data-jump="'+i+'">'+m+fmt(i+1)+'</button>').join(' ');
 put('changed','<b>'+label+'</b><small>'+b+' at G10 scored '+sum(key(b,10))+' / 50. '+(lost.length+gained.length?'Select a changed case to see its original record.':'No cases changed status.')+'</small><div class="sp keys">'+chips(lost,'−')+chips(gained,'+')+'</div>'+(id==='source'?source(k.slice(9)):''));
 }
 $('impact').onclick=e=>{const u=e.target.dataset;if(u.j!==undefined)show(+u.j);if(u.jump!==undefined){ix=+u.jump;render(10);$('cases').scrollIntoView()}};show(0);
 if(s){
 let chain='',v=id;while(ops[v]){chain+=source(v);v=ops[v].via}
 const hits=rows.filter((x,i)=>x.traces[10][0]===id&&ok(key('C',10),i));
 put('explain','<div class="eyebrow">Program ancestry &nbsp; / &nbsp; Newest first</div>'+chain+'<p class="note">'+hits.length+' verified G10 answers used this program directly. Blocking one ID permits another source to recreate the same program.'+(s.kind==='support'?' Blocking the shape removes that set of powers from every source.':' These tests trace an earlier filter used in development.')+'</p>');
 }else put('explain','<div class="eyebrow">Interpretation</div><p>'+({
 all:'Removing filters at G10 left all 34 proofs intact. Omitting them throughout training cost one proof. A filter can help create a later support without ever solving a final case directly.',
 lookup:'A law can fit the observed terms while having a higher order than necessary. The exploratory rank check screens dictionary entries before accepting them. A bad prime can still miss a valid reuse.',
 prior:'The exploratory policy that tries even powers first for even ranks above eight reached 37. This simple prior exceeded C’s 34. The symbolic mirror with C’s acquired programs matched C’s score.',
 source:'Each frozen test removes one stored law and all its recorded descendants. The remaining solver keeps its other learned programs. This does not simulate a new training history.'
 })[id]+'</p>');
}
$('strategy').onchange=impact;render(10);impact();
</script></body></html>"""

def rule():
    rec=read('certificates.json','ca')
    pairs=sorted({(x['rule'],x['r']) for x in rec})
    c={(x['rule'],x['r'],x['mode']):x['constant'] for x in rec}
    need(len(c)==14 and all(x['limit']==36*x['r'] for x in rec))
    rows=''.join(f'<tr><td>{k}</td><td>{r}</td><td>{c[k,r,"anchored"]}</td><td>{c[k,r,"best"]}</td></tr>' for k,r in pairs)
    return """<div class="eyebrow">05 &nbsp; / &nbsp; Separate mathematical study</div><h2>Rule 14 stability</h2>
    <div class="g2 top"><div class="column"><p>For a binary ring, count cyclic occurrences of 10 and divide by the ring length. How close is a local observable’s mean to an affine function of this run density? The estimates bound that error by a multiple of the one-step mean defect δ on critical rings, where run density is ¼.</p>
    <div class="panel"><div class="eyebrow">Anchored error &nbsp; / &nbsp; Width r ≥ 2</div><p class="formula sp">Lean &nbsp; ≤ (985/17) r δ</p><p class="note">The formal proof tests two lengths. With p = r − 1 and m = ⌈17r/4⌉, these are 4⌈3p/2⌉ and 4⌈(3p + m)/2⌉.</p><p class="formula sp">Paper &nbsp; ≤ 58 r δ</p><p class="note">The paper argument uses critical lengths through 14r − 4. Lean also proves this coefficient. The smaller coefficient above allows a slightly longer cutoff. PR 23 gave 1950r δ through 36r.</p></div>
    <p class="note">These are general bounds. No historical priority or optimality is claimed for them. This study contributes no points to the recurrence benchmark.</p></div>
    <div class="panel column"><h3>Sharp finite constants</h3><small>All critical tests through 36r. Each entry multiplies δ.</small><table><thead><tr><th>Rule</th><th>Width</th><th>Anchored</th><th>Best affine</th></tr></thead><tbody>"""+rows+"""</tbody></table><small>Anchoring fixes the affine fit using the all-zero and alternating rings. Best affine allows both coefficients to vary. Each value has a finite certificate. Rule 84 reflects Rule 14.</small></div></div>"""

def main():
    payload=json.dumps(collect(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    html=PAGE.replace('__DATA__',payload).replace('__RULE__',rule())
    path=ROOT/'Encabulator-Accumulation.html'
    path.write_text(html,encoding='utf-8')
    print(path.name,path.stat().st_size)

if __name__=='__main__':
    main()

