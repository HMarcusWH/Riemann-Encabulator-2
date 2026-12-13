"""Build a fully embedded offline comparison from released measurement tables."""
import csv, json, collections, statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent

def read(name):return json.loads((HERE/name).read_bytes())
def rows(name):
    with (HERE/name).open() as src:return list(csv.DictReader(src))
def medians(name,keys):
    groups=collections.defaultdict(list)
    for r in rows(name):groups[tuple(r[k] for k in keys)].append(r)
    return {k:{c:statistics.median(int(z[c]) for z in a) for c in a[0] if c.endswith('_ns')}
            for k,a in groups.items()}
def load():
    base='implicit/evidence/'
    tensor=rows(base+'cases.csv')
    summaries=collections.defaultdict(list)
    for r in rows(base+'summary.csv'):
        summaries[r.pop('id')].append(r)
    for z in tensor:
        z['rows']=summaries[z['id']]
        assert len(z['rows'])==18
    base='wide/evidence/'
    graphs=[]
    reveal=read(base+'reveal.json')['cases']
    proofs=read(base+'proofs1.json')
    assert proofs==read(base+'proofs2.json')
    runs=medians(base+'timings.csv',['case','run','method'])
    probes=medians(base+'probes.csv',['case','run'])
    for z in rows(base+'hosts.csv'):
        key=z['case'];k=key,z['run']
        graphs.append(dict(z,profile=reveal[key]['command'][2],rank=proofs[key][0],
            probe=probes[k],enc=runs[k+('enc',)],ordinary=runs[k+('ordinary',)]))
    cases=rows('cases.csv')
    methods=collections.defaultdict(lambda:[{},{}])
    fields='whole_ns call_ns verify_ns prep_ns closure_ns refine_ns assemble_ns project_ns eval_ns status r min_ns max_ns'.split()
    for z in rows('timings.csv'):
        item=[z[c] if c=='status' else int(float(z[c])) if z[c] else None for c in fields]
        methods[z['bank'],z['id']][int(z['run'])-1][z['method']]=item
    for z in cases:
        z['times']=methods[z['bank'],z['id']]
        assert all(len(a)==7 for a in z['times'])
    assert (len(tensor),len(graphs),len(cases))==(40,36,144)
    return {'cases':cases,'tensor':tensor,'graphs':graphs}

