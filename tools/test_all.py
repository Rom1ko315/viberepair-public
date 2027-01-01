"""Runs every check of the tools, several at a time, and looks for Russian where it should not be.
  python -I -X utf8 tools/test_all.py          the last line must say: failed 0
The language of the messages is taken from VIBEREPAIR_LANG, like everywhere."""
import glob
import io
import os
import re
import subprocess
import sys
import tokenize
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CYRILLIC = re.compile('[а-яё]', re.I)
RUNS = [['circuit_faults.py', 'test'], ['test_point_on_photo.py'], ['test_record_and_cutout.py'], ['test_dumps.py']]
HELP = ['analyser.py', 'board.py', 'board_file.py', 'circuit_faults.py', 'compare_dumps.py', 'cutout.py', 'dump_structure.py', 'point_on_photo.py', 'record.py']


def run(args, **env):
    return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', os.path.join(HERE, args[0]), *args[1:]],
                          capture_output=True, encoding='utf-8', errors='replace', timeout=300, env={**os.environ, **env})


def main():
    bad = 0
    with ThreadPoolExecutor(4) as ex:
        for args, r in zip(RUNS, ex.map(run, RUNS)):
            last = (r.stdout.strip().splitlines() or ['no output'])[-1]
            print(('ok      ' if r.returncode == 0 else 'FAILED  ') + ' '.join(args) + ': ' + last)
            if r.returncode:
                bad += 1
                print((r.stdout + r.stderr)[-4000:])
        # the manual of every script in English: no Russian, no crash
        for name, r in zip(HELP, ex.map(lambda n: run([n, '--help'], VIBEREPAIR_LANG='en'), HELP)):
            text = r.stdout + r.stderr
            if 'Traceback' in text or not text.strip() or CYRILLIC.search(text):
                bad += 1
                print(f'FAILED  {name} --help\n{text[-1500:]}')
    for f in sorted(glob.glob(HERE + '/*.py')):                            # names inside the code are in English
        s = open(f, encoding='utf-8').read()
        names = sorted({x.string for x in tokenize.generate_tokens(io.StringIO(s).readline) if x.type == tokenize.NAME and CYRILLIC.search(x.string)})
        if names:
            bad += 1
            print(f'FAILED  {os.path.basename(f)}: Russian names in the code: {", ".join(names[:8])}')
    print(f'failed {bad}')
    return 1 if bad else 0


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    sys.exit(main())
