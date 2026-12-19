"""Restore only the 61 known release assets from a local ZIP. No network or dependencies."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def destination(name):
    path = ROOT / name
    if not name.startswith('assets/') or not path.resolve().is_relative_to((ROOT / 'assets').resolve()):
        raise ValueError(f'Invalid resource path: {name}')
    return path


def restore(archive=None):
    manifest = json.loads((ROOT / 'assets/manifest.json').read_text(encoding='utf8'))
    missing = []
    for name, expected in manifest.items():
        path = destination(name)
        if not path.exists():
            missing.append(name)
        elif not path.is_file() or sha256(path) != expected:
            raise SystemExit(f'Local resource differs; back it up before replacing: {name}')
    if missing and not archive:
        raise SystemExit(f'{len(missing)} missing resources. Pass the v1.0.0 Source-with-assets or Windows ZIP.')
    if missing:
        with ZipFile(archive) as bundle, TemporaryDirectory(dir=ROOT) as tmp:
            # Read a fixed allowlist. No runtime, source, or profile files are extracted.
            for name in missing:
                item = 'Air-Maestro/' + name
                if item not in bundle.namelist():
                    raise SystemExit(f'Missing {item}. Use an official full release archive.')
                staged = Path(tmp) / name
                staged.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(item) as src, staged.open('xb') as out:
                    shutil.copyfileobj(src, out)
                if sha256(staged) != manifest[name]:
                    raise SystemExit(f'Checksum mismatch: {name}')
            for name in missing:
                path = destination(name)
                path.parent.mkdir(parents=True, exist_ok=True)
                if path.exists():
                    raise SystemExit(f'File appeared while restoring: {name}')
                (Path(tmp) / name).rename(path)
    for folder in ('docs', 'outputs'):
        (ROOT / folder).mkdir(exist_ok=True)
    print(f'OK: {len(manifest)} verified assets, {len(missing)} restored.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', nargs='?', type=Path, help='Full source or portable release ZIP')
    restore(parser.parse_args().archive)
