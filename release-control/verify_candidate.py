"""Read-only final review. Run from the selected main checkout with the control branch alongside."""
from pathlib import Path
from io import BytesIO
import json
import subprocess
import sys
import tempfile
import time
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path('verification').resolve()))
import ci_acceptance as ci
import prepare_downloads as assets
import replay_staging as stage
from replay_integration import validate_candidate
from measurements.alpha13.platforms import compare

SHA, TREE, need = stage.SHA, stage.TREE, stage.need
QUAL = 52812499643
MANUAL = 52811263474
BASE = 'ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee'
APPROVAL = 'd2e537534b38e91bca49a9482f3027a253389736f42b5ea6a42da39c9539f56b'
INVENTORY = json.loads(ci.INVENTORY.read_bytes())


def save(out, name, data):
    (out/name).write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')


def runs(event):
    page = ci.api(f'runs?head_sha={SHA}&event={event}&per_page=100')
    rows = ci.unique(page,'workflow_runs')
    data = {}
    for row in rows:
        key = Path(row['path']).stem
        if key not in INVENTORY and key != 'production-qualification':
            continue
        need(row['head_sha']==SHA and row['head_branch']=='main' and row['event']==event and
             row['run_attempt']==(2 if key=='analytical-integration' else 1) and key not in data, f'changed candidate or attempt for {key}')
        need(row['status']!='completed' or row['conclusion']=='success', f'{key} failed, see {row["html_url"]}')
        data[key] = row
    return data


def complete(row):
    return row and row['status']=='completed' and row['conclusion']=='success'


def qualification(out):
    target = out/'production-verification.json'
    subprocess.run([sys.executable,'-BI','verification/production_hosted.py','verify','--repo','.',
                    '--candidate-commit',SHA,'--base-commit',BASE,'--trusted-commit',SHA,
                    '--approval-file',str(stage.HERE.parent/'approval.json'),'--approval-sha256',APPROVAL,
                    '--run-id',str(QUAL),'--run-attempt','1','--repository-id','1481027583',
                    '--output',str(target)],check=True)
    data = json.loads(target.read_bytes())
    need(data['provider_integrity']=='FINAL_AND_HOST_ARTIFACT_DIGESTS_VERIFIED' and
         data['candidate_tree']==TREE and data['package_sha256']==stage.PINS['order'][0]['sha256']
         and data['package_size_bytes']==609659, 'qualification package identity')


def research(out, run):
    key = 'research-integration'
    prefix = 'runs/'+str(run['id'])
    receipt = ci.reconcile(key,INVENTORY[key],'workflow_dispatch',SHA,SHA,run,
                           ci.api(prefix+'/attempts/1/jobs?per_page=100'),ci.api(prefix+'/artifacts?per_page=100'))
    save(out,'research.json',receipt)
    name = f"research-integration-{SHA}-{run['id']}-1"
    item = receipt['artifacts'][name]
    raw = stage.api(f"artifacts/{item['id']}/zip")
    need(item['digest']=='sha256:'+assets.digest(raw),name)
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assets.members(z,['integration.json'])
        report = json.loads(z.read('integration.json'))
    need(report['staging_run']==stage.RUN and report['staging_attempt']==stage.ATTEMPT,'research staging identity')
    with tempfile.TemporaryDirectory() as work:
        staging = Path(work)/'packages'
        summary = f'optional-profile-summary-{SHA}-{stage.RUN}-1'
        rows = ci.api('runs/'+stage.RUN+'/artifacts?per_page=100')
        row, = [a for a in ci.unique(rows,'artifacts') if a['name']==summary and not a['expired']]
        stage.download(row,staging)
        validate_candidate(report,SHA,TREE,staging,str(run['id']),'1')
    save(out,'integration.json',report)


def observations(out,record):
    for provider in ('ubuntu-latest','windows-latest','macos-15'):
        label = f'mcp-observations-{provider}-{SHA}-{MANUAL}-1'
        row = record['workflows']['mcp']['artifacts'][label]
        raw = stage.api(f"artifacts/{row['id']}/zip")
        need(row['digest']=='sha256:'+assets.digest(raw),label)
        with zipfile.ZipFile(BytesIO(raw)) as z:
            def read(name):
                path, = [p for p in z.namelist() if p==name or p.endswith('/'+name)]
                return z.read(path)
            audit = compare(json.loads(read('test-report.json')),provider,SHA,'1')
            need(audit==json.loads(read('coverage-change.json')),provider)
            save(out,provider+'.json',audit)
            if provider=='ubuntu-latest':
                manifest = json.loads(read('interaction-results/run.json'))
                summary = read('results/summary.json')
                need(manifest['commit']==SHA and manifest['tree']==TREE and manifest['complete'] and
                     not manifest['membership_only'] and manifest['run']==str(MANUAL) and
                     manifest['attempt']=='1' and manifest['summary_sha256']==assets.digest(summary),'interaction plan')
                (out/'summary.json').write_bytes(summary)
                (out/'observations.jsonl.gz').write_bytes(read('results/observations.jsonl.gz'))
                subprocess.run([sys.executable,'-IBS','companions/mcp/tests/interface_results.py',
                                out/'observations.jsonl.gz','--verify',out/'summary.json'],check=True)


def main(out):
    out.mkdir()
    done = set()
    for _ in range(150):
        push, manual = runs('push'),runs('workflow_dispatch')
        need(set(push)==set(INVENTORY) and str(push['profile-packages']['id'])==stage.RUN,'push inventory')
        need(manual['production-qualification']['id']==QUAL and manual['mcp']['id']==MANUAL,'manual runs')
        if 'qualification' not in done and complete(manual['production-qualification']):
            qualification(out)
            done.add('qualification')
        integration = manual.get('research-integration')
        if 'research' not in done and complete(integration):
            research(out,integration)
            done.add('research')
        if 'distributions' not in done and all(complete(push[k]) for k in assets.RUNS):
            docs = {}
            for key in assets.RUNS:
                run = push[key]
                prefix = 'runs/'+str(run['id'])
                docs[key] = ci.reconcile(key,INVENTORY[key],'push',SHA,SHA,run,
                            ci.api(prefix+'/attempts/1/jobs?per_page=100'),ci.api(prefix+'/artifacts?per_page=100'))
            save(out,'distribution-runs.json',dict(event='push',head=SHA,tested=SHA,workflows=docs))
            assets.main(out/'distribution-runs.json',out/'delivery')
            done.add('distributions')
        if 'push' not in done and all(complete(r) for r in push.values()):
            save(out,'push.json',ci.collect('push',SHA,SHA))
            done.add('push')
        if 'manual' not in done and complete(manual['mcp']):
            record = ci.collect('workflow_dispatch',SHA,SHA)
            save(out,'manual-mcp.json',record)
            observations(out,record)
            done.add('manual')
        print('Replayed',sorted(done),flush=True)
        if len(done)==5:
            need(subprocess.check_output(['gh','api','repos/'+stage.REPO+'/commits/main','--jq','.sha'],
                                         text=True).strip()==SHA,'main changed')
            save(out,'publisher-inputs.json',dict(candidate=SHA,staging_run=stage.RUN,staging_attempt='1',
                 qualification_run=str(QUAL),qualification_attempt='1',integration_run=str(integration['id']),
                 integration_attempt='1',release_approved=False))
            return
        time.sleep(60)
    raise SystemExit('Incomplete review. Check queued jobs before selecting any new attempt.')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
