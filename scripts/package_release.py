"""Build clean source and static-site ZIP files using an explicit allowlist."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
for script in ('build.py', 'check_project.py'):
    subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'scripts' / script)], cwd=ROOT, check=True)
version = (ROOT / 'VERSION').read_text().strip()
out = ROOT / 'releases'
out.mkdir(exist_ok=True)
names = ['README.md', 'CHANGELOG.md', 'NOTICE.md', 'VERSION', 'requirements.txt', 'requirements-dev.txt', '.gitignore', '.gitattributes', '.nojekyll', 'index.html', '开始学习.cmd']
sources = [ROOT / name for name in names]
for directory in ('.github', 'src', 'scripts', 'tests', 'data', 'content', 'docs'):
    sources.extend(p for p in (ROOT / directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in {'.pyc', '.pyo'})
manifest = {'version': version, 'packages': []}
for kind, base, files in [('source', ROOT, sources), ('site', ROOT / 'dist', list((ROOT / 'dist').iterdir()))]:
    target = out / f'shenlun-study-v{version}-{kind}.zip'
    entries = []
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            assert not path.is_symlink(), path
            name = path.relative_to(base).as_posix()
            assert not set(Path(name).parts) & {'.local', 'archive', 'releases', '申论学习工具', '__pycache__'}
            archive.write(path, name)
            entries.append(name)
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(set(archive.namelist()))
    manifest['packages'].append({'file': target.name, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'entries': entries})
    print(f'{target.name}: {len(entries)} files, {target.stat().st_size:,} bytes')
(out / f'v{version}-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
