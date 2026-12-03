#!/usr/bin/env python3
"""Rebuild the pinned native Lean closure and export theorem types and axioms."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile


PIN = '24895bed922d8a24ed8937c1cac56547260d4ddf'
TREE = '8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2'
VERSION = 'version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17'
WRAPPERS = {
    'all': Path(__file__).with_name('NativeAdmissionAudit.lean'),
    's02': Path(__file__).parent.parent / 's02' / 'S02Audit.lean',
    'x14': Path(__file__).parent.parent / 'x14' / 'X14Audit.lean',
    'x02-geometry': Path(__file__).with_name('X02PartialNativeAudit.lean'),
}
IMPORT = re.compile(r'^(?:public |private )?import\s+([A-Za-z0-9._]+)', re.MULTILINE)


def require(condition, label):
    if not condition:
        raise SystemExit(label)


def git(checkout, *args):
    return subprocess.check_output(['git', '-C', checkout, *args])


def module_path(module):
    return module.replace('.', '/') + '.lean'


def prepare(archive, mathlib, compiler, wrapper):
    version = subprocess.check_output([compiler, '--version'], text=True).strip()
    require(VERSION in version, 'wrong locked Lean compiler')
    require(git(archive, 'rev-parse', 'HEAD', 'HEAD^{tree}').decode().split() == [PIN, TREE],
            'wrong locked Lean source archive')
    clean = subprocess.run(['git', '-C', archive, 'diff', '--quiet', PIN, '--', 'Zeta23'], check=False)
    require(clean.returncode == 0, 'tracked Lean source bytes changed')
    lock = json.loads(git(archive, 'show', PIN + ':lake-manifest.json'))
    libs = []
    for item in lock['packages']:
        name = item['name']
        local = mathlib if name == 'mathlib' else mathlib / '.lake/packages' / name
        require(git(local, 'rev-parse', 'HEAD').decode().strip() == item['rev'],
                'wrong locked dependency: ' + name)
        library = local / '.lake/build/lib/lean'
        if library.is_dir():
            libs.append(library)
    available = set(git(archive, 'ls-tree', '-r', '--name-only', PIN, '--', 'Zeta23').decode().splitlines())
    seen, graph, external = set(), {}, set()

    def visit(name):
        if name in seen:
            return
        seen.add(name)
        path = module_path(name)
        if not name.startswith('Zeta23.'):
            external.add(name)
            return
        require(path in available, 'archive missing native module: ' + name)
        imports = IMPORT.findall((archive / path).read_text(encoding='utf-8'))
        for dependency in imports:
            visit(dependency)
        graph[name] = {dependency for dependency in imports if dependency.startswith('Zeta23.')}

    for name in IMPORT.findall(wrapper.read_text(encoding='utf-8')):
        visit(name)
    missing = [name for name in sorted(external) if name.startswith('Mathlib.') and
               not any((lib / module_path(name)).with_suffix('.olean').is_file() for lib in libs)]
    print(f'{len(graph)} pinned native modules; {len(missing)} missing Mathlib import roots', flush=True)
    for name in missing:
        print(module_path(name), flush=True)
    return graph, sorted(libs), missing, version


def compile_closure(args, graph, libs, wrapper):
    out = args.output.resolve()
    require(not out.exists(), 'choose a new replay directory')
    out.mkdir()
    (out / 'logs').mkdir()
    paths = [module_path(name) for name in graph]
    process = subprocess.Popen(['git', '-C', args.archive, 'archive', PIN, *paths], stdout=subprocess.PIPE)
    with process.stdout as stream, tarfile.open(fileobj=stream, mode='r|') as archive:
        archive.extractall(out, filter='data')
    require(process.wait() == 0, 'native source archive extraction failed')
    options = ['-Dpp.unicode.fun=true', '-DrelaxedAutoImplicit=false', '-DmaxHeartbeats=800000', f'--root={out}']
    env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, [out, *libs])))

    def build(name):
        source = module_path(name)
        argv = [args.lean, *options, '-o', str(Path(source).with_suffix('.olean')), source]
        with (out / 'logs' / (name + '.log')).open('wb') as log:
            subprocess.run(argv, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        return name

    complete, pending = set(), set(graph)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        active = {}
        while pending or active:
            ready = [name for name in graph if name in pending and graph[name] <= complete]
            for name in ready[:args.jobs - len(active)]:
                pending.remove(name)
                active[pool.submit(build, name)] = name
            require(active, 'native import graph has no ready module')
            finished, _ = wait(active, return_when=FIRST_COMPLETED)
            for task in finished:
                name = active.pop(task)
                try:
                    complete.add(task.result())
                except subprocess.CalledProcessError as error:
                    raise SystemExit(f'native compilation failed in {name}: {(out / "logs" / (name + ".log"))}') from error
                print(f'{len(complete)}/{len(graph)} {name}', flush=True)
    (out / wrapper.name).write_bytes(wrapper.read_bytes())
    for flags, log in [([], 'theorem-types-and-axioms.txt'), (['--trust=0'], 'theorem-types-and-axioms-trust-zero.txt')]:
        with (out / log).open('wb') as capture:
            subprocess.run([args.lean, *flags, *options, wrapper.name], cwd=out, env=env, stdout=capture, check=True)
    first = (out / 'theorem-types-and-axioms.txt').read_bytes()
    require(first == (out / 'theorem-types-and-axioms-trust-zero.txt').read_bytes(),
            'default and trust-zero receipts differ')
    print('NATIVE_ADMISSION_REPLAY_OK sha256=' + hashlib.sha256(first).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--mathlib', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--lean', default='lean')
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--subset', choices=WRAPPERS, default='all')
    args = parser.parse_args()
    require(args.jobs > 0, 'jobs must be positive')
    executable = shutil.which(args.lean)
    require(executable is not None, 'Lean executable was not found')
    args.lean = str(Path(executable).resolve())
    args.archive, args.mathlib = args.archive.resolve(), args.mathlib.resolve()
    wrapper = WRAPPERS[args.subset]
    graph, libs, missing, version = prepare(args.archive, args.mathlib, args.lean, wrapper)
    print(version)
    if args.preflight:
        return
    require(args.output is not None, 'full replay requires a fresh output directory')
    require(not missing, 'build the missing locked Mathlib imports before replay')
    compile_closure(args, graph, libs, wrapper)


if __name__ == '__main__':
    main()
