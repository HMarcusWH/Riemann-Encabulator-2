"""Replay finite research cases and reconcile exact branch, package and proof identities."""
import argparse
from fractions import Fraction as Q
import hashlib
import json
import os
import platform
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'verification'))
from release_identity import LABEL, MANIFEST

QA = ROOT / 'qa/integration'
FILTER_RECEIPTS = QA / f'filter/{LABEL}-receipts.json'
D = ROOT / 'companions/discovery'
V = ROOT / 'verification'
PY = [sys.executable, '-B']
HOSTS = ('ubuntu-latest', 'windows-latest')
# Manual compatibility runs may record an Apple lane outside release evidence.
MACHINES = {'ubuntu-latest': 'x86_64', 'windows-latest': 'AMD64', 'macos-15': 'arm64'}
SHARDS = ('quick', 'finite', 'spectral', 'delivery')
LANES = [(s, h) for s in SHARDS for h in (HOSTS if s == 'quick' else HOSTS[:1])]
SPECTRAL = dict(widthPass=164, widthFail=76, compact=1113, raw=10,
                goalsSha256='93d54e75e4d4f80a201b7b555de435b0133f342f3a858d35583a8b663455558e',
                proofsSha256='b3d5530c97ab4e3f36365f69085fe7dcd85166aff806b897d1604b1722dfd163')
BASE = 'c30854aaafbf9f6f29304fc752734cf9ab77c053'
VERIFIER = 'riemann-encabulator-2-proof-verifier'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    result = dict(items)
    require(len(items) == len(result), 'duplicate JSON field')
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def wire(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(wire(data))


def execute(*args, cwd=ROOT, code=0):
    proc = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE)
    if proc.returncode != code:
        print(proc.stdout.decode(errors='replace')[-2500:], file=sys.stderr)
        raise ValueError(f'{args} returned {proc.returncode}, expected {code}')
    return proc.stdout


def last(*args, **kwargs):
    return json.loads(execute(*args, **kwargs).splitlines()[-1], object_pairs_hook=unique)


def git(ref):
    return execute('git', 'rev-parse', '--verify', ref).decode().strip()


def registry():
    m = read(QA / 'manifest.json')
    require(m['baseline'] == BASE and m['format'] == 'research-replay-v1', 'unexpected base')
    cases = {c['id']: c for c in m['cases']}
    require(len(m['cases']) == len(cases) == 41 and set(c['unit'] for c in cases.values()) ==
            {f'C{i:02}' for i in range(1, 27)}, 'missing, repeated or unknown acceptance group')
    require(all(c['check'] and c['adverse'] and c['shard'] in SHARDS for c in cases.values()),
            'incomplete procedure')
    return cases


def obstructions():
    rows = read(QA / 'obstructions/index.json')
    require([x['id'] for x in rows] == [f'F{i:02}' for i in range(1, 23)], 'obstruction inventory')
    for row in rows:
        require(all(row.get(k) for k in ('claim', 'category', 'method', 'test', 'reopen', 'obstruction')),
                'unscoped obstruction')
        require(row['replay'] in {'trace', 'gram', 'normalization', 'exponent', 'review'} | registry().keys(),
                'unregistered counterexample')
    # Minimal countermodels. Review-only rows deliberately carry no computational verdict.
    require(Q(57, 25) < Q(5, 2) < Q(25, 8), 'subtrace scope')
    z = 1j
    require(z.imag != 0 and z * z.conjugate() == 1, 'positive Gram does not force reality')
    for c in (Q(3, 5), Q(-2, 9)):
        printed = Q(11, 7)
        raw = 2 * (printed + 2*c)
        require(raw != 2 * printed and raw == 2*printed + 4*c, 'diagonal correction')
    require(all(Q(1, 8*j) > 0 for j in range(1, 33)), 'finite exponent')
    return rows