HTML=r'''<!DOCTYPE html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; object-src 'none'">
<title>Autonomous structure discovery · Riemann Encabulator</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f4f0;color:#1c2930;font:15px/1.48 system-ui,sans-serif;font-variant-numeric:tabular-nums}main,header,footer{max-width:1280px;margin:auto;padding:0 32px}
header{padding-top:22px}.brand,.line,.row,.legend,nav{display:flex;align-items:center;gap:14px;flex-wrap:wrap}.brand{justify-content:space-between;border-bottom:1px solid #c8ccc6;padding-bottom:15px;font-weight:660;font-size:15px}.logo{display:flex;align-items:center;gap:10px}.logo i{display:inline-block;width:27px;height:24px;background:repeating-linear-gradient(107deg,#214c76 0 4px,transparent 4px 7px);transform:skewX(-12deg)}h1,h2,h3,p{margin:0}h1{font:500 clamp(36px,4.2vw,60px)/1.05 Georgia,serif;letter-spacing:-2px;margin:20px 0 12px}header>p{font-size:16px;max-width:890px;color:#46585b}nav{margin-top:21px;border-bottom:1px solid #bfc9c2;gap:3px 26px}
button,select{color:inherit;font:inherit;cursor:pointer}button{border:0;background:none}button:focus-visible,select:focus-visible{outline:3px solid #d49132;outline-offset:2px}nav button{font-size:14px;font-weight:580;color:#566564;padding:9px 0 12px;border-bottom:3px solid transparent}nav button.active{color:#244c7a;border-color:#23567f}nav button:hover{color:#11272b}.switch{display:flex;align-items:center;padding:3px;background:#e7e9e2;border-radius:8px}.switch button{font-size:13px;font-weight:630;color:#405051;padding:6px 13px;border-radius:6px}.switch button.active{background:#24455c;color:white}
small,label,.micro{font:600 11px/1.4 ui-monospace,monospace;color:#546765;text-transform:uppercase;letter-spacing:1.1px}
#filters{margin:20px 0 16px;display:flex;align-items:end;gap:10px;flex-wrap:wrap}label{min-width:100px}select{display:block;font:520 14px/1.3 system-ui,sans-serif;letter-spacing:0;text-transform:none;padding:8px 27px 8px 10px;border:1px solid #c6d0c9;background:#fffefa;border-radius:6px;margin-top:4px;width:100%}
main{padding-bottom:20px}.split{display:grid;grid-template-columns:.74fr 1.55fr;gap:16px}.panel,.hero,details{border-radius:13px;background:#fffefa;border:1px solid #d8dcd4;padding:21px 23px;min-width:0;margin-bottom:16px}.hero{background:#192f48;color:#f7fff7;border:0;display:flex;flex-direction:column;justify-content:space-between;gap:17px}.hero small{color:#bbd3ef}.big{font:500 clamp(36px,3.7vw,53px)/1.18 Georgia,serif;color:#ffe2a6;margin:10px 0;letter-spacing:-1px}.hero sup{font-size:.59em}.hero p{color:#e2eef9}.hero strong{font-size:22px;font-weight:570}.foot{border-top:1px solid #ffffff40;padding-top:14px;display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap}.foot span{display:flex;flex-direction:column;gap:3px}
.line{justify-content:space-between;margin-bottom:11px;gap:8px}h2{font-weight:630;font-size:19px;line-height:1.25;letter-spacing:-.4px}h3{font-weight:620;font-size:15px}.tag{font-size:12px;font-weight:600;background:#e9efe8;padding:4px 9px;border-radius:5px;color:#264f4d}.model{background:#ffeed5;color:#814928}.muted,footer{font-size:13px;color:#546565}.panel p{margin-top:11px}
.plot svg{display:block;width:100%;height:auto}.legend{font-size:12px;gap:7px 17px;margin:9px 0}.legend i{display:inline-block;width:15px;height:3px;border-radius:1px;margin:0 5px 3px 0}.legend span{white-space:nowrap}
.tbl{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap;text-align:right;font-size:13.5px}tr>*{border-bottom:1px solid #e7e8e0;padding:9px 12px}tr>*:first-child{text-align:left;padding-left:8px;font-weight:570}th{background:#f3f5ee;color:#50615f;font-weight:630;font-size:12px}tbody tr:last-child td{border:0}tr.mark td{background:#e2efea}tbody tr:hover td{background:#edf1ed}.callout{background:#edf2ed;padding:12px 16px;border-left:3px solid #187266;font-size:14px;color:#1a4a45;margin-top:12px}.metrics{display:flex;flex-wrap:wrap;gap:10px 36px;padding:5px 0 8px}.metrics b{display:block;font-weight:640;font-size:22px;color:#0c6965}.metrics span{color:#526561;font-size:13px}summary{cursor:pointer;font-weight:600}details[open] summary{margin-bottom:12px}details p{padding:6px 0}footer{padding-bottom:24px}.link{font-weight:600;font-size:13px;color:#0b5f59;padding:9px 6px}.warn{color:#a04d28;font-weight:660}.good{color:#0d6d61;font-weight:660}code{overflow-wrap:anywhere}
@media(max-width:870px){.split{grid-template-columns:1fr}.hero{gap:15px}.hero .foot{justify-content:start;gap:32px}header,main,footer{padding-left:19px;padding-right:19px}nav{gap:1px 16px}label{flex:1 1 135px}.panel,.hero,details{padding:17px}.big{font-size:40px}}
@media(max-width:530px){header,main,footer{padding-left:13px;padding-right:13px}.brand{gap:11px;padding-bottom:11px;font-size:14px}.logo i{width:21px;height:20px}h1{margin-top:14px;letter-spacing:-1px;font-size:35px}header>p{font-size:14px}nav{margin-top:12px;gap:1px 15px}nav button{padding:8px 0;font-size:13px}.switch button{padding:5px 9px;font-size:12px}select{padding:8px 3px;font-size:13px}#filters{gap:10px;margin:14px 0}.panel,.hero,details{padding:14px;margin-bottom:12px}.hero .foot{gap:16px}.hero strong{font-size:19px}.hero p{font-size:14px}.big{font-size:34px}.metrics{gap:8px 20px}.micro{font-size:10px}h2{font-size:18px}.legend{gap:5px 12px}table{font-size:13px}.tag{font-size:11px}}

label{max-width:100%}label:has(#cid){flex:1 1 320px;min-width:0}label:has(#family){flex:0 1 320px;min-width:0}select{max-width:100%;text-overflow:ellipsis;min-width:0}.foot span{min-width:0}summary{cursor:pointer}footer p{margin:5px 0 15px}.badgebox{display:flex;align-items:center;flex-wrap:wrap;gap:8px}
.horizontal{display:grid;grid-template-columns:minmax(100px,.67fr) 1.7fr auto;gap:12px;margin:17px 2px;font-size:13px;align-items:center}.lane{background:#eceeea;border-radius:4px;height:13px;overflow:hidden}.lane div{height:100%;border-radius:4px} .rowlink{max-width:350px;overflow:hidden;text-overflow:ellipsis;text-align:left;color:#23537c;padding:0}.rowlink:hover{text-decoration:underline}.warn{color:#95471d}.good{color:#07645c}h2{overflow-wrap:anywhere}td:first-child button{max-width:360px}#content{min-width:0}.hero{overflow-wrap:anywhere}.casehint{font-size:12px;font-family:ui-monospace,monospace;overflow-wrap:anywhere}.dim{font-size:12px;color:#566064}
@media(max-width:560px){label:has(#family),label:has(#cid){flex:1 1 100%}.horizontal{gap:7px;font-size:12px}td:first-child button{max-width:205px}.logo{gap:7px}.foot span strong{font-size:17px} .split{gap:0}}
</style></head>
<body>
<header><div class="brand"><div class="logo"><i></i>Riemann Encabulator <span class="micro">/ Discovery study</span></div><div class="switch" aria-label="Measurement run"><button id="r0" onclick="run(0)">First run</button><button id="r1" onclick="run(1)">Repeat run</button></div></div>
<h1>Can the solver find a smaller state?</h1>
<p>Given only the operators, requested outputs and an initial state, the solver searches for the smallest exact linear representation. Compare rank discovery, answer accuracy and the cost of verifying each result.</p>
<nav aria-label="Experiments"></nav></header>
<main><div id="filters"></div><div id="content"></div></main>
<footer><b>Separate analytic study</b><p>A separate test searches for a recurrence in the coefficients of the fixed-center filter from Zeta-23 PR 340. See the report for results and the analytic boundary.</p><p>Riemann Encabulator alpha 2 · Offline evidence · Process timings on one Linux host</p></footer>
<script>
const D=__DATA__, $=x=>document.getElementById(x), P=['Blinded results','Case explorer','Explicit graphs','Implicit tensors'],
 colors=['#276095','#bc5928','#525b9b','#97823d'],marker=['●','◆','■','▲'];
const numFmt=new Intl.NumberFormat('en-US',{maximumFractionDigits:2}),f=x=>numFmt.format(Number(x)),
 tm=x=>+x>=1e9?f(x/1e9)+' s':+x>=1e6?f(x/1e6)+' ms':+x>=1000?f(x/1e3)+' µs':f(x)+' ns',
 times=x=>f(x)+'×', pow=e=>'2<sup>'+e+'</sup>',num=e=>e<=24?f(2**e):pow(e),
 size=b=>+b>=1048576?f(+b/1048576)+' MiB':+b>=1024?f(+b/1024)+' KiB':f(b)+' B',
 sup=e=>'2'+String(e).split('').map(n=>'⁰¹²³⁴⁵⁶⁷⁸⁹'[n]).join(''),
 note=x=>'<p class="muted">'+x+'</p>',call=x=>'<div class="callout">'+x+'</div>',
 ratio=x=>'<span class="'+(x>1?'warn':'good')+'">'+times(x)+'</span>',
 tag=(x,m=false)=>'<span class="tag '+(m?'model':'')+'">'+x+'</span>',
 metrics=a=>'<div class="metrics">'+a.map(([v,t])=>'<span><b>'+v+'</b>'+t+'</span>').join('')+'</div>',
 panel=(title,body,badge='')=>'<section class="panel"><div class="line"><h2>'+title+'</h2>'+badge+'</div>'+body+'</section>',
 detail=(title,body)=>'<details><summary>'+title+'</summary>'+body+'</details>',
 hero=(t,n,body,vals)=>'<section class="hero"><div><small>'+t+'</small><div class="big">'+n+'</div><p>'+body+'</p></div><div class="foot">'+vals.map(([a,b])=>'<span><small>'+a+'</small><strong>'+b+'</strong></span>').join('')+'</div></section>',
 split=(a,b)=>'<div class="split">'+a+b+'</div>',
 table=(headers,rows,mark=-1)=>'<div class="tbl"><table><thead><tr>'+headers.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+rows.map((r,i)=>'<tr class="'+(i===mark?'mark':'')+'">'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
function select(key,t,items,v=opt[key]){
 return '<label>'+t+'<select id="'+key+'" onchange="setOpt(this)">'+items.map(i=>{let [a,b]=Array.isArray(i)?i:[i,i];return '<option value="'+a+'" '+(v==a?'selected':'')+'>'+b+'</option>'}).join('')+'</select></label>'
}
function plot(title,x,series,at,ylabel='Time',badge='Measured'){
 const width=window.innerWidth<550?355:690,height=window.innerWidth<550?225:239,l=64,r=width-17,top=16,bot=height-30;
 let data=series.flatMap(z=>z[1]).map(Number),lo=Math.floor(Math.log10(Math.min(...data))),hi=Math.ceil(Math.log10(Math.max(...data)));if(lo===hi)hi++;
 let sites=badge==='Implicit',axis=sites?x.map(Math.log2):x;
 let px=i=>l+(axis[i]-axis[0])/(axis.at(-1)-axis[0])*(r-l),py=v=>bot-(Math.log10(v)-lo)/(hi-lo)*(bot-top);
 let svg='<svg viewBox="0 0 '+width+' '+height+'" role="img" aria-label="'+title+'. Logarithmic time scale. See table for values.">';
 let line=(a,b,c,d,color)=>'<path d="M'+a+','+b+' L'+c+','+d+'" stroke="'+color+'" fill="none"/>';
 let text=(a,b,t,anchor)=>'<text x="'+a+'" y="'+b+'" text-anchor="'+anchor+'" font-family="system-ui" font-size="11" fill="#526667">'+t+'</text>';
 for(let k=lo;k<=hi;k+=Math.ceil((hi-lo)/5)){let y=py(10**k);svg+=line(l,y,r,y,'#dce2df')+text(l-8,y+4,tm(10**k),'end')}
 let selected=x.indexOf(+at);
 if(selected>=0)svg+=line(px(selected),top,px(selected),bot,'#a7b9ae');
 let last=-100;
 x.forEach((v,i)=>{if((px(i)-last>30&&r-px(i)>27)||i===x.length-1){svg+=text(px(i),bot+20,sites?String(v):sup(v),'middle');last=px(i)}});
 series.forEach(([name,values],j)=>{
 let c=colors[j];svg+='<polyline fill="none" stroke="'+c+'" stroke-width="2.4" stroke-linejoin="round" points="'+values.map((v,i)=>px(i)+','+py(v)).join(' ')+'"/>';
 values.forEach((v,i)=>{let xx=px(i),yy=py(v);svg+='<g transform="translate('+xx+' '+yy+')"><title>'+name+' · '+sup(x[i])+' · '+tm(v)+'</title><circle r="'+(i===selected?5:3.5)+'" fill="'+c+'" stroke="white" stroke-width="1.2"/></g>'})});
 svg+='</svg>';
 return panel(title,'<div class="legend">'+series.map(([n],i)=>'<span><i style="background:'+colors[i]+'"></i>'+n+'</span>').join('')+'</div><div class="plot">'+svg+'</div>'+note('Both axes are logarithmic. The horizontal axis gives the number of '+(sites?'binary sites.':'state coordinates.')),tag(badge,badge==='Modeled'))
}
const banks={control:'Primary controls',science:'Held-out science','confirm-control':'Fresh controls','confirm-science':'Science replay'},
 routes={portfolio:'Portfolio',plain:'Plain Krylov',partition:'Partition only',krylov:'AP Krylov',stock:'Stock companion',cap64:'64-bit cap',direct:'Direct queries'},
 stages={enc:'Native-assisted',formula:'Rust formula',python:'Python formula'},kinds={group:'Grouped factors',contract:'Contraction',poly:'Polynomials'},
 labels={resonant:'Prime and square',balanced:'Two primes',shared:'Shared prime',changed:'One site changed',distinct:'Distinct primes'},
 groups={low:'Periodic outputs',flip:'One sign changed',random:'Random outputs'};
let u=0,page=0,opt={batch:'primary',scope:'all',cohort:'all',bank:'science',family:'all',cid:'',e:28,graph:'low',m:2048,profile:'resonant',type:'whole'};
const med=vs=>{let v=vs.slice().sort((a,b)=>a-b),l=v.length;return l?(v[(l-1)>>1]+v[l>>1])/2:null},
 count=(x,k)=>x.filter(z=>+z[k]).length,pr=(a,b)=>a+' / '+b,
 status=(ok,yes,no)=>'<span class="'+(ok?'good':'warn')+'">'+(ok?yes:no)+'</span>',
 hist=rows=>'<div class="horizontal">'+rows.map(([l,v,t,c])=>'<span>'+l+'</span><div class="lane"><div style="width:'+(100*v/t)+'%;background:'+colors[c]+'"></div></div><b>'+pr(v,t)+'</b>').join('')+'</div>',
 fmt=x=>+x>0?tm(x):'—',
 current=(b)=>D.cases.filter(r=>r.bank===b),
 valid=z=>+z.rank_ok&&+z.raw_answers_ok,
 names=(arr)=>arr.map(n=>n.replaceAll('-',' ')).join(' · '),
 method=(z,j,k)=>z.times[j][k],ok=(z,j,k)=>method(z,j,k)[9]==='ok',
 best=(z,j)=>['plain','partition'].filter(k=>ok(z,j,k)).sort((a,b)=>method(z,j,a)[0]-method(z,j,b)[0])[0],
 rel=(z,j,k)=>method(z,j,'portfolio')[0]/method(z,j,k==='best'?best(z,j):k)[0],
 caseBtn=z=>'<button class="rowlink" title="'+z.name+'" onclick="choose(\''+z.id+'\')">'+z.name+'</button>',
 sampleNote='Each run uses the median of three timed requests after warm-up. Whole time covers setup, measurement of both queries, certificate serialization and independent replay, with worker communication where used. Phase medians need not add to the whole median.',
 direction='Ratios divide portfolio time by comparator time. Below one favors the portfolio. A win requires lower whole time in both runs.',
 orderIssue='The solver applied the cyclic operators to a column in chronological order. The reference read them as a written matrix product, so the last factor acts first. This changed the second answer for 17 controls, including 15 smaller states. The rank is invariant because it covers all words.',
 follow='The follow-up fixed the word order before testing fresh control coefficients from the same families. The 16 science examples were reordered and tested again. They provide no additional holdout families.';
function setOpt(el){let k=el.id;opt[k]=['e','m'].includes(k)?+el.value:el.value;if(k==='bank')opt.family='all';draw();$(k)?.focus({preventScroll:true})}
function choose(id){let z=D.cases.find(z=>z.id===id);opt.bank=z.bank;opt.family='all';opt.cid=id;go(1);$('filters').scrollIntoView({block:'start'})}
function go(v){page=v;draw()}
function run(v){u=v;draw()}
function showBank(){
 const confirm=opt.batch==='follow',b=confirm?'confirm-':'',g=current(b+'control'),h=current(b+'science'),all=[...g,...h],n=all.length,
 reduce=count(all,'compressed'),strict=count(all,'strict_success'),
 usable=(opt.cohort==='all'?all:opt.cohort==='control'?g:h).filter(z=>valid(z)&&(opt.scope==='all'||+z.strict_success)),
 hits=(rows,k='best')=>rows.filter(z=>rel(z,0,k)<1&&rel(z,1,k)<1).length;
 $('filters').innerHTML=select('batch','Evidence set',[['primary','Primary study'],['follow','Order follow-up']])+select('cohort','Timing bank',[['all','Both banks'],['control','Controls only'],['science','Science only']])+select('scope','Timing sample',[['all','All correct answers'],['strict','Correct reductions only']]);
 const tab=[['Controls',g],['Science',h],['Combined',all]].map(([l,a])=>[l,a.length,count(a,'rank_ok'),count(a,'compressed'),count(a,'raw_answers_ok'),count(a,'strict_success'),a.length-count(a,'compressed')]);
 let comparison=['best','plain','partition','krylov','stock','cap64'].map(k=>{
  const s=usable.filter(z=>k==='best'||(ok(z,0,k)&&ok(z,1,k))),
    cmp=(z,j)=>method(z,j,k==='best'?best(z,j):k)[0];
  return [k==='best'?'Best measured':routes[k],pr(s.length,usable.length),tm(med(s.map(z=>method(z,u,'portfolio')[0]))),tm(med(s.map(z=>cmp(z,u)))),ratio(med(s.map(z=>rel(z,u,k)))),ratio(med(s.map(z=>rel(z,1-u,k)))),pr(hits(s,k),s.length)]
 });
 const pair=(l,a)=>[l,pr(count(a,'rank_ok'),a.length),pr(count(a,'raw_answers_ok'),a.length),pr(count(a,'strict_success'),count(a,'compressed')),pr(count(a,'both_orders_ok'),a.length)];
 let result=split(hero(confirm?'Follow-up · same families':'Primary · withheld references',pr(count(all,'rank_ok'),n),'The portfolio recovered every minimum rank. It found '+reduce+' smaller states and '+(n-reduce)+' full-rank cases. '+(confirm?'All recorded query pairs matched after the order correction.':'Opposite word orders changed 17 control answers. Only '+strict+' of the '+reduce+' reductions passed both checks.'),[['Control ranks',pr(count(g,'rank_ok'),g.length)],['Science ranks',pr(count(h,'rank_ok'),h.length)]]),
 panel('Rank and output checks',hist([['Minimum rank',count(all,'rank_ok'),n,0],['Query pairs',count(all,'raw_answers_ok'),n,confirm?0:1],['Strict reductions',strict,reduce,3],['Both orders replayed',count(all,'both_orders_ok'),n,2]])+
 call(confirm?follow:orderIssue)+note('A strict reduction needs a smaller exact state, a minimality proof and two matching query answers. The last row is a separate replay of each convention.'),tag(confirm?'Follow-up':'Primary',confirm)));
 result+=panel('Two banks, two separate scores',table(['Bank','Cases','Ranks matched','Smaller states','Answers matched','Strict reductions','Full rank'],tab,2)+
 note('Only integer operators, outputs and an initial vector entered the search. An independent verifier checked the returned certificate against the original coordinates. The portfolio is a new Rust extension. The stock companion is measured separately.'));
 result+=panel('Verified cost against conventional methods',metrics([[pr(hits(usable),usable.length),'wins over best measured in both runs'],[times(med(usable.map(z=>rel(z,u,'best')))),'median portfolio / best measured'],[pr(usable.filter(z=>best(z,u)==='partition').length,usable.length),'best measured via partition']])+
 table(['Comparator','Eligible','Portfolio median','Method median','Paired ratio','Other run ratio','Two-run wins'],comparison,0)+
 note(direction+' Each row uses only cases where both methods returned a minimal certificate in both runs and the recorded query pair matched the reference. The timing filters change this panel only.')+
 call('Best measured takes the faster of plain Krylov and partition refinement with a minimal proof for each case and run. Choosing afterwards gives the comparator a hindsight advantage. Each standalone row shows the comparison without that choice.')+
 note('The first two times are medians across eligible cases. The ratios are medians of case-wise ratios. '+sampleNote),tag('Whole time'));
 result+=panel('Original results and separate confirmation',table(['Bank','Rank','Answer pairs','Strict / smaller','Both orders replayed'],Object.entries(banks).map(([k,l])=>pair(l,current(k))))+note(confirm?orderIssue:follow)+note('Use the case explorer to inspect individual discoveries, misses, arithmetic limits and full-rank controls.'));
 if(!confirm)result+=detail('The 17 original mismatches',table(['Control','Original size','Exact rank','Result'],g.filter(z=>!+z.raw_answers_ok).map(z=>[caseBtn(z),z.n,z.rank,+z.compressed?'Smaller state':'Full rank'])));
 return result;
}
function inspect(){
 let tests=current(opt.bank),families=[...new Set(tests.map(z=>z.family))].sort(),
 pool=tests.filter(z=>opt.family==='all'||z.family===opt.family).sort((a,b)=>a.name.localeCompare(b.name)),
 z=pool.find(a=>a.id===opt.cid)||pool[0];opt.cid=z.id;
 $('filters').innerHTML=select('bank','Bank',Object.entries(banks))+select('family','Family',[['all','All families'],...families])+select('cid','Case',pool.map(t=>[t.id,t.name]));
 const a=z.times[u],p=a.portfolio,t=best(z,u),methodTable=Object.entries(routes).map(([k,l])=>{
  let r=a[k],s=r[9],refused=!['ok','sufficient-only'].includes(s);
  let outcome=k==='direct'?'Uncertified':k==='stock'?({native:'Native solve',fallback:'Fallback',shape:'Size limit'}[z.stock]):s==='ok'?'Minimal':s==='sufficient-only'?'Sufficient only':s;
  return [l,outcome,r[10]||'—',...(refused?['—','—','—','—','—']:[fmt(r[0]),fmt(r[1]),fmt(r[2]),fmt(r[11]),fmt(r[12])])]
 });
 const phaseTable=Object.entries(routes).filter(([k])=>['ok','sufficient-only'].includes(a[k][9])).map(([k,l])=>[l,...a[k].slice(3,9).map(fmt)]);
 let text=+z.compressed?'The chosen '+z.chosen+' representation retains '+f(100*z.rank/z.n)+'% of the original coordinates.':'This output and operator set require the full linear state.';
 return split(hero(banks[opt.bank],z.n+' → '+z.rank,text+' '+(+z.raw_answers_ok?'Both requested outputs match.':'The second answer failed the original word-order check.'),[['Input',size(z.inputs_B)],['Proof package',size(z.proof_B)],['Peak bits',f(z.peak)]]),
 panel(z.name,'<div class="badgebox">'+tag(z.family)+tag(+z.raw_answers_ok?'Answers matched':'Word-order miss',!+z.raw_answers_ok)+'</div>'+
 metrics([[tm(p[0]),'portfolio whole'],[tm(a[t][0]),'best measured · '+routes[t]],[valid(z)?times(rel(z,u,'best')):'Excluded','portfolio / best']])+
 note('Partition alone retained '+z.partition_r+' coordinates. The portfolio reported '+f(z.ops)+' counted arithmetic operations. Counts are algorithm-specific proxies.')+
 call(valid(z)?'The certificate proves output preservation under every operator word. The two finite evaluations test application of the returned coordinates.':orderIssue)))+
 panel('Same inputs and reference obligations',table(['Method','Status','Rank','Whole','Call','Proof replay','Minimum','Maximum'],methodTable,0)+
 note(sampleNote+' A dash marks an unused phase or unavailable comparison. Nonminimal partitions and uncertified direct queries do not qualify as minimal-proof baselines. Failed attempts remain in the raw timing table.')+
 note('AP Krylov uses project arbitrary-precision arithmetic. Plain Krylov uses conventional large integers. The portfolio considers Krylov, partition refinement and the identity. The 64-bit ablation reduces the arithmetic limit. The stock route can fall back to Python or exceed its supported input shape.'))+
 panel('Where time goes',table(['Method','Prepare','Closure','Refine','Assemble','Project','Evaluate'],phaseTable,0)+note('Inner phases exclude communication, field conversion outside these timers and independent verification. Native worker and companion boundaries differ. Peak bits refer to integer width in the portfolio.'))+
 panel('Cases in the selection',table(['Choose a case','Size','Rank','Choice','Raw answers','Portfolio','Best measured','Ratio'],pool.map(t=>[caseBtn(t),t.n,t.rank,t.chosen,status(+t.raw_answers_ok,'Match','Miss'),tm(t.times[u].portfolio[0]),tm(t.times[u][best(t,u)][0]),valid(t)?ratio(rel(t,u,'best')):'Excluded']),pool.indexOf(z))+note('Best measured is the faster eligible plain Krylov or partition time for that case in the selected run. '+direction)+note('On nonlinear problems, word tests apply exact Jacobian coefficient matrices. They do not simulate the trajectory.'))+
 detail('Case identifier','<p class="casehint">'+z.id+'</p>');
}
function wide(){
 const X=[8,12,16,20,24,28],{graph,e}=opt,low=graph==='low',
 get=(x,j=u)=>D.graphs.find(z=>z.run==j+1&&z.profile===graph&&+z.e===x),
 d=get(e),enc=v=>v.enc.total_ns,ordinary=v=>v.ordinary.total_ns,
 chart=(x,key)=>get(x)[key].total_ns,
 frac=(z)=>enc(z)/ordinary(z);
 $('filters').innerHTML=select('graph','Graph population',Object.entries(groups))+select('e','Explicit input',X.map(j=>[j,sup(j)+' · '+size(2**j)]));
 return split(hero('Explicit signed cycle',pow(e)+' → '+(low?d.rank:pow(e)),low?'A scan recovered a repeating signed output and verified a full-rank minor. The solver still inspected every input byte.':'Negative total sign forces full rank over the rationals. Both arms answer only the short query after checking the cycle.',[['Input',size(2**e)],['Peak RSS',size(1024*d.peak_kib)],['Read stream',tm(d.stream_ns)]]),
 plot('Certificate and answers after loading',X,[['Assisted arm',X.map(j=>chart(j,'enc'))],['Conventional',X.map(j=>chart(j,'ordinary'))]],e,'Time','Explicit'))+
 panel('Equivalent rank and output requirements',table(['Size','Rank','Assisted','Conventional','Ratio','Other run','Rounds','Peak RSS'],X.map(j=>{
  let z=get(j);return [sup(j),f(z.rank),tm(enc(z)),tm(ordinary(z)),ratio(frac(z)),ratio(frac(get(j,1-u))),j===28?'1 per run':'5 per run',size(1024*z.peak_kib)]
 }),X.indexOf(e))+
 call(low?'Both methods recovered ranks 4 or 8 at every planted size. The assisted arm was faster in both runs at two of five eligible sizes, by less than 1% each time. The prepared query loop favored direct indexing.':'Each one-edge perturbation and each random control required the full state. The two arms use the same code on these full-rank inputs. Differences in time reflect measurement variation.')+
 note('The 2²⁸ row is descriptive only. It has one observation per arm in each run. All smaller sizes use medians of five. These timings start with the array resident. The separate input timer includes producer delay. RSS spans both arms.'),tag('2²⁸ descriptive only',true))+
 panel('Candidate search, global check and queries',table(['Arm','Candidate','Check + project','Answers','4,096 prepared'],[['enc','Assisted'],['ordinary','Conventional']].map(([k,l])=>[l,...['discover_ns','verify_project_ns','answer_ns','batch4096_ns'].map(v=>fmt(d[k][v]))]))+
 metrics([[tm(d.probe.direct3_ns),'direct power 3 without proof'],[tm(d.probe.verify_only_ns),'scan without projection'],[fmt(d.probe.project_only_ns),'projection alone']])+
 note('The candidate search checks a short return up to 16 steps. A complete scan then establishes the cycle, signs and rank. The assisted arm also checks the small determinant and uses a checked dot product where reduction succeeds. The conventional arm checks the signed permutation and indexes directly.')+
 note('Periodic cases require powers 3, 37 and 1,000,000,000,039. The 4,096 prepared requests are additional and excluded from the whole time. At full rank only power 3 is requested. Each byte supplies a local edge, signs, observation and input mass.'))+
 detail('Why one sign matters',note('At a power-of-two cycle length n with negative total sign, the transition satisfies the irreducible rational polynomial Xⁿ + 1. Every nonzero observable generates all n directions. The solver verifies the cycle and its sign independently of a failed short-period search.'));
}
function tensor(){
 const X=[32,64,96,128,256,512,1024,2048],{m,profile,type}=opt,arr=X.map(j=>D.tensor.find(z=>z.label===profile&&+z.m===j)),d=arr[X.indexOf(m)],
 rank=z=>z.label==='distinct'?pow(z.m):f(z.rank),
 get=(z,enc,j=u)=>z.rows.filter(k=>k.run==j+1&&(k.engine==='enc')===enc).sort((a,b)=>a.whole-b.whole)[0],
 ratioFor=(z,j)=>get(z,true,j).whole/get(z,false,j).whole,
 modeLabel={whole:'Whole verified time',discovery:'Discovery and rank',query:'Prepared query time',verify:'Independent check'},
 bestLine=(v)=>arr.map(z=>+get(z,v)[type]);
 $('filters').innerHTML=select('profile','Hidden population',Object.entries(labels))+select('m','Implicit coordinates',X.map(j=>[j,sup(j)+' · '+j+' sites']))+select('type','Chart phase',Object.entries(modeLabel));
 let heroText={shared:'All factors share one prime. The number of nontrivial local eigenvalues selected determines their product.',changed:'One independent prime splits the earlier weight classes. The first prime has m possible weights, the extra prime has two.',balanced:'The solver discovers two independent prime-exponent groups. A product input lets it keep the two coefficient vectors separately.',resonant:'Matching spectra alone gives a bound of '+f(d.no_factor_bound)+'. Recognizing a prime and its square gives the exact smaller rank.',distinct:'Every local prime is different. Full universal rank coexists with a fast factored calculation on the supplied product input.'}[profile];
 let arms=d.rows.filter(v=>v.run==u+1).sort((a,b)=>a.whole-b.whole);
 return split(hero('Product input · '+f(m)+' sites',pow(m)+' → '+rank(d),heroText,[['Input',size(d.input_B)],['Proof',size(d.proof_B)],['Answer bits',f(d.answer_bits)]]),
 plot(modeLabel[type],X,[['Best assisted',bestLine(true)],['Best conventional',bestLine(false)]],m,'Time','Implicit'))+
 panel('Best measured time in each group',table(['Size','Rank','Slots','Assisted','Conventional','Ratio','Other run','Answer bits'],arr.map(z=>[sup(z.m),rank(z),f(z.polynomial_slots),tm(get(z,true).whole),tm(get(z,false).whole),ratio(ratioFor(z,u)),ratio(ratioFor(z,1-u)),f(z.answer_bits)]),X.indexOf(m))+
 call('All 40 cases matched the withheld ranks and answers. The fastest assisted route won no case in both runs against the fastest conventional option. All 280 mutations were rejected.')+
 note('The chart shows a phase of the variant with the lowest verified whole time at each size. The ratio is assisted divided by conventional. Retrospective selection compares three assisted options with six conventional options. The full table below gives matched comparisons.')+
 note('Slots count the coefficients stored in separate polynomial vectors. The product of the vector lengths gives the full linear rank. Only a product input allows this factored initialization here. No worker read a dense vector of the implied size.'),tag('Measured medians'))+
 panel('All nine variants at '+sup(m),table(['Local engine','Representation','Whole','Discovery','Initialize','Query','Check','Python peak'],arms.map(z=>[stages[z.engine],kinds[z.kind],...['whole','discovery','init','query','verify'].map(k=>tm(z[k])),size(z.peak_B)]),0)+
 note('The assisted method calls the original characteristic polynomial routine on every local 2×2 matrix. The Rust formula uses the same host interface with direct trace and determinant. The Python variant computes those invariants directly. All routes certify the minimum linear rank for arbitrary inputs and compute the exact output at power 31.')+
 note('These are medians of five samples after warm-up. Python allocation peaks are measured separately. They omit resident inputs and the native stack. Independent checking uses original-coordinate eigenrows and binary matrix powers.'))+
 panel('Which structure did the solver recover?',metrics([[f(d.prime_axes),'prime axes'],[f(d.group_slots),'distinct weighted factors'],[f(d.polynomial_slots),'polynomial slots']])+
 note('A shuffled list supplies local matrices, output rows and input columns in independently changed integer bases. Local factorization is visible. The solver derives the hidden spectra, factors their eigenvalues and identifies multiplicative collisions. All global reasoning here comes from the new adapter.')+
 call('The ambient dimension measures possible state coordinates. The explicit description has only '+f(m*8)+' integers. Construction, evaluation and proof sizes must be read alongside the dimension.'));
}
function draw(){
 document.querySelectorAll('nav button').forEach((b,i)=>{b.classList.toggle('active',i===page);b.setAttribute('aria-pressed',i===page)});
 for(let i=0;i<2;i++){let b=$('r'+i);b.classList.toggle('active',i===u);b.setAttribute('aria-pressed',i===u)}
 $('content').innerHTML=[showBank,inspect,wide,tensor][page]()+detail('How to read the evidence',note('Each module compares methods with equivalent inputs and proof duties. The banks, explicit cycles and tensors use different input contracts, algorithms and timers. Compare timings within the same workload.')+
 note('All-input rank is the fewest linear coordinates preserving the selected outputs under every allowed word over the rationals. A smaller rank alone gives no timing guarantee. Full rank rules out this kind of linear reduction for this output. Other query-specific methods may still be cheap.')+
 note('The two runs reuse the same cases. Each ratio uses times from one run. Results are descriptive on one host. Procedural separation and hash commitments track the sequence of tests. The source and offline replay commands accompany this file.'));
}
document.querySelector('nav').innerHTML=P.map((t,i)=>'<button onclick="go('+i+')">'+t+'</button>').join('');
let mobile=innerWidth<550;
addEventListener('resize',()=>{if((innerWidth<550)!==mobile){mobile=innerWidth<550;draw()}});
draw();
</script></body></html>'''
if __name__=='__main__':
    out=HERE/'Encabulator-Discovery.html'
    out.write_text(HTML.replace('__DATA__',json.dumps(load(),separators=(',',':')).replace('</','<\\/')))
    print(out.name,out.stat().st_size,'bytes')
