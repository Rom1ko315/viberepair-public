"""Checks dumps before anything is written to a chip. Only reads the files and never prints their contents (dumps hold serial numbers and keys):
only addresses and counts.
  python -I -X utf8 tools/compare_dumps.py dump.BIN                describes a dump: size, checksum, regions, tail, is it blank
  python -I -X utf8 tools/compare_dumps.py read1.BIN read2.BIN     two reads of one chip: they must match byte for byte
  python -I -X utf8 tools/compare_dumps.py before.BIN after.BIN --plan 0x916B58+128,0x3000-0x3FFF
                                                                   an edit: only what the plan names may change (address+length or from-to)
  ... --capacity 16     capacity of the chip in MB, from its marking; a dump glued from two chips - 32+16 (each part is checked on its own)
  ... --capacity 16 --pair   this is one chip of two, checked on the board: regions may run into the second one
Exit code 0 - the files match or all differences are inside the plan; 1 - differences outside the plan or without a plan, different sizes,
a suspicious file (even one: two equally blank reads are also 1). An incomplete read of an ordinary size (8 MB from a 16 MB chip) can only be
seen with --capacity: always give it before writing. The script never advises cutting a file because of its size alone.
How to work with an edited dump: the rules for the agent (AGENTS.md), "Dumps and flashing"."""
import bisect
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # with -I the folder of the script is not in the path by itself
from lang import english, t  # noqa: E402

MANUAL = t(__doc__, """Сверка дампов до записи в чип. Файлы только читает, содержимое не печатает (в дампах серийники и ключи): только адреса и счёт.
  python -I -X utf8 tools/compare_dumps.py дамп.BIN                паспорт: размер, сумма, регионы, хвост, не пустой ли
  python -I -X utf8 tools/compare_dumps.py чтение1.BIN чтение2.BIN два чтения одного чипа: должны совпасть байт в байт
  python -I -X utf8 tools/compare_dumps.py до.BIN после.BIN --plan 0x916B58+128,0x3000-0x3FFF
                                                                   правка: меняться может только названное в плане (адрес+длина или от-до)
  ... --capacity 16     ёмкость чипа в МБ с его маркировки; склейка двух чипов - 32+16 (каждая часть проверяется отдельно)
  ... --capacity 16 --pair   это один чип из двух, проверено по плате: регионы могут уходить во второй
Код выхода 0 - файлы совпали или все отличия внутри плана; 1 - отличия вне плана или без плана, разный размер, подозрительный файл
(хотя бы один: два одинаково пустых чтения - тоже 1). Недочитанный файл обычного размера (8 МБ с чипа на 16) виден только с --capacity:
перед записью называть её всегда. По одному размеру обрезать файл скрипт не советует.
Порядок работы с правкой - в правилах агента (AGENTS.md), «Дампы и прошивка».""")
OPTIONS = {'--ёмкость': '--capacity', '--пара': '--pair', '--план': '--plan'}
SIGNATURE = bytes.fromhex('5aa5f00f')                             # Intel flash descriptor, at 0x10
NAMES = ['descriptor', 'BIOS', 'ME', 'GbE', 'PDR', 'DevExp1', 'BIOS2', 'reg.7', 'EC', 'DevExp2', 'IE', '10GbE-A', 'reg.12', '10GbE-B', 'reg.14', 'PTT']
SIZES = [1 << n for n in range(8, 27)] + [192 << 10, 384 << 10]   # EEPROM from 256 bytes, EC 64 ... 384 KB, flash chips up to 64 MB


def regions(data):
    """Region map from the Intel descriptor: [(name, start, end)]. Empty - there is no descriptor (AMD, a part of a chip, an EC).
    The names are the same in every language, for a message pass them through region_label."""
    if data[16:20] != SIGNATURE:
        return []
    base = ((struct.unpack_from('<I', data, 0x14)[0] >> 16) & 0xff) << 4
    found = []
    for i, name in enumerate(NAMES):
        if base + 4 * i + 4 > min(len(data), 0x1000):
            break
        v = struct.unpack_from('<I', data, base + 4 * i)[0]
        start, end = (v & 0x7fff) << 12, ((v >> 16) & 0x7fff) << 12 | 0xfff
        if (i == 0 or v not in (0, 0xffffffff)) and start < end:   # the entry of the descriptor itself is zero: 0-0xfff
            found.append((name, start, end))
    return found


