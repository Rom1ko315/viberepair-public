"""Rough check of the structure of a BIOS dump of any make: region map, how full the regions are, firmware volumes, versions.
Catches only crude damage (a region past the end of the chip, an empty BIOS, broken volume headers, identical halves).
A dump that is whole in structure but does not start the board it will NOT tell from a working one (checked on an A515-57, 2026-12-26):
whether a dump works or not, write down from the words of the person who flashed it.
Only reads the files. Of their contents it prints only the version numbers it finds, never whole strings.

  python -I -X utf8 tools/dump_structure.py dump.bin [more.bin ...]

Exit code 0 - no crude damage seen in any file, 1 - there are remarks.
The script does not advise cutting a file because of its size alone: it may be an incomplete read or glued from two chips
(compare_dumps.py --capacity)."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # with -I the folder of the script is not in the path by itself
from compare_dumps import broken_map, region_label, regions  # noqa: E402  all scripts read the region map in the same way
from lang import t  # noqa: E402

MANUAL = t(__doc__, """Грубая проверка структуры дампа BIOS любой марки: карта регионов, заполненность, тома прошивки, версии.
Ловит только грубые поломки (регион за пределами чипа, пустой BIOS, битые заголовки томов, одинаковые половины).
Дамп, который цел по структуре, но не стартует, она от рабочего НЕ отличит (проверено на A515-57, 2026-12-26):
рабочий дамп или нет, записывать со слов того, кто его прошивал.
Файлы только читает. Из содержимого печатает лишь найденные номера версий, строки целиком не выводит.

  python -I -X utf8 tools/dump_structure.py дамп.bin [ещё.bin ...]

Код выхода 0 - грубых поломок не видно ни в одном файле, 1 - есть замечания.
Обрезать файл по одному его размеру скрипт не советует: он бывает недочитан или склеен из двух чипов (compare_dumps.py --capacity).""")
SIZES = [k << 10 for k in (64, 128, 192, 256, 384)] + [1 << n for n in range(19, 27)]     # EC and ordinary flash chips
VERSION = re.compile(rb"(?<![\w.])(?:V|Ver\.? ?)\d\.\d{2}(?![\w.])|\b[A-Z0-9]{4}ET\d{2}W\b|\b[A-Z0-9]{4}CN\d{2}WW\b")


def volumes(part):
    """Firmware volumes (_FVH at offset 0x28 from the start of a volume): how many have a correct header checksum and how many a wrong one."""
    good = bad = 0
    for m in re.finditer(rb"_FVH", part):
        start = m.start() - 0x28
        if start < 0:
            continue
        header = int.from_bytes(part[start + 0x30:start + 0x32], "little")
        if not 0x48 <= header <= 0x200 or header % 2:
            continue
        checksum = sum(int.from_bytes(part[start + i:start + i + 2], "little") for i in range(0, header, 2)) & 0xFFFF
        if checksum == 0:
            good += 1
        else:
            bad += 1
    return good, bad


def share(part, byte):
    """Percentage of a byte value."""
    return part.count(byte) * 100 // max(len(part), 1)


def check(path):
    """Prints what is in the dump. True - there are remarks."""
    with open(path, "rb") as f:
        data = f.read()
    warnings = []
    size = len(data)
    print("==", path.replace("/", "\\").split("\\")[-1])
    print(t("   size %d bytes (%.2f MB)", "   размер %d байт (%.2f МБ)") % (size, size / 2**20))
    if size not in SIZES:
        warnings.append(t("no chip has this size: an incomplete read, an extra tail or glued from two chips. Do not cut or write it until this is clear",
                          "такого размера у чипа не бывает: недочитан, с хвостом или склеен из двух чипов. Не обрезать и не писать, пока не ясно"))
    if size >= 2 and size % 2 == 0 and data[:size // 2] == data[size // 2:]:
        warnings.append(t("the halves are the same: check the marking and the capacity chosen in the programmer, read again",
                          "половины одинаковые: проверить маркировку и выбранную в программаторе ёмкость, прочитать ещё раз"))
    if share(data, b"\xff") >= 99 or share(data, b"\x00") >= 99:
        warnings.append(t("almost the whole file is FF or 00", "файл почти целиком из FF или 00"))
    regs = regions(data)
    if regs:
        if broken_map(data, regs):
            warnings.append(broken_map(data, regs))
        for name, start, end in regs:
            part = data[start:end + 1]
            label = region_label(name)
            line = "   %-10s 0x%07x-0x%07x" % (label, start, end)
            if start >= size or end >= size:
                warnings.append(t("region %s is declared past the end of the file: the file is incomplete or this is one chip of a pair",
                                  "регион %s объявлен за пределами файла: файл неполный или это один чип из пары") % label)
                print(line + t("  PAST THE END OF THE FILE", "  ЗА ПРЕДЕЛАМИ ФАЙЛА"))
                continue
            print(line + "  FF %3d%%  00 %3d%%" % (share(part, b"\xff"), share(part, b"\x00")))
            if name in ("BIOS", "ME") and (share(part, b"\xff") >= 99 or share(part, b"\x00") >= 99):
                warnings.append(t("region %s is empty (FF or 00)", "регион %s пустой (FF или 00)") % label)
        bios = [data[start:end + 1] for name, start, end in regs if name == "BIOS" and end < size]
        body = bios[0] if bios else b""
    else:
        print(t("   no Intel descriptor: AMD, a chip with BIOS only or the second chip of a pair",
                "   дескриптора Intel нет: AMD, чип только с BIOS или второй чип пары"))
        body = data
    good, bad = volumes(body)
    print(t("   BIOS volumes: %d with a correct header checksum, %d with a wrong one",
            "   тома BIOS: с верной суммой заголовка %d, с неверной %d") % (good, bad))
    if good == 0:
        warnings.append(t("there is not one volume with a correct checksum in the BIOS area", "в области BIOS нет ни одного тома с верной суммой"))
    if bad:
        warnings.append(t("volumes with a wrong header checksum: %d", "томов с неверной суммой заголовка: %d") % bad)
    versions = []
    for m in VERSION.finditer(body):
        v = m.group().decode("ascii", "replace")
        if v not in versions:
            versions.append(v)
    print(t("   versions (from strings in the BIOS):", "   версии (по строкам в BIOS):"),
          ", ".join(versions[:8]) if versions else t("not found", "не найдены"))
    for w in warnings:
        print("   ! " + w)
    print(t("   result:", "   итог:"), t("THERE ARE REMARKS", "ЕСТЬ ЗАМЕЧАНИЯ") if warnings
          else t("no crude damage seen (this does not mean the dump works)", "грубых поломок не видно (это не значит, что дамп рабочий)"))
    return bool(warnings)


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(MANUAL)
        return 0
    if not argv:
        print(MANUAL, flush=True)
        sys.exit(t("needed: dump.bin [more.bin ...]", "нужно: дамп.bin [ещё.bin ...]"))
    missing = [path for path in argv if not os.path.isfile(path)]
    if missing:
        sys.exit(t("no such file: ", "нет такого файла: ") + ", ".join(missing))
    return 1 if any([check(path) for path in argv]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
