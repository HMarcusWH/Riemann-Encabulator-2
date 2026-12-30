"""Reconcile downloaded CI archives against a clean Alpha 13 checkout. Read-only on GitHub."""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE/'candidate.json').read_bytes())
SHA, TREE = PINS['commit'], PINS['tree']
RUN, ATTEMPT = str(PINS['run']), str(PINS['attempt'])
REPO = 'HMarcusWH/Riemann-Encabulator-2'


def need(value, message):
    if not value:
        raise ValueError(message)


def api(path):
    return subprocess.check_output(['gh', 'api', 'repos/'+REPO+'/actions/'+path])


def download(row, folder):
    raw = api('artifacts/'+str(row['id'])+'/zip')
    need(row['digest'] == 'sha256:'+sha256(raw).hexdigest(), 'provider digest')
    from io import BytesIO
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        files = archive.infolist()
        need(len(files) == len(set(archive.namelist())) == 15, 'package count')
        folder.mkdir()
        for item in files:
            name = item.filename
            need(name not in ('', '.', '..') and Path(name).name == name and not item.is_dir(), name)
            (folder/name).write_bytes(archive.read(item))


def replay(out):
    head = subprocess.check_output(['git','rev-parse','HEAD','HEAD^{tree}'], text=True).splitlines()
    need(head == [SHA,TREE] and not subprocess.check_output(['git','status','--porcelain']), 'candidate checkout')
    sys.path.insert(0,str(Path('verification').resolve()))
    import ci_acceptance as ci
    from reconcile_profile_packages import HOSTS, reconcile
    from rehearse_alpha2 import rehearse
    prefix = 'runs/'+RUN
    run = json.loads(api(prefix))
    need(str(run['run_attempt']) == ATTEMPT and str(run['id']) == RUN, 'staging attempt')
    rows = json.loads(api(prefix+'/artifacts?per_page=100'))
    report = ci.reconcile('profile-packages', json.loads(ci.INVENTORY.read_bytes())['profile-packages'],
                          'push', SHA, SHA, run, json.loads(api(prefix+'/attempts/'+ATTEMPT+'/jobs?per_page=100')), rows)
    suffix = f'-{SHA}-{RUN}-{ATTEMPT}'
    artifacts = {a['name']:a for a in rows['artifacts'] if a['name'] in report['artifacts']}
    with tempfile.TemporaryDirectory() as work:
        hosts, staged, rebuilt = (Path(work)/name for name in ('hosts','staged','rebuilt'))
        hosts.mkdir()
        for host in HOSTS:
            name = 'optional-profile-packages-'+host+suffix
            download(artifacts[name], hosts/name)
        download(artifacts['optional-profile-summary'+suffix], staged)
        observed = reconcile(hosts,SHA,RUN,ATTEMPT,rebuilt)
        (rebuilt/'profile-package-summary.json').write_text(json.dumps(observed,indent=2)+'\n')
        rehearsal = rehearse(rebuilt,SHA,RUN,ATTEMPT)
        need(rehearsal['publicationAuthorized'] is False, 'unexpected publication flag')
        need([r['name'] for r in rehearsal['order']] == PINS['packages'], 'package order')
        (rebuilt/'alpha13-dry-run.json').write_text(json.dumps(rehearsal,indent=2)+'\n')
        need({p.name:p.read_bytes() for p in staged.iterdir()} ==
             {p.name:p.read_bytes() for p in rebuilt.iterdir()}, 'hosted and replayed summary differ')
        out.mkdir()
        for name,doc in [('staging',report),('archive-replay',rehearsal)]:
            (out/(name+'.json')).write_text(json.dumps(doc,indent=2)+'\n')
        print('Linux and Windows receipts, twelve archives, consumer lock, registry pages and dry run matched.')


if __name__ == '__main__':
    replay(Path(sys.argv[1]))
