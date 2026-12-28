"""Read-only inventory exporter for a trusted RE2 checkout. No solution is generated."""
import argparse, json, sys, hashlib
from pathlib import Path

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None

def inventory(root):
    sys.path[:0]=[str(root/'companions/mcp/src'),str(root/'companions/discovery')]
    from encabulator_mcp import registry as r, outputs, guidance, service
    import research_case
    r.modules()
    def load(p):
        return json.loads((root/p).read_bytes())
    methods=load('companions/solver/data/catalogue.json')['routes']
    comp=load('companions/solver/data/composition.json')
    core=load('verification/module_contracts.json')
    dom=load('companions/mcp/src/encabulator_mcp/domains.json')
    tools={}
    for name in sorted(r.TOOLS):
        s=r.specification(name)
        r.model(name).model_validate(r.example(name),strict=True)
        tools[name]=dict(group=r.group_for(name),backend=r.backend_for(name),typed=name in outputs.SCHEMAS,
                         schema=hashlib.sha256(json.dumps(s,sort_keys=True,ensure_ascii=False).encode()).hexdigest())
    profiles={p:r.advertised(p) for p in r.PROFILES}
    return dict(tools=tools, profiles=profiles,
        prompts={p:sorted(service.prompts(p,names)) for p,names in profiles.items()},
        starters=[x[0]for x in guidance.ROUTES],
        starter_tools=sorted({n for _,calls,_ in guidance.ROUTES for n in calls}),
        methods={m['id']:[m['goal'],m['adapter'],m['scope']]for m in methods},
        goal_kinds=sorted({m['goal']for m in methods}),subjects=comp['contracts'],
        strategies={f"{m['kind']}/{m['rule']}/{m['strategy']}":m['requires']for m in comp['rules']},
        case_adapters=sorted(research_case.ADAPTERS),
        core_modules=sorted(m['id']for m in core['modules']),core_contracts=sorted(c['id']for c in core['contracts']),
        domains={k:sorted(v)for k,v in dom.items()},
        files={f:sha(root/f)for f in ('companions/solver/data/catalogue.json','companions/solver/data/composition.json',
            'companions/boardman/data/boardman-claims.json','verification/check_composition.py',
            'verification/check_case_contract.py','verification/measurements/pr64/results/proofs.json')})

def diff(before,after):
    changes={}
    for k in sorted(before.keys()|after.keys()):
        a,b=before.get(k,{}),after.get(k,{})
        if a==b:continue
        row=dict(added=sorted(set(b)-set(a)),removed=sorted(set(a)-set(b)))
        if isinstance(a,dict) and isinstance(b,dict):
            row['changed']=sorted(i for i in a.keys()&b.keys()if a[i]!=b[i])
        changes[k]=row
    return changes

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout',type=Path)
    p.add_argument('--compare',type=Path)
    a=p.parse_args()
    snap=inventory(a.checkout.resolve())
    if a.compare:
        snap=diff(json.loads(a.compare.read_bytes()),snap)
    print(json.dumps(snap,indent=2,sort_keys=True,ensure_ascii=False))
