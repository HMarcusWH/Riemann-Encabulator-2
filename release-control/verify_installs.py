"""Cross-check PR identity, installed MCP runs and every published Linux executable."""
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from prepare_downloads import FULL, REPO, SHA, TREE, WHEEL, SDIST, archive, digest, need

ACCEPTED = 18427415604
PR_PIN = '67294b639d30e7651b20c78d2b5521974ec96233ba84269d04663238f214ee55'
MANUAL = 53209073728
PUSH = 53208702667
PLATFORMS = {'ubuntu-latest': {'complete': 532},
             'windows-latest': {'complete': 355, 'partial': 1, 'skipped': 176}}
ENGINES = dict(NATIVE='encabulator-mcp-native', SOLVER='encabulator-solver',
               LINEAR='encabulator-linear', VERIFIER='encabulator-proof-verifier',
               **{k.upper():k for k in ('reference', 'sparse', 'accumulate')})


def fetch(artifact, pin):
    raw = subprocess.check_output(['gh', 'api', f'repos/{REPO}/actions/artifacts/{artifact}/zip'])
    need(digest(raw) == pin, 'provider digest mismatch')
    return raw


def reconcile_pr(raw, current):
    with archive(raw) as z:
        need(z.namelist() == ['accepted-pr.json'], 'PR receipt archive')
        before = json.loads(z.read('accepted-pr.json'))
    need(before['pull_request']['merged'] is None and current['pull_request']['merged'] == SHA
         and current['pull_request']['tree'] == TREE and current['pull_request']['merged_at']
         and current['pull_request']['number'] == 89, 'merge identity')
    before['pull_request'].update(merged=SHA, merged_at=current['pull_request']['merged_at'])
    need(len(before['workflows']) == 13, 'PR inventory')
    for key, workflow in before['workflows'].items():
        association = current['workflows'][key]['association']
        need(workflow['association'] == 'provider' and association in ('provider','verified-merge'),
             'PR association')
        workflow['association'] = association
    need(before == current, 'PR jobs, artifacts or identities changed after merge')


def verify_host(z, host, run, programs, assets, out):
    def read(name):
        return json.loads(z.read('mcp-receipts/'+name+'.json'))
    need(len(set(z.namelist())) == len(z.namelist()), 'duplicate MCP evidence')
    test = read('test-report')
    need(test['commit'] == SHA and str(test['attempt']) == '1' and test['success'] is True
         and test['total'] == len(test['records']) == 532 and test['counts'] == PLATFORMS[host],
         'installed test coverage')
    inventory = read('inventory')
    need(inventory['revision'] == SHA and inventory['tree'] == TREE
         and inventory['package'] == '0.13.0' and inventory['imports'] == 'installed'
         and len(inventory['profiles']) == 7, 'installed inventory')
    if host == 'ubuntu-latest':
        need(read('rebuild') == dict(rust='1.100.1', target='x86_64-unknown-linux-musl', sha256=programs),
             'Linux rebuild differs from bundle')
        need(read('full-engine')['returncode'] == read('from-bundle')['returncode'] == 0,
             'installer failure')
        if run == PUSH:
            need(inventory['wheel']['wheel_sha256'] == assets[WHEEL]
                 and inventory['sdist_sha256'] == assets[SDIST], 'tested distributions differ')
        if run == MANUAL:
            trace = json.loads(z.read('interaction-results/run.json'))
            need(trace['commit'] == SHA and trace['tree'] == TREE and trace['complete'] is True
                 and not trace['membership_only'] and trace['module'] == '0.13.0'
                 and str(trace['run']) == str(run) and str(trace['attempt']) == '1'
                 and trace['plan'] == digest(Path('qa/calculus/interface-plan.csv').read_bytes())
                 and all(trace['engines'][k] == programs[v] for k,v in ENGINES.items()),
                 'MCP replay identity or engines differ')
            raw = z.read('interaction-results/results/summary.json')
            need(digest(raw) == trace['summary_sha256'] and json.loads(raw)['total'] == 18795,
                 'incomplete interface campaign')
            (out/'summary.json').write_bytes(raw)
            (out/'observations.jsonl.gz').write_bytes(z.read('interaction-results/results/observations.jsonl.gz'))
            subprocess.run([sys.executable, '-IBS', 'companions/mcp/tests/interface_results.py',
                            out/'observations.jsonl.gz', '--verify', out/'summary.json'], check=True)
    return inventory['wheel']['payload_sha256']


def main(out):
    def read(name):
        return json.loads((out/(name+'.json')).read_bytes())
    original = fetch(ACCEPTED, PR_PIN)
    reconcile_pr(original, read('pr'))
    (out/'pre-merge.zip').write_bytes(original)
    assets = read('mcp-distribution')['assets']
    with archive((out/'assets'/FULL).read_bytes()) as z:
        programs = {v:digest(z.read('bin/'+v)) for v in ENGINES.values()}
    payloads = set()
    for event, run in [('main',PUSH),('manual',MANUAL)]:
        mcp = read(event)['workflows']['mcp']
        need(mcp['id'] == run and mcp['attempt'] == 1, 'wrong MCP workflow or attempt')
        for host in PLATFORMS:
            row = mcp['artifacts'][f'mcp-observations-{host}-{SHA}-{run}-1']
            raw = fetch(row['id'], row['digest'].removeprefix('sha256:'))
            need(len(raw) == row['bytes'], 'archive size')
            with archive(raw) as z:
                payloads.add(verify_host(z, host, run, programs, assets, out))
    need(len(payloads) == 1, 'MCP payload mismatch')
    print('PR records agree. Both runs verified on Linux and Windows.', programs)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