def region_label(name):
    """The name of a region for a message."""
    return t(name, 'дескриптор' if name == 'descriptor' else name.replace('reg.', 'рег.'))


def broken_map(data, regs):
    """What is wrong with the map: the Intel signature is there but the BIOS region is not, or the main regions overlap.
    Empty - all is well or there is no map."""
    if data[16:20] != SIGNATURE:
        return ''
    if not any(name == 'BIOS' for name, _, _ in regs):
        return t('there is an Intel descriptor but no BIOS region in the map: the map is erased or damaged',
                 'дескриптор Intel есть, а региона BIOS в карте нет: карта стёрта или повреждена')
    main_regs = sorted((start, end, name) for name, start, end in regs if name in ('descriptor', 'BIOS', 'ME', 'GbE'))
    hit = next(((region_label(x[2]), region_label(y[2])) for x, y in zip(main_regs, main_regs[1:]) if y[0] <= x[1]), None)
    if not hit:
        return ''
    return t(f'regions {hit[0]} and {hit[1]} overlap in the map', f'в карте регионы {hit[0]} и {hit[1]} налезают друг на друга')


def where(regs, address):
    """The label of the region the address is in."""
    return next((region_label(name) for name, start, end in regs if start <= address <= end), t('outside regions', 'вне регионов') if regs else '')


def describe(path, parts=None, pair=False):
    """Prints the description of a dump. Returns its bytes, the region map and the list of what is suspicious."""
    capacity = sum(parts) if parts else None
    with open(path, 'rb') as f:
        data = f.read()
    size = len(data)
    bad = []
    sha = hashlib.sha256(data).hexdigest()
    print(f'== {os.path.basename(path)}')
    print(t(f'   size {size} bytes ({size / 2**20:.2f} MB), sha256 {sha}', f'   размер {size} байт ({size / 2**20:.2f} МБ), sha256 {sha}'))
    if capacity and size != capacity:
        if size < capacity:
            print(t(f'   ! the size is not the given capacity of {capacity} bytes: {capacity - size} missing, the read is incomplete',
                    f'   ! размер не равен названной ёмкости {capacity} байт: не хватает {capacity - size}, файл недочитан'))
        else:
            print(t(f'   ! the size is not the given capacity of {capacity} bytes: {size - capacity} extra. '
                    'First find out where the tail comes from, and only then make a copy of the size of the chip',
                    f'   ! размер не равен названной ёмкости {capacity} байт: лишних {size - capacity}. '
                    'Сначала выяснить, откуда хвост, и только потом делать копию по ёмкости чипа'))
        bad.append('size is not the capacity')
    elif not capacity and size not in SIZES:
        print(t('   ! no chip has this size: the read is incomplete, has an extra tail or is glued from two chips. Do NOT cut it and do not write it;'
                '\n     read the capacity from the marking and repeat with --capacity 16 (glued: --capacity 32+16)',
                '   ! такого размера у чипа не бывает: файл недочитан, с лишним хвостом или склеен из двух чипов. НЕ обрезать и не писать;'
                '\n     прочитать ёмкость по маркировке и повторить с ключом --capacity 16 (склейка: --capacity 32+16)'))
        bad.append('size is not the capacity')
    core = data[:capacity] if capacity else data
    offset = 0
    for number, part_size in enumerate(parts or [size], 1):
        part = core[offset:offset + part_size]
        offset += part_size
        half = len(part) // 2
        what = t(f'part {number} of the glued dump', f'часть {number} склейки') if parts and len(parts) > 1 else t('the whole file', 'весь файл')
        ones = part.count(0xff) / max(len(part), 1)
        zeros = part.count(0) / max(len(part), 1)
        if ones >= 0.99 or zeros >= 0.99:
            fill = 'FF' if ones > zeros else '00'
            print(t(f'   ! almost {what} is {fill} - the chip is blank or was not read', f'   ! почти {what} из {fill} - чип пустой или не прочитан'))
            bad.append('blank')
        if half and len(part) % 2 == 0 and part[:half] == part[half:]:
            print(t(f'   ! the halves are the same ({what}): check the marking and the capacity chosen in the programmer, read again',
                    f'   ! половины одинаковые ({what}): проверить маркировку и выбранную в программаторе ёмкость, прочитать ещё раз'))
            bad.append('halves are the same')
    regs = regions(data)
    if regs:
        print(t('   regions:', '   регионы:'), '; '.join(f'{region_label(name)} {start:#x}-{end:#x}' for name, start, end in regs))
    else:
        print(t('   regions: no Intel descriptor (AMD, a separate EC or a part of a chip)',
                '   регионы: дескриптора Intel нет (AMD, отдельный EC или часть чипа)'))
    if broken_map(data, regs):
        print('   ! ' + broken_map(data, regs))
        bad.append('region map')
    if regs and max(end for _, _, end in regs) >= len(core):
        if capacity == size and pair and len(parts) == 1:
            print(t('   note: the regions run into the second chip of the pair', '   замечание: регионы уходят во второй чип пары'))
        else:
            print(t('   ! the regions run past the end of the file: the dump is incomplete, from another board, or this is one chip of two '
                    '(check on the board, then --capacity and --pair)',
                    '   ! регионы выходят за размер файла: дамп неполный, чужой или это один чип из двух (проверить по плате, тогда --capacity и --pair)'))
            bad.append('incomplete')
    return data, regs, bad


