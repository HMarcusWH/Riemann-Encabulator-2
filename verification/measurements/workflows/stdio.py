"""Run a read-only stdio regression panel against a trusted RE2 checkout.

python3 -IB stdio.py /path/to/RE2 > run.json
Requires the checkout's MCP Python dependencies, including Pydantic v2.
Use --server PATH for an installed encabulator-mcp. The checker fixture files
still come from the supplied repo. Use a matching revision and isolated venv.
"""
from pathlib import Path
import argparse, contextlib, collections, hashlib, json, os, subprocess, sys
from copy import deepcopy


def expect(yes, reason):
    if not yes:
        raise ValueError(reason)


def wire(x):
    return json.dumps(x, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()


def digest(x):
    body = json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256((body+'\n').encode()).hexdigest()


@contextlib.contextmanager
def client(root, profile, server):
    env = {k: v for k, v in os.environ.items() if not k.startswith('ENCABULATOR_')}
    env.pop("PYTHONPATH", None)
    if server:
        cmd=[str(Path(server).resolve())]
    else:
        env['PYTHONPATH']=str(root/'companions/mcp/src')
        cmd=[sys.executable,'-B','-m','encabulator_mcp']
    p = subprocess.Popen(cmd+['--profile',profile], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    ident=0
    def ask(method, **params):
        nonlocal ident
        ident+=1
        params['_meta']={'io.modelcontextprotocol/protocolVersion':'2026-07-28',
                         'io.modelcontextprotocol/clientCapabilities':{}}
        msg=dict(jsonrpc='2.0', id=ident, method=method, params=params)
        p.stdin.write(wire(msg)+b'\n')
        p.stdin.flush()
        ans=json.loads(p.stdout.readline())
        expect(ans.get('id')==ident and 'result' in ans, str(ans)[:240])
        return ans['result']
    def call(tool, args, error=False):
        result=ask('tools/call',name=tool,arguments=args)
        x=result['structuredContent']
        expect(result.get('isError',False) is error, (tool,str(x)[:175]))
        if not error:
            expect(json.loads(result['content'][0]['text'])==x, 'different text and structured JSON')
        return x
    try:
        yield ask,call
    finally:
        p.stdin.close()
        try:
            p.wait(timeout=12)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            raise


def relation(root,call):
    # Both original rows use one unknown. The certificate is a separating row vector.
    sys.path.insert(0,str(root/'verification'))
    import check_solver as S, check_linear as L
    q=json.loads((root/'companions/solver/examples/request.json').read_bytes())
    g=q['goal']
    keys,m,(b,),_=S.compile_rows(g)
    cert=dict(format='encabulator/linear-certificate-v1', kind='solve',
              matrix_sha256=L.Matrix(m).digest(), rhs_sha256=L.sha256(L.sparse_text(L.vector(b,m['rows']))),
              certificate=dict(solution=None,witness=[[0,'1'],[1,'-1']]))
    ev=dict(format='encabulator/relation-member-v1',goal_sha256=S.digest(g),
            row_keys_sha256=S.digest(keys),leaf=cert)
    node=dict(id='root',adapter='relation_member',expected_parents=[],goal=g,evidence=ev)
    out=[]
    for obj,expected in [(None,False),({'decided':True},True),({'member':True},False),({'member':False},True)]:
        n=deepcopy(node)
        if obj:
            n['objective']={**q['objective'],'conclusion':obj}
        rep=call('case_replay',dict(nodes=[n]))
        claim=rep['nodes'][0]['conclusion']
        expect(rep['replayed'] and claim['decided'] and claim['member'] is False,'relation decision')
        expect(rep['objectives']['complete'] is expected,'objective conflation')
        out.append(dict(objective=obj,member=claim['member'],replayed=rep['replayed'],complete=expected))
    changed=deepcopy(node)
    changed['goal']['blocks'][0]['target'][0][-1]='3'
    rep=call('case_replay',dict(nodes=[changed]))
    expect(not rep['replayed'] and 'root' in rep['unresolved'],'changed goal admitted')
    return dict(rows=out,modified_goal='unresolved')


def run(root,server):
    stats={'profiles':{}}
    for profile in ('full','linear','analysis','formal','solver','laws','solver-composition'):
        with client(root,profile,server) as (ask,call):
            discovery=ask('server/discover')
            defs=ask('tools/list')['tools']
            expect([t['name'] for t in defs]==sorted({t['name'] for t in defs}),'tool order')
            guide=call('engine_status',{'guide':'start'})
            status=call('engine_status',{})
            stats['profiles'][profile]=dict(listed=len(defs),instructions_bytes=len(discovery['instructions'].encode()),
                definitions_bytes=len(wire(defs)),start_bytes=len(wire(guide)),status_bytes=len(wire(status)),
                prompts=len(ask('prompts/list')['prompts']))
            if profile=='full':
                stats['relation']=relation(root,call)
                for name in ('fit_recurrence','discover_recurrence','check_recurrence','signed_comb','psd_budget'):
                    example=call('engine_status',dict(guide=name))['arguments']
                    result=call(name,example)
                    if name=='fit_recurrence':
                        expect(result['scope']=='sample_only' and result['status']=='proposed','sample scope')
                    elif name in ('discover_recurrence','check_recurrence'):
                        expect(result['scope']=='given_initial_state' and result['status']=='verified','orbit scope')
                    elif name=='signed_comb':
                        expect(result['status']=='established' and result['results'][0]['feasible'] is False,'comb polarity')
                    else:
                        expect(result['status']=='conditional','budget status')
                    stats[name]={k:result[k]for k in ('status','scope','sufficient','results')if k in result}
            if profile!='solver-composition':
                continue
            stats['observed_readiness']={'available_tool':'composition_solve' in status['available_tools'],
                'actions':call('engine_status',dict(guide='composition:integral_tower'))['actions']}
            folder=root/'verification/measurements/pr64/results'
            pairs=json.loads((folder/'proofs.json').read_bytes())
            report=json.loads((folder/'closure.json').read_bytes())
            expected=[row for tag in ('primary','control') for row in report[tag]['cases']]
            expect(len(pairs)==len(expected)==48,'frozen panel changed')
            counts=collections.Counter()
            by_kind={}
            strong=0
            for i,(q,proof) in enumerate(pairs):
                r=call('composition_solve',dict(action='check',request=q,proof=proof))
                expect(r['status']=='verified' and r['request_sha256']==digest(q)
                      and r['proof_sha256']==digest(proof),'receipt binding')
                expect(digest(r)==expected[i]['receipt_sha256'],'different historical receipt')
                k=q['objects'][q['subject']]['kind']
                c=r['conclusion']
                expect((c['status']=='certified')==r['objective_met'],'status mismatch')
                strong+=int((c.get('convergence') or {}).get('strong') is True)
                counts[c['status']]+=1
                by_kind.setdefault(k,collections.Counter())[c['status']]+=1
                other=pairs[(i+24)%48][0]
                expect(q!=other and k==other['objects'][other['subject']]['kind'],'pairing drift')
                e=call('composition_solve',dict(action='check',request=other,proof=proof),error=True)
                expect(e['code']=='CERTIFICATE_REJECTED' and e['mathematical_status']=='undetermined','wrong binding')
                counts['rejected_mismatches']+=1
            expect(counts==dict(certified=26,obstructed=22,rejected_mismatches=48) and strong==10,'frozen panel mismatch')
            stats['composition']=dict(counts=counts, by_kind=by_kind, explicit_strong=strong)
    return stats


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('checkout',type=Path)
    args.add_argument('--server', help='Absolute path to the matching installed stdio executable')
    a=args.parse_args()
    print(json.dumps(run(a.checkout.resolve(),a.server),indent=2))
