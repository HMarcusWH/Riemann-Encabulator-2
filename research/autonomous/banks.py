"""Offline replay for the primary and confirmation matrix banks only."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

# These digests pin the original records, including the amendment to word order.
# Local pins require a trusted starting copy. They do not attest to execution time.
PINS = {
    'SEARCH.sha256': '316623fc0166165f24216beb441926521ea886ed033521eb9ee55015b337f77a',
    'ORDER.sha256': '86a9b2a695088adcb2c1fac2e22d26c263644ffd9b5eee4d75b7ee9d91c81788',
    'lab/commitments.json': '11bfa1b1dd140bb599a4284e2795c5313326cb9a3938e1a16c6a34cdb9dc1ff4',
    'evidence/control/freeze.json': '731d267a99868d7f675b3dcbf4f5efe85077907b6e0f62b4bfb649abac9a4080',
    'evidence/science/freeze.json': '42709487ff4b96ff3188a131c41306dd7e36d515892c2c3ef80895c7cfe5bf48',
    'confirm/evidence/control/freeze.json': '5b9309e81a3bbec3a5d91abc2f4f03dfee42a9547b618db4f0c79ccfe63e448d',
    'confirm/evidence/science/freeze.json': '0a29e0a33f7d582a70bde29df5850343126c27d150a2c3288104cef56a8e9241',
}
SOURCE = ('core/src/main.rs', 'solver.py', 'verify.py', 'PROTOCOL.md')
TABLES = ('cases.csv', 'timings.csv', 'order-results.json')
BANKS = ('control', 'science')
PAIRS = ('primary', 'confirm')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, description):
    if not ok:
        raise ValueError(description)


def identical(first, second):
    require(first.read_bytes() == second.read_bytes(),
            f'Byte mismatch between {first} and {second}')


def pins():
    for name, expected in PINS.items():
        require(sha(ROOT / name) == expected, f'Changed pin target {name}')
    for name in ('SEARCH.sha256', 'ORDER.sha256'):
        for line in (ROOT / name).read_text().splitlines():
            expected, target = line.split('  ', 1)
            require(sha(ROOT / target) == expected, f'{name} mismatch for {target}')


def source_hashes(stage):
    return {Path(name).name: sha(stage / name) for name in SOURCE}


def archived(pair):
    return ROOT if pair == 'primary' else ROOT / 'confirm'


def verify_set(stage, evidence, bank):
    frozen = json.loads((evidence / 'freeze.json').read_bytes())
    require(source_hashes(stage) == frozen['source'], f'Staged source mismatch at {evidence}')
    bound = {'input': stage / 'blind' / f'{bank}.json',
             'certificates': evidence / 'certificates.json', 'raw': evidence / 'raw.csv'}
    for field, path in bound.items():
        require(sha(path) == frozen[field], f'Frozen {field} mismatch at {path}')
    return frozen


def stage_pairs(tmp):
    import stage_order
    stages = {}
    for pair in PAIRS:
        folder = tmp / pair
        stage_order.stage(folder, pair == 'confirm')
        require({p.name for p in (folder / 'blind').iterdir()} == {'control.json', 'science.json'},
                'Unexpected file alongside public inputs')
        for bank in BANKS:
            verify_set(folder, archived(pair) / 'evidence' / bank, bank)
        stages[pair] = folder
    return stages


def replay_archive(tmp):
    import score
    regenerated = tmp / 'archived-scores'
    regenerated.mkdir()
    score.resolve(ROOT, regenerated, checks=True)
    for name in TABLES:
        identical(regenerated / name, ROOT / name)
    print('Recreated all three archived score files byte for byte.', flush=True)


def compile_pair(folder, target):
    cargo = shutil.which('cargo') or str(Path.home() / '.cargo/bin/cargo')
    target.mkdir()
    for manifest in ('core/Cargo.toml', 'native/companions/discovery/native/Cargo.toml'):
        subprocess.run([cargo, '+1.85.1', 'build', '--offline', '--locked', '--release',
                        '--manifest-path', str(folder / manifest), '--target-dir', str(target),
                        '--jobs', '1'], cwd=folder, check=True, timeout=300)
    return (target / 'release/blind-quotient', target / 'release/encabulator-discovery-native')


def stable_rows(path):
    with path.open(newline='') as fd:
        rows = [{k: v for k, v in r.items() if not k.endswith('_ns')}
                for r in csv.DictReader(fd)]
    return sorted(rows, key=lambda r: (r['id'], r['method'], r['run'], r['round']))


def reproduce(tmp, stages, dest):
    import score
    dest.mkdir(parents=True, exist_ok=False)
    # Independent worker processes only receive staged public inputs. This isolates
    # their ordinary inputs, not filesystem access. It is not a secret trust boundary.
    executions = {}
    for pair, folder in stages.items():
        exe, helper = compile_pair(folder, tmp / (pair + '-target'))
        for bank in BANKS:
            print(f'Running {pair}/{bank}', flush=True)
            inp = folder / 'blind' / (bank + '.json')
            path = dest / pair / 'evidence' / bank
            subprocess.run([sys.executable, '-IB', str(folder / 'solver.py'),
                            str(inp), str(path), str(exe), str(helper)], cwd=folder, check=True)
            frozen = verify_set(folder, path, bank)
            require((frozen['binary'], frozen['helper']) == (sha(exe), sha(helper)),
                    'New executable receipt mismatch')
            executions[pair, bank] = path
    # Wait for all public predictions to be frozen before joining the answer files.
    view = tmp / 'fresh-scores'
    view.mkdir()
    for pair in PAIRS:
        base = view if pair == 'primary' else view / 'confirm'
        base.mkdir(exist_ok=True)
        (base / 'blind').symlink_to(stages[pair] / 'blind', target_is_directory=True)
        (base / 'lab').symlink_to(archived(pair) / 'lab', target_is_directory=True)
        (base / 'evidence').symlink_to(dest / pair / 'evidence', target_is_directory=True)
        for bank in BANKS:
            new = executions[pair, bank]
            old = archived(pair) / 'evidence' / bank
            identical(old / 'certificates.json', new / 'certificates.json')
            require(stable_rows(old / 'raw.csv') == stable_rows(new / 'raw.csv'),
                    f'Deterministic measurement fields differ at {new}')
    score.resolve(view, dest, checks=True)
    for name in ('cases.csv', 'order-results.json'):
        identical(ROOT / name, dest / name)
    print(f'All four proof files and fresh deterministic scores match. New measurements in {dest}')


def main():
    if not __debug__:
        raise RuntimeError('Run with Python assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', metavar='NEWDIR', type=Path,
                        help='also rebuild and rerun the four frozen searches into a new directory')
    args = parser.parse_args()
    pins()
    if hasattr(os, 'sched_getaffinity'):
        cpus = os.sched_getaffinity(0)
        os.sched_setaffinity(0, {4 if 4 in cpus else min(cpus)})
    with tempfile.TemporaryDirectory(prefix='banks-') as tmp:
        workspace = Path(tmp).resolve()
        stages = stage_pairs(workspace)
        replay_archive(workspace)
        if args.full is not None:
            reproduce(workspace, stages, args.full.resolve())


if __name__ == '__main__':
    main()