def parse_plan(text):
    """'0x10+4,0x100-0x1FF' -> sorted [(from, to)], both ends included."""
    ranges = []
    for x in filter(None, (y.strip() for y in text.split(','))):
        if '+' in x:
            start, length = x.split('+')
            start = int(start, 0)
            ranges.append((start, start + int(length, 0) - 1))
        else:
            start, end = x.split('-')
            ranges.append((int(start, 0), int(end, 0)))
    if any(start > end for start, end in ranges):
        sys.exit(t('the plan has an end before its start', 'в плане конец раньше начала'))
    merged = []                                                   # join ranges that overlap or touch: otherwise a correct edit looks outside the plan
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def compare(a, b, plan, regs=()):
    """Differences in the common part: (areas to show [from, to, bytes], bytes in all, bytes outside the plan, areas outside the plan).
    An area never crosses the border of a region: otherwise a byte of BIOS would be counted as ME."""
    borders = sorted({x for _, start, end in regs for x in (start, end + 1)})

    def zone(address):
        return bisect.bisect_right(borders, address)

    areas, areas_outside = [], []
    total = outside = 0
    starts = [p[0] for p in plan or []]
    for offset in range(0, min(len(a), len(b)), 4096):
        x, y = a[offset:offset + 4096], b[offset:offset + 4096]
        if x == y:
            continue
        for i in range(min(len(x), len(y))):
            if x[i] == y[i]:
                continue
            p = offset + i
            total += 1
            if areas and p - areas[-1][1] <= 16 and zone(p) == zone(areas[-1][1]):
                areas[-1][1] = p
                areas[-1][2] += 1
            else:
                areas.append([p, p, 1])
            if plan is not None:
                k = bisect.bisect_right(starts, p) - 1
                if k < 0 or p > plan[k][1]:
                    outside += 1
                    if areas_outside and p - areas_outside[-1][1] <= 16 and zone(p) == zone(areas_outside[-1][1]):
                        areas_outside[-1][1] = p
                    else:
                        areas_outside.append([p, p])
    return areas, total, outside, areas_outside


