"""Checks of compare_dumps.py, dump_structure.py and of the part of analyser.py that works without the device.
  python -I -X utf8 tools/test_dumps.py          the last line must say: failed 0
The dumps are made here, in a temporary folder, from random bytes: an Intel descriptor with a region map, tiny firmware volumes, damaged copies.
No real dump is needed and the analyser is never opened. The checks catch a broken script; they do not prove that a real dump works."""
import contextlib
import io
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import types
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)     # with -I the folder of the script is not in the path by itself
import analyser  # noqa: E402
from lang import LANG, english, t  # noqa: E402

MB = 1 << 20
CYRILLIC = re.compile('[а-яё]', re.I)
RUSSIAN_OPTIONS = {'--capacity': '--ёмкость', '--pair': '--пара', '--plan': '--план'}
ME, GBE, BIOS = (0x3000, 0x7ffff), (0x1000, 0x2fff), (0x80000, 0xfffff)
checks = failed = 0


def expect(what, ok, details=''):
    global checks, failed
    checks += 1
    if not ok:
        failed += 1
        print(t('FAILED  ', 'НЕ ТАК  ') + what + ('\n' + details if details else ''))


# ---------- practice dumps

def volume(good=True):
    """The smallest firmware volume: only a header, with a correct checksum or a wrong one."""
    header = bytearray(0x48)
    header[0x28:0x2c] = b'_FVH'
    struct.pack_into('<H', header, 0x30, len(header))
    rest = sum(struct.unpack('<36H', header)) & 0xffff
    struct.pack_into('<H', header, 0x32, (-rest) & 0xffff if good else 0x1234)
    return header


def image(regs, volumes=(True, True), blank=None):
    """A 1 MB chip with an Intel descriptor. regs: {number in the map: (start, end)}, 1 is BIOS, 2 is ME, 3 is GbE."""
    data = bytearray(random.Random(1).randbytes(MB))
    data[:0x1000] = b'\xff' * 0x1000
    data[16:20] = bytes.fromhex('5aa5f00f')
    struct.pack_into('<I', data, 0x14, 0x04 << 16)               # the map starts at 0x40
    struct.pack_into('<I', data, 0x40, 0)
    for number, (start, end) in regs.items():
        struct.pack_into('<I', data, 0x40 + 4 * number, start >> 12 | end >> 12 << 16)
    if blank:
        start, end = regs[blank]
        data[start:end + 1] = b'\xff' * (end + 1 - start)
    elif 1 in regs:
        start = regs[1][0]
        for k, good in enumerate(volumes):
            data[start + 0x2000 * k:start + 0x2000 * k + 0x48] = volume(good)
        data[start + 0x10000:start + 0x10007] = b' V1.07 '
    return data


def changed(data, *addresses):
    data = bytearray(data)
    for address in addresses:
        data[address] ^= 1
    return data