def smoke(work):
    system = dict(kind='linear_solve', dimension=1, matrix=[['2']], rhs=['6'])
    for name in ('system', 'tie', 'positive', 'negative'):
        goal = work / (name + '.json')
        proof = work / (name + '.proof')
        p = system if name == 'system' else read(QA / f'filter/{name}.json')
        write(goal, p)
        policy = 'qualified' if name == 'system' else 'research'
        found = last(*PY, D / 'strategy_cli.py', goal, '--policy', policy, '--write-evidence', proof)
        require(found['status'] == 'verified' and read(proof) == found['evidence'], 'open discovery result')
        checked = last(*PY, D / 'strategy_check.py', goal, proof)
        require(checked['status'] == 'accepted' and checked['result'] == found['result'], 'independent replay')
        if name == 'system':
            require(found['result']['solution'] == ['3'], 'wrong system solution')
            p['rhs'] = ['9']
        else:
            require(found['result']['value'] == {'tie': '1', 'positive': '3', 'negative': '4'}[name],
                    'unexpected optimum')
            p['rowMajor'][0] = '999'
        wrong = work / (name + '.wrong')
        write(wrong, p)
        require(last(*PY, D / 'strategy_check.py', wrong, proof, code=2)['status'] == 'rejected',
                'wrong input accepted')


def install(work):
    npm = shutil.which('npm')
    require(npm, 'npm is required for installed replay')
    folder = work / 'consumer'
    folder.mkdir()
    execute(npm, 'pack', '--silent', '--ignore-scripts', '--pack-destination', folder,
            cwd=ROOT / 'companions/proof-runtime')
    archive, = folder.glob('*.tgz')
    execute(npm, 'install', '--offline', '--ignore-scripts', '--no-fund', '--no-audit', '--no-save',
            archive, cwd=folder)
    consumer = folder / 'consumer.mjs'
    shutil.copyfile(V / 'research/consumer.mjs', consumer)
    return consumer


def replay_words(work, consumer):
    """One external target, two independent implementations and one bound proof."""
    goal = work / 'words.json'
    proof = work / 'words.proof'
    shutil.copyfile(QA / 'strategies/million.json', goal)
    found = last(*PY, D / 'strategy_cli.py', goal, '--policy', 'research', '--write-evidence', proof)
    require(found['status'] == 'verified' and found['result']['value'] ==
            ['1698126615439951/24690355200', '7824451723416283/74071065600'], 'ordered sum drift')
    require(found['metrics']['aggregate_work'] == 1075, 'slot sum work drift')
    expected = read(proof)['proof']
    require(expected['rule'] == 'slot_sum_words', 'missing composite proof')
    require(last('node', consumer, 'words', work) == expected['certificate'], 'installed prefix mismatch')
    checked = last(*PY, D / 'strategy_check.py', goal, proof)
    require(checked['status'] == 'accepted' and checked['result'] == found['result'], 'ordered replay')


def replay_weighted_words(work, consumer):
    """Use the installed runtime to reconstruct and verify each million-word sum."""
    directory = work / 'weighted'
    execute(*PY, D / 'strategy/examples/weighted_words.py', directory)
    for name, result in [('train', ['1080874', '731879']), ('stream', ['117973', '33861'])]:
        target, packet = directory / (name + '.json'), directory / (name + '.proof')
        opts = ['--max-work', '10000000']
        if name == 'stream':
            opts.extend(['--weights-file', directory / 'weights.txt'])
        run = last(*PY, D / 'strategy_cli.py', target, '--policy', 'research', '--write-evidence', packet, *opts)
        require(run['status'] == 'verified' and run['result']['value'] == result, 'weighted result drift')
        checked = last(*PY, D / 'strategy_check.py', target, packet, *opts)
        require(checked['status'] == 'accepted' and checked['result'] == run['result'], 'weighted replay')
        require(last('node', consumer, name, directory) == read(packet)['proof']['certificate'],
                'installed weighted consumer disagreed')


def delivery(work, staging):
    target = work / 'host'
    mf = D / 'native/Cargo.toml'
    for mode in ('test', 'build'):
        execute('cargo', '+1.100.1', mode, '--manifest-path', mf, '--locked', '--release', '--target-dir', target)
    host = target / 'release' / ('encabulator-discovery-native' + ('.exe' if os.name == 'nt' else ''))
    cases = work / 'cases'
    execute(*PY, QA / 'filter/regenerate.py', '--host', host, '--out', cases)
    consumer = install(work)
    replay_words(work, consumer)
    replay_weighted_words(work, consumer)
    node = last('node', consumer, 'filters', cases)
    ref = read(FILTER_RECEIPTS)
    expected = [{k: v for k, v in r.items() if k != 'receiptSha256'} for r in ref['records']]
    require(node == dict(count=9, filters=expected), 'npm work or evidence disagreement')
    for row in expected:
        p = cases / f"{row['rows']}.proof.json"
        g = cases / f"{row['rows']}.goal.json"
        for flags in ([], ['-O']):
            oracle = [*PY, *flags, V / 'check_proof_v1.py', '--allow-filter']
            require(execute(*oracle, p, g) == g.read_bytes(), 'Python replay mismatch')
            bad = read(p)
            bad['steps'][0]['witness']['rowMajor'][-1] = '999999'
            altered = work / 'altered.json'
            altered.write_bytes(wire(bad))
            require(not execute(*oracle, altered, g, code=1), 'invalid certificate produced output')
    panels = os.getenv('ENCABULATOR_FILTER_PANELS')
    return last(*PY, V / 'research/delivery.py', '--cases', cases, '--consumer', consumer,
                *(['--staging', staging] if staging else []), *(['--panels', panels] if panels else []))


