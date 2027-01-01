"""Reconstruct the seven proposed release assets from reconciled GitHub Actions receipts."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
LOCAL = json.loads((HERE/'candidate.json').read_bytes())
SHA, TREE = LOCAL['commit'], LOCAL['tree']
SDK = 'solver-sdk.zip'
MCP = 'encabulator-mcp-0.12.0.zip'
FULL = 'encabulator-full-linux-x86_64-0.12.0.zip'
WHEEL = 'riemann_encabulator_mcp-0.12.0-py3-none-any.whl'
SDIST = 'riemann_encabulator_mcp-0.12.0.tar.gz'
SUMS = 'SHA256SUMS'
SDK_PIN = 'c891a931451dd76cfe1ad38958bc7eb5bee81b54efb9092b9d3a4ee049b9d8e8'
RUNS = {'mcp':53096444857, 'solver':53096444919, 'proof-verifier':53096444847}
REPO = 'HMarcusWH/Riemann-Encabulator-2'


def need(test, message):
    if not test:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def members(z, names):
    need(sorted(z.namelist()) == sorted(names), 'unexpected ZIP contents')


def archive(data):
    return ZipFile(BytesIO(data))


def download(receipts, workflow, name):
    source = receipts['workflows'][workflow]
    need(source['id'] == RUNS[workflow] and source['attempt'] == 1, 'changed run or attempt')
    info = source['artifacts'][name]
    raw = subprocess.check_output(['gh','api',f"repos/{REPO}/actions/artifacts/{info['id']}/zip"])
    need(info['digest'] == 'sha256:'+digest(raw) and info['bytes'] == len(raw), name)
    return raw


def verify_proof(raw):
    with archive(raw) as z:
        report = json.loads(z.read('python-sdk/replay.json'))
        need(report['candidateCommit'] == SHA, 'proof SDK commit')
        for key in ('wheel','sdist'):
            need('2.0.0a4' in report[key], 'proof SDK version')
            content = z.read('python-sdk/'+report[key])
            need(digest(content) == report[key+'Sha256'] and len(content) == report[key+'Bytes'],key)
        need(digest(z.read('staged/encabulator-proof-verifier')) == report['nativeVerifierSha256'],'proof executable')
        with archive(z.read('python-sdk/'+report['wheel'])) as w:
            for path,pin in report['checkedFilesSha256'].items():
                need(digest(w.read(path)) == pin,path)
                if path.startswith('encabulator_proof/'):
                    need(w.read(path) == (Path('companions/python-sdk/src')/path).read_bytes(),path)
    return report


def assemble(mcp, full, solver):
    assets = {MCP:mcp, FULL:full}
    with archive(mcp) as z:
        members(z,[WHEEL,SDIST,'install.py',SUMS])
        sums = ''.join(f"{digest(z.read(n))}  {n}\n" for n in (WHEEL,SDIST,'install.py'))
        need(z.read(SUMS) == sums.encode(), 'installer checksums')
        need(z.read('install.py') == Path('companions/mcp/install.py').read_bytes(), 'installer drift')
        assets[WHEEL],assets[SDIST] = z.read(WHEEL), z.read(SDIST)
    with archive(assets[WHEEL]) as wheel:
        names = [name for name in wheel.namelist() if name.startswith('encabulator_mcp/')]
        need(sorted(names) == json.loads(Path('qa/calculus/wheel_paths.json').read_bytes()),'wheel inventory')
        for name in names:
            prefix = 'encabulator_mcp/_engine/'
            path = Path(name[len(prefix):]) if name.startswith(prefix) else Path('companions/mcp/src')/name
            need(wheel.read(name) == path.read_bytes(), name)
    with archive(full) as z:
        manifest = json.loads(z.read('bundle.json'))
        need(manifest['revision'] == SHA and manifest['machine'] == 'x86_64','bundle identity')
        bins = ['encabulator-mcp-native','encabulator-linear','encabulator-solver','encabulator-proof-verifier',
                'reference','sparse','accumulate']
        expected = ['install.py','source.zip',*('bin/'+name for name in bins)]
        members(z,expected+['bundle.json'])
        need(z.read('install.py') == Path('companions/mcp/install.py').read_bytes(),'bundle installer')
        need(manifest['sha256'] == {n:digest(z.read(n)) for n in expected},'bundle hashes')
        with archive(z.read('source.zip')) as source:
            need(source.comment == SHA.encode(),'bundled Git revision')
            names = [p for p in source.namelist() if not p.endswith('/')]
            tracked = subprocess.check_output(['git','ls-tree','-r','--name-only','-z',SHA]).decode().split('\0')[:-1]
            need(sorted(names) == sorted('source/'+p for p in tracked),'bundled Git inventory')
            for path in tracked:
                need(source.read('source/'+path) == Path(path).read_bytes(),path)
    with archive(solver) as z:
        members(z,[SDK,SDK+'.sha256'])
        assets.update({n:z.read(n) for n in z.namelist()})
    need(digest(assets[SDK]) == SDK_PIN, 'solver SDK differs from reviewed artifact')
    need(assets[SDK+'.sha256'] == f'{SDK_PIN}  {SDK}\n'.encode(),'SDK checksum')
    with archive(assets[SDK]) as z:
        manifest = json.loads(z.read('CONTENTS.json'))
        members(z,[*manifest['files'],'CONTENTS.json'])
        need(manifest['version'] == '2.0.0-alpha.14' and len(manifest['files']) == 438,'SDK inventory')
        for name,pin in manifest['files'].items():
            need(digest(z.read(name)) == pin,name)
    assets[SUMS] = ''.join(f'{digest(assets[n])}  {n}\n' for n in sorted(assets)).encode()
    return assets


def main(receipt, out):
    need(subprocess.check_output(['git','rev-parse','HEAD','HEAD^{tree}'],text=True).splitlines() ==
         [SHA,TREE] and not subprocess.check_output(['git','status','--porcelain']),'candidate checkout')
    record = json.loads(receipt.read_bytes())
    need(record['event'] == 'push' and record['head'] == record['tested'] == SHA,'wrong receipts')
    proof = verify_proof(download(record,'proof-verifier',f'proof-verifier-ubuntu-latest-{SHA}-53096444847-1'))
    assets = assemble(download(record,'mcp','encabulator-mcp-'+SHA),
                      download(record,'mcp','encabulator-full-linux-x86_64-'+SHA),
                      download(record,'solver','encabulator-solver-sdk-'+SHA))
    out.mkdir()
    delivery = out/'assets'
    delivery.mkdir()
    for name,data in assets.items():
        (delivery/name).write_bytes(data)
    report = dict(commit=SHA,tree=TREE,version='0.12.0',runs=RUNS,attempt=1,publication_authorized=False,
                  assets={n:digest(data) for n,data in assets.items()},proof_sdk=proof)
    (out/'mcp-distribution.json').write_text(json.dumps(report,indent=2)+'\n')
    print(assets[SUMS].decode())


if __name__ == '__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