def make_files(folder):
    good = image({1: BIOS, 2: ME, 3: GBE})
    amd = bytearray(random.Random(2).randbytes(MB))
    amd[0x1000:0x1048] = volume()
    edit = changed(good, *range(0x90000, 0x90080))
    files = {
        'good': good, 'same': good, 'amd': amd, 'edit': edit, 'edit_extra': changed(edit, 0x4000, 0xA0000), 'two_bytes': changed(good, 0x3456, 0x90000),
        'border': changed(good, 0x7ffff, 0x80000), 'many': changed(good, *range(0x90000, 0x90000 + 60 * 0x100, 0x100)),
        'cut': good[:700000], 'tail': good + b'\xff' * 777, 'half': good[:MB // 2], 'halves': good[:MB // 2] * 2,
        'glued': good + amd[:MB // 2], 'glued_blank': good + b'\xff' * (MB // 2), 'ones': b'\xff' * MB, 'zeros': bytes(MB), 'empty': b'',
        'ec': random.Random(3).randbytes(128 << 10), 'no_bios': image({2: ME, 3: GBE}), 'overlap': image({1: BIOS, 2: (0x3000, 0x8ffff)}),
        'over_descriptor': image({1: BIOS, 2: (0, 0x7ffff)}), 'beyond': image({1: (0x80000, 0x1fffff), 2: ME}),
        'blank_bios': image({1: BIOS, 2: ME}, blank=1), 'blank_me': image({1: BIOS, 2: ME}, blank=2), 'bad_volume': image({1: BIOS, 2: ME}, volumes=(True, False)),
    }
    for name, data in files.items():
        with open(os.path.join(folder, name + '.bin'), 'wb') as f:
            f.write(data)


# ---------- cases: script, arguments, exit code, what the output must have, what it must not have

OVERLAP = t('overlap', 'налезают')
HALVES = t('halves are the same', 'половины одинаковые')
BLANK = t('the chip is blank', 'чип пустой')
NO_SUCH_SIZE = t('no chip has this size', 'такого размера у чипа не бывает')
PAST_END = t('run past the end', 'выходят за размер')
SUSPICIOUS = t('SUSPICIOUS FILE', 'ПОДОЗРИТЕЛЬНЫЙ ФАЙЛ')
MATCH = t('matches byte for byte', 'совпадает байт в байт')
NO_PLAN = t('No plan.', 'Плана нет.')
INSIDE = t('All differences are inside the plan.', 'Все отличия внутри плана.')
OUTSIDE = t('OUTSIDE THE PLAN: ', 'ВНЕ ПЛАНА изменено байт: ')
DIFFER = t('Bytes that differ: {}, areas: {}', 'Отличается байт: {}, участков: {}').format
COMPARE, STRUCTURE = 'compare_dumps.py', 'dump_structure.py'
CASES = [
    # one file
    (COMPARE, 'good', 0, ['BIOS 0x80000-0xfffff', 'ME 0x3000-0x7ffff', 'GbE 0x1000-0x2fff', t('descriptor', 'дескриптор') + ' 0x0-0xfff'], ['!']),
    (COMPARE, 'amd', 0, [t('no Intel descriptor', 'дескриптора Intel нет')], ['!']),
    (COMPARE, 'ec', 0, [], ['!']),
    (COMPARE, 'cut', 1, [NO_SUCH_SIZE, PAST_END], []),
    (COMPARE, 'tail', 1, [NO_SUCH_SIZE], [PAST_END]),
    (COMPARE, 'empty', 1, [NO_SUCH_SIZE], []),
    (COMPARE, 'half', 1, [PAST_END], [NO_SUCH_SIZE]),
    (COMPARE, 'ones', 1, [BLANK, 'FF', HALVES], []),
    (COMPARE, 'zeros', 1, [BLANK, '00', HALVES], []),
    (COMPARE, 'halves', 1, [HALVES], [BLANK]),
    (COMPARE, 'no_bios', 1, [t('no BIOS region', 'региона BIOS в карте нет')], [OVERLAP]),
    (COMPARE, 'overlap', 1, [OVERLAP], []),
    (COMPARE, 'over_descriptor', 1, [OVERLAP], []),
    (COMPARE, 'good --capacity 1', 0, [], ['!']),
    (COMPARE, 'good --capacity 2', 1, [t('1048576 missing', 'не хватает 1048576'), t('incomplete', 'недочитан')], []),
    (COMPARE, 'tail --capacity 1', 1, ['777'], [NO_SUCH_SIZE]),
    (COMPARE, 'glued', 1, [NO_SUCH_SIZE], []),
    (COMPARE, 'glued --capacity 1+0.5', 0, [], ['!']),
    (COMPARE, 'glued --capacity 1+0,5', 0, [], ['!']),
    (COMPARE, 'glued_blank --capacity 1+0.5', 1, [t('part 2', 'часть 2'), BLANK], [t('part 1', 'часть 1')]),
    (COMPARE, 'good --capacity 0', 1, [t('above zero', 'больше нуля')], []),
    (COMPARE, 'beyond --capacity 1', 1, [PAST_END], []),
    (COMPARE, 'beyond --pair', 1, [PAST_END], []),
    (COMPARE, 'beyond --capacity 1 --pair', 0, [t('second chip', 'второй чип')], ['!']),
    # two reads
    (COMPARE, 'good same', 0, [MATCH], ['!']),
    (COMPARE, 'good two_bytes', 1, [DIFFER(2, 2), 'ME 1; BIOS 1', NO_PLAN], [SUSPICIOUS]),
    (COMPARE, 'ones ones', 1, [SUSPICIOUS, MATCH], []),
    (COMPARE, 'good tail', 1, [t('DIFFERENT SIZES', 'РАЗНЫЙ РАЗМЕР'), SUSPICIOUS, MATCH], []),
    (COMPARE, 'tail good', 1, [t('DIFFERENT SIZES', 'РАЗНЫЙ РАЗМЕР'), MATCH], []),
    (COMPARE, 'good cut', 1, [t('DIFFERENT SIZES', 'РАЗНЫЙ РАЗМЕР'), MATCH], []),
    (COMPARE, 'good overlap', 1, [t('the region maps differ', 'карта регионов разная')], []),
    (COMPARE, 'good many', 1, [DIFFER(60, 60), t('more areas: 20', 'ещё участков: 20')], []),
    (COMPARE, 'good border', 1, [DIFFER(2, 2), 'ME 1; BIOS 1'], []),
    # an edit and its plan
    (COMPARE, 'good edit --plan 0x90000+128', 0, [DIFFER(128, 1), INSIDE], ['!']),
    (COMPARE, 'good edit --plan 0x90000-0x9003F,0x90040+64', 0, [INSIDE], []),
    (COMPARE, 'good edit --plan 0x90000+64', 1, [OUTSIDE + '64'], [INSIDE]),
    (COMPARE, 'good edit_extra --plan 0x90000+128', 1, [OUTSIDE + '2', '0x00004000', '0x000a0000'], [INSIDE]),
    (COMPARE, 'good edit --plan 0x90000+128,0x1000+4', 0, [INSIDE, '0x1000-0x1003'], []),
    (COMPARE, 'good border --plan 0x7ffff+1', 1, [OUTSIDE + '1'], []),
    (COMPARE, 'good same --plan 0x10+4', 1, [t('the edit was not made', 'правка не внесена')], []),
    (COMPARE, 'good edit --plan 0x100000+1', 1, [t('past the end of the file', 'за конец файла')], []),
    (COMPARE, 'good edit --plan 0x20-0x10', 1, [t('an end before its start', 'конец раньше начала')], []),
    (COMPARE, 'good edit --plan ,', 1, [t('the plan is empty', 'план пустой')], []),
    (COMPARE, 'good --plan 0x10+1', 1, [t('The plan was NOT checked', 'План НЕ проверен')], []),
    (COMPARE, '', 1, ['--capacity', '--plan'], ['Traceback']),
    (COMPARE, '--help', 0, ['--capacity', '--plan'], ['Traceback']),
    # structure
    (STRUCTURE, 'good', 0, ['V1.07', t('BIOS volumes: 2 with a correct header checksum, 0', 'с верной суммой заголовка 2, с неверной 0')], ['!']),
    (STRUCTURE, 'amd', 0, [t('no Intel descriptor', 'дескриптора Intel нет'), t('not found', 'не найдены')], ['!']),
    (STRUCTURE, 'good amd', 0, ['good.bin', 'amd.bin'], ['!']),
    (STRUCTURE, 'good cut', 1, [t('no crude damage', 'грубых поломок не видно'), NO_SUCH_SIZE], []),
    (STRUCTURE, 'bad_volume', 1, [t('wrong header checksum: 1', 'неверной суммой заголовка: 1')], []),
    (STRUCTURE, 'ec', 1, [t('not one volume', 'нет ни одного тома')], []),
    (STRUCTURE, 'blank_bios', 1, [t('region BIOS is empty', 'регион BIOS пустой')], [t('region ME is empty', 'регион ME пустой')]),
    (STRUCTURE, 'blank_me', 1, [t('region ME is empty', 'регион ME пустой')], [t('region BIOS is empty', 'регион BIOS пустой')]),
    (STRUCTURE, 'beyond', 1, [t('PAST THE END', 'ЗА ПРЕДЕЛАМИ'), t('region BIOS is declared', 'регион BIOS объявлен')], []),
    (STRUCTURE, 'overlap', 1, [OVERLAP], []),
    (STRUCTURE, 'halves', 1, [HALVES], []),
    (STRUCTURE, 'ones', 1, [t('the whole file is FF or 00', 'файл почти целиком из FF или 00')], []),
    (STRUCTURE, 'empty', 1, [NO_SUCH_SIZE], []),
    (STRUCTURE, '', 1, ['dump_structure.py'], ['Traceback']),
    (STRUCTURE, '--help', 0, ['dump_structure.py'], ['Traceback']),
]


def run_script(folder, script, args):
    """Exit code and everything printed."""
    words = args.split()
    words = [w + '.bin' if os.path.isfile(os.path.join(folder, w + '.bin')) else w for w in words]
    r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', os.path.join(HERE, script), *words], cwd=folder, capture_output=True,
                       encoding='utf-8', errors='replace', timeout=60, env={**os.environ, 'VIBEREPAIR_LANG': LANG})
    return r.returncode, r.stdout + r.stderr


def check_scripts(folder):
    make_files(folder)
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda c: run_script(folder, c[0], c[1]), CASES))
        for (script, args, code, has, has_not), (got, text) in zip(CASES, results):
            missing = [x for x in has if x not in text]
            extra = [x for x in has_not if x in text]
            expect(f'{script} {args}', got == code and not missing and not extra,
                   t(f'exit code {got}, {code} expected; missing: {missing}; extra: {extra}', f'код {got}, ждали {code}; нет: {missing}; лишнее: {extra}') + '\n' + text)
            if LANG == 'en':
                expect(f'{script} {args}: no Russian', not CYRILLIC.search(text), text)
        # the former Russian options give the same answer
        again = [(script, args, result) for (script, args, *_), result in zip(CASES, results) if script == COMPARE and ' --' in args]
        former = [' '.join(RUSSIAN_OPTIONS.get(w, w) for w in args.split()) for _, args, _ in again]
        for args, (_, _, result), got in zip(former, again, pool.map(lambda a: run_script(folder, COMPARE, a), former)):
            expect(f'{COMPARE} {args}', got == result, got[1])