def paired(work, samples):
    """Use clean commits for the fixed core workloads, then compare research routes on this host."""
    base, head = work / 'base', work / 'candidate'
    current = git('HEAD')
    for folder, revision in ((base, BASE), (head, current)):
        execute('git', 'clone', '--quiet', '--shared', '--no-checkout', ROOT, folder)
        execute('git', 'checkout', '--quiet', '--detach', revision, cwd=folder)
    execute(*PY, V / 'compare_core.py', base, head, '--pairs', '16', '--out', work / 'core.json')
    core = read(work / 'core.json')
    require(core['commits'] == dict(base=BASE, candidate=current) and len(core['summary']) == 19
            and len(core['rounds_ns']) == 16 and core['first_in_pair'] == ['base', 'candidate']*8,
            'core comparison identity or round count')
    execute(*PY, V / 'compare_research_routes.py', '--output', work / 'routes.json')
    routes = read(work / 'routes.json')
    require(len(routes['observations']) == 6 and all(len(r['pairs']) == 16 for r in routes['observations'])
            and routes['promotion'] == 'none', 'route comparison coverage')
    if samples:
        write(samples, dict(core=core, research=routes))


def run_shard(shard, work, staging=None, samples=None):
    """Credit a case only after all commands in its required suite succeeded."""
    seen = []

    def passed(ids):
        seen.extend(ids.split())

    detail = {}
    if shard == 'quick':
        execute(*PY, V / 'replay_profile_packages.py', '--check-manifest')
        if execute('git', 'tag', '--list', 'v2.0.0-alpha.3').strip():
            require(git('refs/tags/v2.0.0-alpha.3^{commit}') == BASE, 'changed baseline tag')
        elif os.getenv('GITHUB_ACTIONS'):
            raise ValueError('release tag missing from CI checkout')
        passed('BASE')
        smoke(work)
        passed('REPLAY')
        execute(*PY, '-m', 'unittest', 'strategy.test_research_routes', 'strategy.test_research_budget',
                'strategy.test_positive_real_search', 'strategy.test_commuting_words', 'strategy.test_weighted_words', cwd=D)
        execute(*PY, '-m', 'unittest', 'test_positive_real', cwd=D / 'analysis')
        execute('node', '--test', 'domains/signed-prefix.test.mjs', 'domains/positive-real.test.mjs', 'domains/filter-bernstein.test.mjs',
                cwd=ROOT / 'companions/proof-runtime')
        passed('RULES METER RETAIN PREFIX ORACLE SEARCH')
        obstructions()
        passed('OBSTRUCTIONS')
        execute(*PY, V / 'test_integration.py')
        for check in ('test_measured_main', 'test_checked_performance', 'test_sequence_followup',
                      'test_recurrence_route'):
            execute(*PY, V / (check + '.py'))
        execute(*PY, V / 'formal/test_filters.py')
        passed('SHARDS')
        for script in ('test_publish_crates', 'test_rehearse_alpha2'):
            execute(*PY, V / (script + '.py'))
        passed('PUBLISH')
    elif shard == 'finite':
        runtime = ROOT / 'companions/proof-runtime'
        domains = ('covariance displacement height-ledger inequality-lift joint-rounding ordered-transform '
                   'positive-real restricted-pairs shared-labels signed-correlation signed-prefix sunflower '
                   'word-compression').split()
        tap = execute('node', '--test', '--test-reporter=tap',
                      *(f'domains/{d}.test.mjs' for d in domains), cwd=runtime)
        require(all(f'# {key} 0'.encode() in tap.splitlines() for key in ('fail', 'cancelled', 'skipped', 'todo'))
                and b'# pass 0' not in tap.splitlines(), 'skipped domain tests')
        execute('node', '--test', cwd=runtime)
        execute(*PY, ROOT / 'check_build.py')
        execute(*PY, '-m', 'unittest', 'test_signed_sums', 'test_minor_errors', cwd=D / 'analysis')
        for folder, ids in [('correlation', 'BINS'), ('covariance', 'ENERGY'), ('rounding', 'LAW ROUND'),
                            ('height', 'RADICAL BALANCE'), ('signed-sums', 'SUMS'), ('tensors', 'PLACE SECTOR'),
                            ('displacement', 'SPLIT BIT'), ('shared-labels', 'SHARED SWAP'),
                            ('minors', 'MINOR'), ('restrictions', 'KERNEL')]:
            print('Checking', folder, flush=True)
            execute(*PY, QA / folder / 'reference.py')
            passed(ids)
        execute(*PY, QA / 'comparisons/reference.py', '--runtime')
        passed('COMPARE-GRAPH COMPARE-CYCLE COMPARE-FOURIER COMPARE-MATMUL COMPARE-LP')
        paired(work, samples)
        passed('PROTECTED')
        execute(*PY, V / 'replay_documentation_examples.py', '--runtime')
        passed('LP FLOWER WORDS')
    elif shard == 'spectral':
        detail = last(*PY, QA / 'spectral/reference.py', install(work))
        require(detail == SPECTRAL, 'spectral drift')
        passed('SPECTRAL')
    elif shard == 'delivery':
        detail = delivery(work, staging)
        passed('HOST HISTORY WIRE CLOSED DELIVERY')
    require(sorted(seen) == required(shard) and seen, f'{shard} case inventory mismatch')
    return detail


