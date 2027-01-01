# Грубая проверка структуры дампа BIOS любой марки: карта регионов, заполненность, тома прошивки, версии.
# Ловит только грубые поломки (регион за пределами чипа, пустой BIOS, битые заголовки томов, одинаковые половины).
# Дамп, который цел по структуре, но не стартует, она от рабочего НЕ отличит (проверено на A515-57, 2026-12-26):
# рабочий дамп или нет, записывать со слов того, кто его прошивал.
# Файлы только читает. Из содержимого печатает лишь найденные номера версий, строки целиком не выводит.
#
#   python -I -X utf8 инструменты\дамп_структура.py дамп.bin [ещё.bin ...]
# Обрезать файл по одному его размеру скрипт не советует: он бывает недочитан или склеен из двух чипов (сверка_дампов.py --ёмкость).
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # с ключом -I папка скрипта сама в путь не попадает
from сверка_дампов import broken_map, regions  # noqa: E402  карту регионов все скрипты читают одинаково

SIZES = [k << 10 for k in (64, 128, 192, 256, 384)] + [1 << n for n in range(19, 27)]     # EC и обычные флешки
VER = re.compile(rb"(?<![\w.])(?:V|Ver\.? ?)\d\.\d{2}(?![\w.])|\b[A-Z0-9]{4}ET\d{2}W\b|\b[A-Z0-9]{4}CN\d{2}WW\b")


def volumes(part):
    """Тома прошивки (_FVH по смещению 0x28 от начала тома): сколько с верной суммой заголовка и сколько с неверной."""
    good = bad = 0
    for m in re.finditer(rb"_FVH", part):
        start = m.start() - 0x28
        if start < 0:
            continue
        hlen = int.from_bytes(part[start + 0x30:start + 0x32], "little")
        if not 0x48 <= hlen <= 0x200 or hlen % 2:
            continue
        s = sum(int.from_bytes(part[start + i:start + i + 2], "little") for i in range(0, hlen, 2)) & 0xFFFF
        if s == 0:
            good += 1
        else:
            bad += 1
    return good, bad


def share(part, byte):
    return part.count(byte) * 100 // max(len(part), 1)


def check(path):
    d = open(path, "rb").read()
    warn = []
    size = len(d)
    print("==", path.replace("/", "\\").split("\\")[-1])
    print("   размер %d байт (%.2f МБ)" % (size, size / 2**20))
    if size not in SIZES:
        warn.append("такого размера у чипа не бывает: недочитан, с хвостом или склеен из двух чипов. Не обрезать и не писать, пока не ясно")
    if size >= 2 and size % 2 == 0 and d[:size // 2] == d[size // 2:]:
        warn.append("половины одинаковые: проверить маркировку и выбранную в программаторе ёмкость, прочитать ещё раз")
    if share(d, b"\xff") >= 99 or share(d, b"\x00") >= 99:
        warn.append("файл почти целиком из FF или 00")
    regs = regions(d)
    if regs:
        if broken_map(d, regs):
            warn.append(broken_map(d, regs))
        for name, a, b in regs:
            part = d[a:b + 1]
            line = "   %-10s 0x%07x-0x%07x" % (name, a, b)
            if a >= size or b >= size:
                warn.append("регион %s объявлен за пределами файла: файл неполный или это один чип из пары" % name)
                print(line + "  ЗА ПРЕДЕЛАМИ ФАЙЛА")
                continue
            print(line + "  FF %3d%%  00 %3d%%" % (share(part, b"\xff"), share(part, b"\x00")))
            if name in ("BIOS", "ME") and (share(part, b"\xff") >= 99 or share(part, b"\x00") >= 99):
                warn.append("регион %s пустой (FF или 00)" % name)
        bios = [d[a:b + 1] for name, a, b in regs if name == "BIOS" and b < size]
        body = bios[0] if bios else b""
    else:
        print("   дескриптора Intel нет: AMD, чип только с BIOS или второй чип пары")
        body = d
    good, bad = volumes(body)
    print("   тома BIOS: с верной суммой заголовка %d, с неверной %d" % (good, bad))
    if good == 0:
        warn.append("в области BIOS нет ни одного тома с верной суммой")
    if bad:
        warn.append("томов с неверной суммой заголовка: %d" % bad)
    vers = []
    for m in VER.finditer(body):
        v = m.group().decode("ascii", "replace")
        if v not in vers:
            vers.append(v)
    print("   версии (по строкам в BIOS):", ", ".join(vers[:8]) if vers else "не найдены")
    for w in warn:
        print("   ! " + w)
    print("   итог:", "ЕСТЬ ЗАМЕЧАНИЯ" if warn else "грубых поломок не видно (это не значит, что дамп рабочий)")
    return bool(warn)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("нужно: дамп.bin [ещё.bin ...]")
    sys.exit(1 if any([check(p) for p in sys.argv[1:]]) else 0)
