"""生成可拷贝的 Windows 发行目录和 ZIP。"""
import os
from pathlib import Path
import py_compile
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
APP_NAME = 'ProblemInspector'
SKIP_PACKAGES = {'test', 'tests', 'site-packages', '__pycache__', 'ensurepip', 'idlelib', 'turtledemo'}


def add_python(destination):
    destination.mkdir()
    base = Path(sys.base_prefix)
    for path in base.glob('*.dll'):
        shutil.copy2(path, destination / path.name)
    shutil.copy2(base / 'python.exe', destination / 'python.exe')
    shutil.copy2(base / 'LICENSE.txt', destination / 'LICENSE.txt')
    for path in (base / 'DLLs').iterdir():
        if path.suffix in ('.dll', '.pyd') and not path.name.startswith(('_test', '_tkinter')):
            shutil.copy2(path, destination / path.name)

    tag = f'python{sys.version_info.major}{sys.version_info.minor}'
    library = base / 'Lib'
    compiled_files = sorted(library.rglob('*.py'))
    with TemporaryDirectory(prefix='inspector-python-') as scratch:
        bytecode = Path(scratch) / 'module.pyc'
        with ZipFile(destination / f'{tag}.zip', 'w', compression=ZIP_DEFLATED, compresslevel=6) as archive:
            for path in compiled_files:
                relative = path.relative_to(library)
                if SKIP_PACKAGES.intersection(relative.parts):
                    continue
                archive.write(path, relative.as_posix())
                py_compile.compile(str(path), cfile=str(bytecode), dfile=relative.as_posix(), doraise=True)
                archive.write(bytecode, relative.with_suffix('.pyc').as_posix())
    (destination / f'{tag}._pth').write_text(f'{tag}.zip\n.\n', encoding='utf-8')
    subprocess.run([str(destination / 'python.exe'), '-X', 'utf8', '-c',
                    'import bisect, collections, fractions, heapq, itertools, math, statistics; print("Python runtime ready")'],
                   check=True, cwd=destination)


def build():
    if os.name != 'nt':
        raise SystemExit('请在 Windows 上构建 EXE')
    with TemporaryDirectory(prefix='inspector-build-') as scratch:
        work = Path(scratch)
        subprocess.run([
            sys.executable, '-m', 'PyInstaller', '--windowed', '--onedir', '--noupx', '--noconfirm',
            '--name', APP_NAME, '--distpath', str(ROOT / 'dist'), '--workpath', str(work / 'work'),
            '--specpath', str(work), '--add-data', f'{ROOT / "problem_inspector" / "judge_limits.py"}:problem_inspector',
            str(ROOT / 'main.py'),
        ], check=True, cwd=ROOT)
    output = ROOT / 'dist' / APP_NAME
    add_python(output / 'Python')
    shutil.copy2(ROOT / 'README.txt', output / 'README.txt')
    shutil.copytree(ROOT / 'examples', output / 'examples')
    package = ROOT / 'dist' / f'{APP_NAME}-Windows.zip'
    with ZipFile(package, 'w', compression=ZIP_DEFLATED, compresslevel=5) as archive:
        for path in sorted(output.rglob('*')):
            if path.is_file():
                archive.write(path, path.relative_to(output.parent).as_posix())
    print(package)


if __name__ == '__main__':
    build()