def main(argv):
    args = english(argv, OPTIONS)
    if '--help' in args or '-h' in args:
        print(MANUAL)
        return 0
    plan = parts = None
    pair = '--pair' in args
    args = [x for x in args if x != '--pair']
    if '--capacity' in args:
        i = args.index('--capacity')
        try:
            parts = [int(float(x) * 2**20) for x in args[i + 1].replace(',', '.').split('+')]
        except (IndexError, ValueError):
            sys.exit(t('--capacity needs megabytes: 16, for two chips glued together 32+16', 'после --capacity нужны мегабайты: 16, для склейки двух чипов 32+16'))
        del args[i:i + 2]
        if any(x <= 0 for x in parts):
            sys.exit(t('the capacity must be above zero, for a glued dump - every part of it', 'ёмкость должна быть больше нуля, у склейки - каждая часть'))
    if '--plan' in args:
        i = args.index('--plan')
        try:
            plan = parse_plan(args[i + 1])
        except (IndexError, ValueError):
            sys.exit(t('--plan needs addresses: 0x916B58+128,0x3000-0x3FFF (start+length or from-to)', 'после --plan нужны адреса: 0x916B58+128,0x3000-0x3FFF (начало+длина или от-до)'))
        del args[i:i + 2]
    if len(args) not in (1, 2) or not all(os.path.isfile(f) for f in args):
        print(MANUAL)
        return 1
    if plan is not None:
        if len(args) != 2:
            sys.exit(t('--plan needs two files: before and after. The plan was NOT checked', 'с ключом --plan нужны два файла: до и после. План НЕ проверен'))
        if not plan:
            sys.exit(t('the plan is empty, nothing to check', 'план пустой, проверять нечего'))
        if plan[0][0] < 0 or plan[-1][1] >= min(os.path.getsize(f) for f in args):
            sys.exit(t(f'the plan runs past the end of the file: {plan[-1][1]:#x}. Check the addresses',
                       f'план выходит за конец файла: {plan[-1][1]:#x}. Проверить адреса'))
    a, regs_a, bad_a = describe(args[0], parts, pair)
    if len(args) == 1:
        return 1 if bad_a else 0
    b, regs_b, bad_b = describe(args[1], parts, pair)
    code = 0
    if bad_a or bad_b:
        code = 1
        print(t('\n! SUSPICIOUS FILE, see the lines with "!" above. Even if the files match, this does not prove that the chip was read correctly. Do not write.',
                '\n! ПОДОЗРИТЕЛЬНЫЙ ФАЙЛ, см. строки с «!» выше. Даже если файлы совпадут, это не доказывает, что чип прочитан верно. Не писать.'))
    if len(a) != len(b):
        print(t(f'\n! DIFFERENT SIZES: {len(a)} and {len(b)} bytes. Comparing the common part.',
                f'\n! РАЗНЫЙ РАЗМЕР: {len(a)} и {len(b)} байт. Сравниваю общую часть.'))
        code = 1
    if regs_a != regs_b:
        print(t('! the region maps differ: the regions moved when the file was built, or the dumps are from different boards',
                '! карта регионов разная: сдвиг регионов при сборке или дампы от разных плат'))
        code = 1
    areas, total, outside, areas_outside = compare(a, b, plan, regs_a)
    if not total:
        print(t('\nThe common part matches byte for byte.', '\nОбщая часть совпадает байт в байт.')
              + ('' if not code else t(' But there are remarks with "!" above: this does not mean all is well.',
                                       ' Но выше есть замечания с «!»: это не «всё хорошо».')))
        if plan:
            print(t('! the plan had changes but the files are the same: the edit was not made', '! в плане были изменения, а файлы одинаковые: правка не внесена'))
            code = 1
        return code
    print(t(f'\nBytes that differ: {total}, areas: {len(areas)}', f'\nОтличается байт: {total}, участков: {len(areas)}'))
    by_region = {}
    for start, _, count in areas:
        name = where(regs_a, start)
        by_region[name] = by_region.get(name, 0) + count
    if regs_a:
        print(t('   by region: ', '   по регионам: ') + '; '.join(f'{name} {count}' for name, count in by_region.items()))
    for start, end, count in areas[:40]:
        length = end - start + 1
        print(f'   {start:#010x}-{end:#010x}  ' + t(f'length {length}, changed {count}', f'длина {length}, изменено {count}') + f'  {where(regs_a, start)}')
    if len(areas) > 40:
        print(t(f'   ... and more areas: {len(areas) - 40}', f'   ... и ещё участков: {len(areas) - 40}'))
    if plan is None:
        print(t('\nNo plan. For two reads of one chip any difference means a bad contact: read again, do not write.'
                '\nFor an edit give --plan: then I will check that only what was intended has changed.',
                '\nПлана нет. Для двух чтений одного чипа любое отличие значит плохой контакт: прочитать ещё раз, не писать.'
                '\nДля правки указать --plan: тогда проверю, что изменилось только задуманное.'))
        return 1
    same = [f'{start:#x}-{end:#x}' for start, end in plan if a[start:end + 1] == b[start:end + 1]]
    if same:
        print(t('   note: in the plan but not changed: ', '   замечание: в плане, но не изменилось: ') + ', '.join(same))
    if outside:
        print(t(f'\n! Bytes changed OUTSIDE THE PLAN: {outside}. Areas:', f'\n! ВНЕ ПЛАНА изменено байт: {outside}. Участки:'))
        for start, end in areas_outside[:40]:
            print(f'   {start:#010x}-{end:#010x}  {where(regs_a, start)}')
        print(t('Stop: no editing and no writing until every extra byte is explained.', 'Стоп: править и писать нельзя, пока каждый лишний байт не объяснён.'))
        return 1
    print(t('\nAll differences are inside the plan.', '\nВсе отличия внутри плана.')
          + (t(' But there are remarks with "!" above.', ' Но выше есть замечания с «!».') if code else ''))
    return code


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