# ---------- analyser, without the device

def record(path, args, blocks):
    """main of the analyser with made-up blocks instead of the device and a made-up clock: what it printed and the file."""
    now = iter(range(10 ** 6))
    saved = {name: getattr(analyser, name) for name in ('open_device', 'close_device', 'stream', 'time')}
    analyser.open_device = lambda: (None, None)
    analyser.close_device = lambda handle, usb: None
    analyser.stream = lambda usb, mhz: iter(blocks)
    analyser.time = types.SimpleNamespace(perf_counter=lambda: next(now) * 0.03)
    printed = io.StringIO()
    try:
        with contextlib.redirect_stdout(printed):
            analyser.main([path, *args])
    finally:
        for name, value in saved.items():
            setattr(analyser, name, value)
    if not os.path.exists(path):
        return printed.getvalue(), None
    with open(path, 'rb') as f:
        return printed.getvalue(), f.read()


def refused(action):
    """Did it stop with a message or a code that is not zero."""
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            action()
    except SystemExit as e:
        return e.code not in (None, 0)
    return False


def check_analyser(folder):
    def parse(text):
        """The options as the script understands them, None - refused."""
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return vars(analyser.make_parser().parse_args(english(text.split(), analyser.OPTIONS)))
        except SystemExit:
            return None

    expect('analyser: defaults', parse('x.bin') == dict(file='x.bin', mhz=2, seconds=40, wait=0, patience=900))
    wanted = dict(file='x.bin', mhz=4, seconds=1.5, wait=12, patience=30)
    expect('analyser: English options', parse('x.bin --mhz 4 --seconds 1.5 --wait 0x0C --patience 30') == wanted)
    expect('analyser: Russian options', parse('x.bin --мгц 4 --секунд 1.5 --ждать=0x0C --терпеть 30') == wanted)
    expect('analyser: unknown option', parse('x.bin --nothing 1') is None)
    expect('analyser: not a number', parse('x.bin --mhz fast') is None)
    expect('analyser: no file', parse('--mhz 2') is None)
    expect('analyser: speed divider', [analyser.speed_divider(x) for x in (24, 16, 2, 1, 0.1875)] == [1, 2, 23, 47, 255])
    for mhz in (48, 5, 0.1):
        expect(f'analyser: speed {mhz}', refused(lambda: analyser.speed_divider(mhz)))

    for args, code in (('', 2), ('--help', 0)):
        got, text = run_script(folder, 'analyser.py', args)
        expect(f'analyser.py {args}', got == code and '--patience' in text and 'sigrok-cli' in text and 'Traceback' not in text, text)
        expect(f'analyser.py {args}: language', bool(CYRILLIC.search(text)) == (LANG == 'ru'), text)

    size = analyser.BLOCK
    low, high, other = bytes(size), b'\x04' * size, b'\xf3' * size         # at 2 MHz a second is 30.5 blocks, two seconds are 61
    _, data = record(os.path.join(folder, 'a1'), ['--seconds', '1'], [other] * 99)
    expect('analyser: records a second', data == other * 31, str(len(data) / size))
    text, data = record(os.path.join(folder, 'a2'), ['--seconds', '1', '--wait', '0x0C'], [high] * 5 + [low] * 100 + [high] * 99)
    expect('analyser: two seconds before the rise are kept', data == low * 61 + high * 31, text)
    text, data = record(os.path.join(folder, 'a3'), ['--seconds', '1', '--wait', '0x0C'], ([low] * 20 + [high]) * 3 + [low] * 31 + [high] * 99)
    expect('analyser: short silence does not count', data.endswith(low * 31 + high * 31) and len(data) == 92 * size, text)
    text, data = record(os.path.join(folder, 'a4'), ['--wait', '0x0C', '--patience', '3'], [other] * 999)
    expect('analyser: gives up, leaves no file and does not say "done"', data is None and t('giving up', 'не дождался') in text and t('done', 'готово') not in text, text)
    expect('analyser: an existing file is not touched', refused(lambda: record(os.path.join(folder, 'a1'), [], [other])))
    expect('analyser: a wrong speed leaves no file', refused(lambda: record(os.path.join(folder, 'a5'), ['--mhz', '7'], [other])) and not os.path.exists(os.path.join(folder, 'a5')))


def main():
    with tempfile.TemporaryDirectory() as folder:
        check_scripts(folder)
        check_analyser(folder)
    print(t(f'checks {checks}, failed {failed}', f'проверок {checks}, ошибок {failed}'))
    return 1 if failed else 0


if __name__ == '__main__':
    for output in (sys.stdout, sys.stderr):
        output.reconfigure(encoding='utf-8')
    sys.exit(main())
