"""Build a local portable x64 archive from the prepared, pinned runtime only."""
from importlib import metadata
from pathlib import Path
import sys
import zipfile
import tempfile
import subprocess
from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(sys.base_prefix)
SITE = Path(sys.prefix)/'Lib/site-packages'
OUT = ROOT/'dist/Air-Maestro-Windows-x64.zip'


def runtime():
    for name in ('python.exe','pythonw.exe','python3.dll','python312.dll','LICENSE.txt',
                 'vcruntime140.dll','vcruntime140_1.dll'):
        yield BASE/name,Path(name)
    for folder in ('DLLs','Lib'):
        for file in (BASE/folder).rglob('*'):
            rel = file.relative_to(BASE)
            if file.is_file() and not set(rel.parts)&{'__pycache__','site-packages','test','idlelib','ensurepip','venv'}:
                yield file,rel
    deps = [Requirement(line) for line in (ROOT/'requirements.txt').read_text(encoding='utf8').splitlines()
            if '==' in line]
    seen = set()
    while deps:
        dep = deps.pop()
        if dep.marker and not dep.marker.evaluate():
            continue
        dist = metadata.distribution(dep.name)
        if dist.name in seen:
            continue
        seen.add(dist.name)
        deps.extend(Requirement(item) for item in (dist.requires or []))
        for item in dist.files or ():
            if '..' in item.parts or '__pycache__' in item.parts or item.suffix=='.pyc':
                continue
            path = SITE/item
            if path.is_file() and path.resolve().is_relative_to(SITE):
                yield path, Path('Lib/site-packages')/item


def package():
    if sys.version_info[:2]!=(3,12) or not SITE.exists():
        raise RuntimeError('Use the prepared Python 3.12 venv')
    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        seen=set()
        for src,rel in runtime():
            if rel not in seen:
                z.write(src,'Air-Maestro/runtime/'+rel.as_posix())
                seen.add(rel)
        z.writestr('Air-Maestro/runtime/python312._pth','.\nDLLs\nLib\nLib/site-packages\n..\n')
        for folder in ('ma','config','assets','tools','tests','data/synthetic','licenses'):
            for file in (ROOT/folder).rglob('*'):
                # Keep the retired 0.2 cover in the workspace for the earlier build.
                if file == ROOT/'assets/art/evening-pond.png':
                    continue
                if file.is_file() and '__pycache__' not in file.parts and file.suffix!='.pyc':
                    z.write(file,'Air-Maestro/'+file.relative_to(ROOT).as_posix())
        for name in ('run.ps1','Air-Maestro.cmd','Projector.cmd','Demo.cmd','pytest.ini','requirements.txt','CHANGELOG.md','README.md'):
            if (ROOT/name).exists():
                z.write(ROOT/name,'Air-Maestro/'+name)
        for name in ('outputs','docs'):
            z.mkdir(f'Air-Maestro/{name}/')
    print(OUT, OUT.stat().st_size,flush=True)


def verify():
    with tempfile.TemporaryDirectory(dir=OUT.parent) as tmp:
        with zipfile.ZipFile(OUT) as z:
            z.extractall(tmp)
        cwd=Path(tmp)/'Air-Maestro'
        python=cwd/'runtime/python.exe'
        for launcher in ('Air-Maestro.cmd','Demo.cmd','Projector.cmd'):
            subprocess.run([str(cwd/launcher),'--help'],cwd=cwd,check=True,
                           stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,timeout=30)
        print('Three Windows launchers OK',flush=True)
        for args in (['-m','ma','--help'],['-m','pytest','-q'],['tools/check_config.py'],
                     ['tools/ui_check.py'],['tools/release_check.py'],
                     ['-m','ma.audio.backends.probe']):
            subprocess.run([str(python),'-B',*args],cwd=cwd,check=True)
        print('Extracted portable runtime checks passed.')


if __name__=='__main__':
    package()
    if '--verify' in sys.argv:
        verify()
