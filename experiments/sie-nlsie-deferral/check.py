"""Verify the two-agent study and its archive without changing saved answers."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
STUDY = HERE / 'study'


def main():
    paths = {p.relative_to(STUDY).as_posix(): p for p in STUDY.rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    checksums = {}
    for line in (STUDY / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ', 1)
        assert name not in checksums
        checksums[name] = digest
    assert set(paths) == set(checksums) | {'SHA256SUMS.txt'}
    with ZipFile(HERE / 'SIE-NL-SIE-AD.zip') as bundle, TemporaryDirectory() as temp:
        assert sorted(bundle.namelist()) == sorted('study/' + n for n in paths)
        work = Path(temp)
        for name, source in paths.items():
            data = source.read_bytes()
            if name in checksums:
                assert sha256(data).hexdigest() == checksums[name], name
            assert bundle.read('study/' + name) == data, name
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        output = subprocess.check_output([sys.executable, '-I', '-B', '-X', 'utf8', 'verify.py'],
                                         cwd=work, text=True, encoding='utf-8')
        assert output == (STUDY / 'expected.txt').read_text(encoding='utf-8')
        subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', 'report.py'], cwd=work, check=True)
        report = 'SIE-NL-SIE-AD.html'
        assert (work / report).read_bytes() == paths[report].read_bytes()
    print(output, end='')
    print(f'{len(paths)} published files match the ZIP. HTML regenerated.')


if __name__ == '__main__':
    main()
