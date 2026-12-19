#!/usr/bin/env python3
"""Assemble a fresh, disposable same-origin pair without editing either checkout."""
import argparse
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from mount_frontend import relative

ROOT = Path(__file__).resolve().parents[1]
APP_REL = Path('apps/rig_platform/rig_platform')
OVERLAY = Path('compat/rig_preview')
OVERLAY_FILES = ('diagram_entries.py', 'animated_rigs.py', 'preview_glass.py', 'www/rig_platform.py', 'www/rig_platform_animated.py', 'www/rig_platform_entry.py', 'www/rig_platform_operations.py')


def stage(frontend, output, root=ROOT):
    root = Path(root).resolve(strict=True)
    frontend = Path(frontend).resolve(strict=True)
    output = Path(output).resolve()
    if output.exists() or output.is_symlink():
        raise FileExistsError('Destination must not exist; select a fresh staging directory')
    if any(output == p or p in output.parents or output in p.parents for p in (root, frontend)):
        raise ValueError('Stage beside the repositories, never within or above either repo')
    if subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain=v1', '--untracked-files=no']).strip():
        raise ValueError('Backend has uncommitted tracked changes')
    revision = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    archive = subprocess.check_output(['git', '-C', str(root), 'archive', 'HEAD'])
    with tempfile.TemporaryDirectory(prefix='.rig-pair-', dir=output.parent) as temporary:
        work = Path(temporary) / 'pair'
        work.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                path = Path(member.name)
                if path.is_absolute() or '..' in path.parts or not (member.isdir() or member.isreg()):
                    raise ValueError(f'Unexpected Git archive member: {member.name}')
            tar.extractall(work)
        manifest = json.loads((work / 'frontend.lock.json').read_text(encoding='utf-8'))
        app = work / APP_REL
        # Only the throwaway release image changes. Tracked compatibility files
        # in the actual backend checkout remain byte-identical and in Git.
        for relative_path in manifest['files'].values():
            q = app / relative(relative_path)
            if q.exists(): q.unlink()
        subprocess.run([sys.executable, str(work / 'scripts/mount_frontend.py'), str(frontend)], check=True)
        content = work / OVERLAY
        for name in OVERLAY_FILES:
            src, dst = content / name, app / name
            if dst.exists(): raise FileExistsError(f'Unexpected existing backend overlay path: {name}')
            shutil.copyfile(src, dst)
        for name, target in (('hooks.append.py', 'hooks.py'), ('ar.append.csv', 'translations/ar.csv')):
            tip = (content / name).read_text(encoding='utf-8')
            with (app / target).open('a', encoding='utf-8') as target_file:
                target_file.write(tip)
        (work / 'RIG_PAIR.json').write_text(json.dumps({'backend': revision, 'frontend': manifest['revision']}, indent=2) + '\n')
        work.rename(output)
    return revision, manifest['revision']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frontend', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        backend, frontend = stage(args.frontend, args.output)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')
    print(f'Staged backend {backend} and frontend {frontend} at {args.output}')


if __name__ == '__main__': main()