def required(shard):
    return sorted(i for i, row in registry().items() if row['shard'] == shard)


def check_delivery(d, archive=None):
    pins = read(FILTER_RECEIPTS)
    require(pins['receiptSha256'] == hashlib.sha256(wire(pins['records'])).hexdigest(), 'invalid replay pins')
    require(d['archiveSha256'] == archive, 'staged source drift')
    extra = {'nativeSha256', 'wasiSha256', 'wheelSha256'}
    require(all(re.fullmatch('[a-f0-9]{64}', d[k]) for k in extra), 'missing installed artifact')
    if archive is not None or 'panelReplay' in d:
        panel = d.get('panelReplay')
        require(type(panel) is dict and panel.keys() == {'count', 'generatorSha256', 'consumersSha256'}
                and type(panel['count']) is int and panel['count'] == 63
                and all(isinstance(panel[k], str) and re.fullmatch('[a-f0-9]{64}', panel[k])
                        for k in ('generatorSha256', 'consumersSha256')), 'missing arithmetic replay')
    require(wire({k: v for k, v in d.items() if k not in extra | {'archiveSha256', 'panelReplay'}}) == wire(pins),
            'delivery policy, source, work or acceptance drift')


def lane(shard, host, detail, candidate, tree, run, attempt, head):
    return dict(shard=shard, host=host, machine=MACHINES.get(host, 'local'), candidate=candidate, tree=tree, run=run, attempt=attempt, head=head,
                manifest=digest(QA / 'manifest.json'), status='success', detail=detail,
                cases=[dict(id=i, status='passed') for i in required(shard)])


def check_lanes(rows, candidate, tree, run, attempt, head, archive=None):
    require(len(rows) == len(LANES), 'incomplete shard count')
    indexed = {(r['shard'], r['host']): r for r in rows}
    require(set(indexed) == set(LANES), 'unexpected, missing or duplicate shard')
    for shard, host in LANES:
        row = indexed[shard, host]
        detail = row['detail']
        if shard == 'delivery':
            check_delivery(detail, archive)
        else:
            require(detail == (SPECTRAL if shard == 'spectral' else {}), 'unexpected replay detail')
        require(wire(row) == wire(lane(shard, host, detail, candidate, tree, run, attempt, head)),
                f'{shard} / {host} acceptance rows or identity disagree')


