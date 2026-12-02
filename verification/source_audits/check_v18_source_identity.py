#!/usr/bin/env python3
"""Recheck v1.8 source bytes against the frozen archive and observed M53 identity."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


ARCHIVE = '24895bed922d8a24ed8937c1cac56547260d4ddf'
TREE = '8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2'
M53_SHA256 = 'edc7f6566c5478975c1d6e1cd7627a75112da012872bae5995bab59f02459142'
RECEIPT = Path(__file__).with_name('v18_source_identity.json')


def require(condition, label):
    if not condition:
        raise SystemExit(label)


def check_bytes(data, row):
    expected = hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
    require(len(data) == row['size_bytes'] and expected == row['git_blob_sha1']
            and hashlib.sha256(data).hexdigest() == row['sha256'],
            'source bytes differ for ' + (row.get('path') or row['filename']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--m53', type=Path, required=True)
    parser.add_argument('--build-spec', type=Path)
    args = parser.parse_args()
    record = json.loads(RECEIPT.read_bytes())

    def git(*args_, text=False):
        return subprocess.check_output(['git', '-C', args.archive, *args_], text=text)

    require(git('rev-parse', ARCHIVE + '^{tree}', text=True).strip() == TREE,
            'frozen archive tree differs')
    require(record['archive']['commit'] == ARCHIVE and record['archive']['tree'] == TREE,
            'receipt uses a different archive')
    manifest_paths = set()
    for row in record['manifests']:
        data = git('show', ARCHIVE + ':' + row['path'])
        check_bytes(data, row)
        manifest = json.loads(data)
        require(len(manifest['files']) == row['entries'], 'manifest count disagreement')
        for item in manifest['files']:
            require(item['path'] not in manifest_paths, 'duplicate manuscript manifest path')
            manifest_paths.add(item['path'])
    current, old = record['current'], record['historical']
    require(len(current) == 52 and len(old) == 4, 'wrong current or historical receipt size')
    rows = current + old
    paths = {row['path'] for row in rows}
    require(len(paths) == len(rows) and {path for path in paths if path.endswith('.pdf')} == manifest_paths,
            'archive coverage or uniqueness disagreement')
    for row in rows:
        check_bytes(git('show', ARCHIVE + ':' + row['path']), row)
    master = args.m53.read_bytes()
    check_bytes(master, record['m53'])
    require(hashlib.sha256(master).hexdigest() == M53_SHA256, 'M53 bytes differ from provider digest')
    if args.build_spec:
        require(hashlib.sha256(args.build_spec.read_bytes()).hexdigest() == record['master_build_spec_sha256'],
                'build specification differs from supplied v1.8 input')
    print('V18_SOURCE_BYTE_CHECK_OK: 52 current PDFs, 4 historical files, M53')


if __name__ == '__main__':
    main()
