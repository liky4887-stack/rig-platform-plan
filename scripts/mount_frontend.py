#!/usr/bin/env python3
"""Install the pinned Rig frontend into a separate prepared backend checkout.

The native Frappe route hooks and assets path stay the same. Only explicitly
pinned regular frontend files may be mounted. Never run on the old live tree.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'apps/rig_platform/rig_platform'
LOCK = ROOT / 'frontend.lock.json'


def git(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args], text=True).strip()


def relative(path):
    p = PurePosixPath(path)
    if p.is_absolute() or '..' in p.parts or not re.fullmatch(r'[A-Za-z0-9_.\-/]+', path):
        raise ValueError(f'Invalid manifest path: {path}')
    return p


def install(frontend, check=False):
    frontend = Path(frontend).resolve(strict=True)
    if frontend == ROOT or ROOT in frontend.parents or frontend in ROOT.parents:
        raise ValueError('Frontend must be a separate checkout outside this backend tree')
    lock = json.loads(LOCK.read_text(encoding='utf-8'))
    if not re.fullmatch(r'[0-9a-f]{40}', lock['revision']):
        raise ValueError('Frontend lock must pin a full commit SHA')
    if Path(git(frontend, 'rev-parse', '--show-toplevel')).resolve() != frontend:
        raise ValueError('Frontend argument must be the root of its checkout')
    if git(frontend, 'rev-parse', 'HEAD') != lock['revision']:
        raise ValueError('Frontend checkout does not match frontend.lock.json')
    if git(frontend, 'status', '--porcelain=v1', '--untracked-files=no'):
        raise ValueError('Frontend has uncommitted tracked changes')
    tree = {i.split('\t', 1)[1]: i.split(' ', 1)[0] for i in git(frontend, 'ls-tree', '-r', 'HEAD').splitlines()}
    pairs = []
    for inp, out in lock['files'].items():
        s, d = frontend / relative(inp), APP / relative(out)
        if not (re.fullmatch(r'public/(?:css|fonts|images|js)/[^/]+', inp) and inp == out
                or re.fullmatch(r'templates/rig-platform(?:-animated|-entry|-operations)?\.html', inp) and out == 'www/' + s.name):
            raise ValueError(f'Invalid frontend asset mapping: {inp} to {out}')
        if tree.get(inp) != '100644' or not s.is_file() or s.resolve(strict=True) != s:
            raise ValueError(f'Missing or non-regular tracked frontend asset: {inp}')
        if d.parent.resolve() != d.parent:
            raise ValueError(f'Backend install directory redirects outside its declared path: {out}')
        if d.is_symlink() and d.resolve() == s:
            continue
        if d.exists() or d.is_symlink():
            raise FileExistsError(f'Refusing to replace existing backend file: {out}')
        pairs.append((s, d))
    if check and pairs:
        raise ValueError(f'{len(pairs)} frontend files are not mounted')
    created = []
    try:
        for s, d in pairs:
            d.parent.mkdir(parents=True, exist_ok=True)
            d.symlink_to(s)
            created.append(d)
    except BaseException:
        for d in reversed(created):
            d.unlink()
        raise
    return len(lock['files']), len(created), lock['revision']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frontend', type=Path, help='Path to separate frontend checkout at the pinned revision')
    parser.add_argument('--check', action='store_true', help='Check mounts without creating files')
    args = parser.parse_args()
    try:
        total, created, rev = install(args.frontend, args.check)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')
    print(f'{total} frontend paths verified at {rev}; {created} new mounts')


if __name__ == '__main__':
    main()