def packages(staging, candidate):
    summary = read(staging / 'profile-package-summary.json')
    require(summary['format'] == 'encabulator-profile-package-reconciliation-v1' and
            summary['status'] == 'technical-preview' and summary['commit'] == candidate and
            summary['hosts'] == sorted(HOSTS), 'invalid staging summary')
    spec = read(ROOT / MANIFEST)
    names = {p['name'] for p in spec['packages']}
    entries = {p['name']: p for p in summary['archives']}
    require(len(entries) == len(summary['archives']) == 12 and names == entries.keys(), 'archive coverage')
    archives = []
    for name in sorted(names):
        r = entries[name]
        file = f"{name}-{spec['version']}.crate"
        p = staging / file
        require(r['file'] == file and r['version'] == spec['version'] and p.is_file() and not p.is_symlink()
                and r['bytes'] == p.stat().st_size > 0 and r['sha256'] == digest(p), 'substituted archive')
        archives.append(dict(name=name, bytes=r['bytes'], sha256=r['sha256']))
    return archives, summary['run'], summary['attempt'], entries[VERIFIER]['sha256']


def reconcile(rows, candidate, tree, staging, run, attempt, head):
    archives, stage, number, archive = packages(staging, candidate) if staging else ([], '', '', None)
    if staging:
        require(head == candidate and all(re.fullmatch('[1-9][0-9]*', n) for n in (stage, number, run, attempt)),
                'wrong candidate or attempt')
    check_lanes(rows, candidate, tree, run, attempt, head, archive)
    return dict(format='encabulator-research-integration-v1', candidate=candidate, tree=tree, head=head,
                run=run, attempt=attempt, staging_run=stage, staging_attempt=number, archives=archives,
                status='success' if staging else 'preview', lanes=sorted(rows, key=lambda x: (x['shard'], x['host'])))


def validate_candidate(receipt, candidate, tree, staging, run, attempt):
    try:
        require(staging is not None, 'release requires staging')
        expected = reconcile(receipt['lanes'], candidate, tree, staging, run, attempt, candidate)
        require(wire(receipt) == wire(expected), 'integration does not match staged release')
    except (OSError, KeyError, TypeError, IndexError, AttributeError) as error:
        raise ValueError('malformed release evidence') from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--list', action='store_true')
    mode.add_argument('--obstructions', action='store_true')
    mode.add_argument('--shard', choices=SHARDS)
    mode.add_argument('--quick', action='store_true')
    mode.add_argument('--full', action='store_true')
    mode.add_argument('--reconcile', type=Path, help='CI directory of lane artifacts')
    parser.add_argument('--method')
    parser.add_argument('--host', default='local')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--samples', type=Path)
    parser.add_argument('--staging', type=Path)
    args = parser.parse_args()
    if args.list:
        for i, row in registry().items():
            print(i, row['shard'], row['check'])
        return
    if args.obstructions:
        choices = [r for r in obstructions() if not args.method or args.method == r['method']]
        require(choices, 'unknown method')
        print(wire(choices).decode())
        return
    candidate, tree = git('HEAD'), git('HEAD^{tree}')
    head = os.getenv('PR_HEAD') or candidate
    run, attempt = os.getenv('GITHUB_RUN_ID', 'local'), os.getenv('GITHUB_RUN_ATTEMPT', 'local')
    staging = args.staging.resolve() if args.staging else None
    if staging:
        require(candidate == os.environ.get('CANDIDATE') and head == candidate, 'wrong staging commit')
        _, sr, sa, archive = packages(staging, candidate)
        require((sr, sa) == (os.getenv('STAGING_RUN'), os.getenv('STAGING_ATTEMPT')), 'stale staging')
    if args.reconcile:
        paths = sorted(args.reconcile.rglob('lane.json'))
        data = reconcile([read(p) for p in paths], candidate, tree, staging, run, attempt, head)
        if staging:
            validate_candidate(data, candidate, tree, staging, run, attempt)
        print('Reconciled', len(paths), 'lanes for', candidate, data['status'])
    else:
        if args.host != 'local':
            require(args.host in MACHINES and platform.machine() == MACHINES[args.host],
                    'unexpected research host architecture')
        results = []
        for shard in SHARDS if args.full else [args.shard or 'quick']:
            with tempfile.TemporaryDirectory() as name:
                detail = run_shard(shard, Path(name), staging, args.samples.resolve() if args.samples else None)
            if shard == 'delivery':
                check_delivery(detail, archive if staging else None)
            results.append(lane(shard, args.host, detail, candidate, tree, run, attempt, head))
            print('Passed', shard, len(required(shard)), 'groups', flush=True)
        data = results if args.full else results[0]
    if args.out:
        write(args.out, data)


if __name__ == '__main__':
    main()
