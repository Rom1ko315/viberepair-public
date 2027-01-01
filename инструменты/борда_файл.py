# Где на плате стоят детали и выводы: координаты, цепи и стороны из файла борды. Нужен для точка_на_фото.py.
#
#   python -I -X utf8 инструменты\борда_файл.py "борда.cad" PR245 PU12     сторона, выводы, цепи, координаты в тысячных дюйма
#
#   python -I -X utf8 инструменты\борда_файл.py экспорт "папка"               борду, открытую в NexusBV, записать туда файлом .nbv
#
# Читает: .cad (GenCAD), .brd и .gr (текстовые и перекодированные), .bdv, .asc (parts.asc и pins.asc из одной папки), .nbv.
# Не читает: .fz (зашифрован), .tvw, .pcb, .bv — их открыть в NexusBV и взять экспорт (владелец разрешил 29.12). Борду и библиотеку экспорт не меняет.
# В .brd номеров выводов нет, только порядок: «1, 2, 3» там — порядок в файле, на микросхемах сверять со схемой.
# Файлы только читает, по одному.
import math
import os
import re
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ВЕРХ, НИЗ = "верх", "низ"


class НеЧитается(Exception):
    pass


class Деталь:
    def __init__(self, сторона):
        self.сторона, self.выводы = сторона, {}                       # имя вывода → (x, y, цепь)

    def центр(self):
        x, y = [v[0] for v in self.выводы.values()], [v[1] for v in self.выводы.values()]
        return (min(x) + max(x)) / 2, (min(y) + max(y)) / 2


class Борда:
    def __init__(self, путь, вид, детали, по_порядку=False):
        self.путь, self.вид, self.по_порядку = путь, вид, по_порядку
        self.всего = len(детали)
        self.детали = {k.upper(): v for k, v in детали.items() if v.выводы}

    def где(self, имя, вывод=""):
        """(x, y, цепь, сторона); без вывода — середина детали."""
        д = self.детали.get(имя.upper())
        if not д:
            raise НеЧитается(f"на этой борде нет {имя.upper()}: номер с другой платы или ревизии")
        if not вывод:
            return *д.центр(), "", д.сторона
        в = {k.upper(): v for k, v in д.выводы.items()}.get(вывод.upper())
        if not в:
            raise НеЧитается(f"у {имя.upper()} нет вывода {вывод}, есть: {', '.join(list(д.выводы)[:20])}")
        return *в, д.сторона


# ---------------------------------------------------------------- форматы
def слова(строка):
    return [a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', строка)]


def gencad(t):
    м = re.search(r"^UNITS\s+(\S+)(?:\s+(\S+))?", t, re.M)
    ед = {"INCH": 1000, "THOU": 1, "MM": 1 / 0.0254, "MM100": 1 / 2.54}.get(м[1].upper()) if м else 1
    if м and м[1].upper() == "USER":
        ед = 1000 / float(м[2])
    if ед is None:
        raise НеЧитается(f"неизвестные единицы GenCAD: {м[0]}")
    часть = lambda имя: t[t.find("$" + имя):t.find("$END" + имя)].splitlines()[1:]
    формы, где = {}, {}
    for с in часть("SHAPES"):
        w = слова(с)
        if w[:1] == ["SHAPE"]:
            где = формы.setdefault(w[1], {})
        elif w[:1] == ["PIN"]:
            где[w[1]] = float(w[3]), float(w[4])
    цепи, имя = {}, ""
    for с in часть("SIGNALS"):
        w = слова(с)
        if w[:1] == ["SIGNAL"]:
            имя = w[1] if len(w) > 1 else ""
        elif w[:1] == ["NODE"] and len(w) > 2:
            цепи[w[1], w[2]] = имя
    детали, к = {}, {}

    def готово():
        if "SHAPE" not in к or "PLACE" not in к:
            return
        x0, y0 = map(float, к["PLACE"][:2])
        угол = math.radians(float(к.get("ROTATION", ["0"])[0]))
        знаки = к["SHAPE"][1:]
        д = детали[к["COMPONENT"][0]] = Деталь(НИЗ if к.get("LAYER", ["TOP"])[0].upper().startswith("BOT") else ВЕРХ)
        for п, (x, y) in формы.get(к["SHAPE"][0], {}).items():
            x, y = -x if "MIRRORY" in знаки else x, -y if "MIRRORX" in знаки else y
            д.выводы[п] = ((x0 + x * math.cos(угол) - y * math.sin(угол)) * ед, (y0 + x * math.sin(угол) + y * math.cos(угол)) * ед,
                           цепи.get((к["COMPONENT"][0], п), ""))

    for с in часть("COMPONENTS"):
        w = слова(с)
        if w[:1] == ["COMPONENT"]:
            готово()
            к = {}
        if w and w[0] in ("COMPONENT", "PLACE", "LAYER", "ROTATION", "SHAPE") and w[0] not in к:
            к[w[0]] = w[1:]
    готово()
    return детали


def brdout(t):
    """BRDOUT / NETS / PARTS / PINS, числа в тысячных дюйма. У детали записан номер её первого вывода."""
    часть = lambda имя: [с.split() for с in re.search(rf"^{имя}:\s*\d+\s*$(.*?)(?=^[A-Z]+:|\Z)", t, re.M | re.S)[1].splitlines() if с.strip()]
    цепи = {w[0]: w[1] for w in часть("NETS") if len(w) > 1}
    выводы, части = часть("PINS"), часть("PARTS")
    детали = {}
    for i, w in enumerate(части):
        нач, кон = int(w[5]), int(части[i + 1][5]) if i + 1 < len(части) else len(выводы)
        д = детали[w[0]] = Деталь(НИЗ if w[6] == "2" else ВЕРХ)
        for n, в in enumerate(выводы[нач:кон], 1):
            д.выводы[str(n)] = float(в[0]), float(в[1]), цепи.get(в[2], "")
    return детали


def landrex(t):
    """str_length / var_data / Format / Pins1 (детали) / Pins2 (выводы); в части файлов — Parts и Pins."""
    части = {}
    for с in t.splitlines():
        м = re.match(r"([A-Za-z_]+\d?):\s*$", с.strip())
        if м:
            имя = м[1].lower()
            части.setdefault(имя, [])
        elif с.strip() and части:
            части[имя].append(с.split())
    д_, в_ = части.get("pins1") or части.get("parts"), части.get("pins2") or части.get("pins")
    if not д_ or not в_:
        raise НеЧитается("в этом .brd не нашёл списка деталей или выводов")
    детали = {}
    for w in д_:
        тип = int(w[1])
        детали[w[0]] = Деталь(ВЕРХ if тип == 1 or 4 <= тип < 8 else НИЗ)
    имена = [w[0] for w in д_]
    for w in в_:
        if 1 <= int(w[3]) <= len(имена):
            д = детали[имена[int(w[3]) - 1]]
            д.выводы[str(len(д.выводы) + 1)] = float(w[0]), float(w[1]), w[4] if len(w) > 4 else ""
    return детали


def asc(t):
    """Содержимое pins.asc: «Part U0301 (T)», потом «номер имя X Y слой цепь»."""
    ед = 1 / 0.0254 if re.search(r"\bMM units", t, re.I) else 1000
    детали, д = {}, None
    for с in t.splitlines():
        м = re.match(r"\s*Part\s+(\S+)\s+\(([TB])\)", с)
        if м:
            д = детали[м[1]] = Деталь(ВЕРХ if м[2] == "T" else НИЗ)
            continue
        м = re.match(r"\s*(\d+)\s+(\S+)\s+(-?\d*\.\d+)\s+(-?\d*\.\d+)\s+\d+\s*(\S*)", с)
        if м and д is not None:
            д.выводы[м[2] if м[2] not in д.выводы else м[1]] = float(м[3]) * ед, float(м[4]) * ед, м[5]
    return детали


def nbv(b):
    """Экспорт NexusBV 1.2.2: «NBV 1.0» и сжатые данные. Описания формата нет, строение разобрано по экспортам .fz, .cad, .tvw и .pcb (29.12).
    Разбор строгий: поле не на месте, чужая цепь, не сошлось число деталей — отказ, а не сдвинутые координаты."""
    try:
        d = zlib.decompressobj(-15).decompress(b[9:])
        if d[:21] != b"\r\0\0\0\0\0\0\0NBV_PAYLOAD_2":
            raise ValueError("другая версия экспорта")
        ч = lambda вид, p: struct.unpack_from("<" + вид, d, p)
        т = lambda x: x.decode("utf-8", "replace")

        def строка(p, предел=2000):
            n = ч("Q", p)[0]
            if n > предел:
                raise ValueError(f"длина строки на {p}")
            return d[p + 8:p + 8 + n], p + 8 + n

        def начало_цепей(p):                                          # шапка разной длины: искать счётчик, за ним две цепи подряд; первая — 0 или 1
            if ч("I", p + 8)[0] > 1 or not 1 < ч("Q", p)[0] < 200000 or not 0 < ч("Q", p + 13)[0] < 200:
                return False
            return ч("I", p + 21 + ч("Q", p + 13)[0])[0] == ч("I", p + 8)[0] + 1
        p = next((x for x in range(21, 8000) if начало_цепей(x)), None)
        if p is None:
            raise ValueError("нет списка цепей")
        n, p, цепи = ч("Q", p)[0], p + 8, {b""}
        for i in range(ч("I", p)[0], ч("I", p)[0] + n):               # цепи: номер, байт, имя
            if ч("I", p)[0] != i:
                raise ValueError("список цепей")
            имя, p = строка(p + 5)
            цепи.add(имя)

        def деталь(p):
            """Деталь с этого места: (имя, Деталь, где кончились выводы)."""
            имя, p = строка(p, 60)
            for _ in range(5):                                        # номинал, корпус, номер и прочее
                _, p = строка(p)
            атрибутов, p = ч("Q", p)[0], p + 8
            if атрибутов > 200:
                raise ValueError("атрибуты")
            for _ in range(атрибутов):
                _, p = строка(p)
            сторона, старший, выводов = d[p + 12:p + 13], *ч("QQ", p + 43)      # x, y, угол, сторона, байт, x, y, байт, рамка, вид, выводов по номерам и на деле
            if сторона not in (b"T", b"B") or выводов > 20000 or старший > 20000 or not имя.strip() or not all(abs(v) < 1e6 for v in ч("3f", p)):
                raise ValueError(f"деталь {т(имя)}")
            д, p = Деталь(ВЕРХ if сторона == b"T" else НИЗ), p + 59
            for k in range(выводов):
                x, y, _ = ч("3f", p)
                цепь, p = строка(p + 17)
                вывод, p = строка(p, 40)
                if цепь not in цепи or not abs(x) + abs(y) < 1e6:      # съехали хоть на байт — такой цепи не будет
                    raise ValueError(f"вывод {k + 1} у {т(имя)}")
                p += 24                                               # вид, размеры, отверстие
                точек = ч("Q", p)[0]                                  # контур площадки
                контуров = ч("Q", p + 8 + точек * 8)[0] if точек < 5000 else 5000      # и ещё контуры, у сквозных
                if контуров > 50:
                    raise ValueError(f"площадка {k + 1} у {т(имя)}")
                p += 16 + точек * 8
                for _ in range(контуров):
                    точек = ч("Q", p)[0]
                    if точек > 5000:
                        raise ValueError(f"контур {k + 1} у {т(имя)}")
                    p += 8 + точек * 8
                p += 32                                               # рамка и прочее
                вывод = т(вывод) or str(k + 1)
                д.выводы[вывод if вывод not in д.выводы else f"{вывод}#{k + 1}"] = x, y, т(цепь)
            return т(имя), д, p

        n, p, детали = ч("Q", p)[0], p + 8, {}
        for k in range(n):
            if k:                                                     # после выводов — рисунок детали разной длины: искать начало следующей
                for м in re.compile(rb"(?=[\x01-\x3c]\0{7}[!-~])").finditer(d, p):
                    try:
                        имя, д, конец = деталь(м.start())
                        break
                    except (ValueError, struct.error):
                        continue
                else:
                    raise ValueError(f"прочитано деталей {k} из {n}")
            else:
                имя, д, конец = деталь(p)
            детали[имя.upper() if имя.upper() not in детали else f"{имя.upper()}#{k}"] = д
            p = конец
    except (ValueError, struct.error, zlib.error, OverflowError) as e:
        raise НеЧитается(f"экспорт NexusBV разобрать не вышло ({e}): другая версия программы")
    return в_тысячных(детали)


def в_тысячных(детали):
    """Единиц в экспорте нет: узнать по шагу двухвыводных резисторов, у 0402 это около 38 тысячных дюйма."""
    шаги = sorted(math.dist(*[v[:2] for v in д.выводы.values()]) for имя, д in детали.items() if re.match(r"P?R[A-Z]{0,2}\d", имя) and len(д.выводы) == 2)
    if not шаги or not шаги[len(шаги) // 2]:
        raise НеЧитается("в экспорте нет резисторов, единицы не узнать")
    шаг = шаги[len(шаги) // 2]
    к = min((1, 10, 100, 1000, 0.1, 0.01, 0.001, 1 / 0.0254), key=lambda z: abs(math.log(шаг * z / 38)))
    if not 20 < шаг * к < 75:
        raise НеЧитается(f"единицы экспорта не понял: шаг резисторов {шаг:.3g}")
    for д in детали.values():
        д.выводы = {и: (x * к, y * к, ц) for и, (x, y, ц) in д.выводы.items()}
    return детали


def из_landrex(b):
    return bytes(c if c in (0, 10, 13) else ~((c >> 6 & 3) | c << 2) & 255 for c in b)


def из_bdv(b):
    out, k = bytearray(b), 160
    for i, c in enumerate(b):
        if c == 13 and b[i + 1:i + 2] == b"\n":
            k += 1
        if c not in (0, 10, 13):
            out[i] = (k - c) & 255
        if k > 285:
            k = 159
    return bytes(out)


def прочитать(путь):
    with open(путь, "rb") as f:
        b = f.read()
    т = lambda x: x.decode("latin-1")
    if b[:7] == b"NBV 1.0":
        итог = Борда(путь, "NBV", nbv(b))
    elif b[:200].lstrip().startswith(b"$HEADER") or b"GENCAD" in b[:200]:
        итог = Борда(путь, "GenCAD", gencad(т(b)))
    elif b"BRDOUT:" in b[:400]:
        итог = Борда(путь, "BRDOUT", brdout(т(b)), True)
    elif b[:10] == b"str_length" or из_landrex(b[:10]) == b"str_length":
        итог = Борда(путь, "BRD", landrex(т(b if b[:1] == b"s" else из_landrex(b))), True)
    elif из_bdv(b[:12]) == b"<<format.asc":
        м = re.search(r"<<pins\.asc>>(.*?)(?=<<\w+\.asc>>|\Z)", т(из_bdv(b)), re.S | re.I)
        итог = Борда(путь, "BDV", asc(м[1]) if м else {})
    elif путь.lower().endswith(".asc"):
        рядом = [f for f in os.listdir(os.path.dirname(путь) or ".") if f.lower() == "pins.asc"]
        if not рядом:
            raise НеЧитается("рядом с этим .asc нет pins.asc")
        with open(os.path.join(os.path.dirname(путь), рядом[0]), encoding="latin-1") as f:
            итог = Борда(путь, "ASC", asc(f.read()))
    else:
        raise НеЧитается("этот формат скрипт не читает: открыть борду в NexusBV (explorer.exe \"путь\") и взять экспорт")
    if not итог.детали:
        raise НеЧитается("деталей с координатами в файле не нашёл")
    return итог


# ---------------------------------------------------------------- кто рядом
def заметна(имя, выводов):
    """По этой детали владелец найдёт место на плате: микросхема, транзистор, дроссель, диод, разъём — не резистор, не конденсатор, не отверстие."""
    if выводов >= 10:
        return True
    if re.match(r"P?R|P?C(?!N|ON)", имя):
        return False
    return выводов >= 3 or выводов == 2 and bool(re.match(r"P?[LDFQY][A-Z]{0,2}\d", имя))


def куда(dx, dy):
    """Направление словами; y на экране растёт вниз."""
    в, г = "выше" if dy < 0 else "ниже", "левее" if dx < 0 else "правее"
    if abs(dx) > 2.4 * abs(dy):
        return г
    return в if abs(dy) > 2.4 * abs(dx) else f"{в} и {г}"


def рядом(б, имя, вывод="", вид=None, сколько=4):
    """Ближайшие заметные детали той же стороны: [(имя, выводов, мм до её края, направление)]. Среди них всегда есть одна крупная, от восьми выводов.
    вид — (m11, m12, m21, m22) из NexusBV: как борда повёрнута и отражена на экране. Без него направление пустое."""
    имя = имя.upper()
    x, y, _, сторона = б.где(имя, вывод)
    все = []
    for к, д in б.детали.items():
        if к == имя or д.сторона != сторона or not заметна(к, len(д.выводы)):
            continue
        X, Y = [v[0] for v in д.выводы.values()], [v[1] for v in д.выводы.values()]
        dx, dy = min(max(x, min(X)), max(X)) - x, min(max(y, min(Y)), max(Y)) - y        # до ближайшего края, а не до середины: разъём бывает длинным
        мм = math.hypot(dx, dy) * 0.0254
        сл = ""
        if вид:
            сл = куда(вид[0] * dx + вид[2] * dy, вид[1] * dx + вид[3] * dy) if мм else "точка внутри её контура"
        все.append((к, len(д.выводы), мм, сл))
    все.sort(key=lambda z: z[2])
    итог = все[:1] + [z for z in все[1:сколько] if z[2] <= 15]                           # дальние место найти не помогают
    if not any(z[1] >= 8 for z in итог):
        итог += [z for z in все if z[1] >= 8 and z not in итог][:1]
    return итог


# ---------------------------------------------------------------- открытая борда
def экспорт(папка, ждали=""):
    """Борду, открытую в NexusBV, записать в папку файлом .nbv и вернуть путь. Экран владельца не трогает.
    Открыто несколько копий программы — отвечает первая, а не та, что на экране: имя борды сверять."""
    import борда as b
    имя = b.fields(b.ask([("get_board_state", {})])[0]).get("Active board", "")
    if not имя:
        raise НеЧитается("в NexusBV борда не открыта")
    if ждали.lower() not in имя.lower():
        raise НеЧитается(f"NexusBV отвечает про другую борду: {имя}, а нужна {ждали}. Открыто несколько копий программы — отвечает первая")
    куда = os.path.join(os.path.abspath(папка), os.path.splitext(имя)[0] + ".nbv")
    новый = куда[:-4] + ".новый.nbv"
    if os.path.exists(новый):
        os.remove(новый)
    о = b.ask([("export_nbv", {"path": новый}), ("get_board_state", {})])
    if not os.path.exists(новый):
        raise НеЧитается(f"NexusBV не записала экспорт: {о[0][:150]}")
    try:
        if b.fields(о[1]).get("Active board", "") != имя:
            raise НеЧитается("пока записывали, в NexusBV сменили борду: повторить")
        м = re.search(r"^Components: (\d+)", о[1], re.M)
        б = прочитать(новый)
        if м and int(м[1]) != б.всего:
            raise НеЧитается(f"в программе деталей {м[1]}, а в экспорте {б.всего}")
        os.replace(новый, куда)
    finally:
        if os.path.exists(новый):
            os.remove(новый)
    return куда


if __name__ == "__main__":
    try:
        if sys.argv[1] == "экспорт":
            print(экспорт(sys.argv[2]))
            sys.exit()
        б = прочитать(sys.argv[1])
        print(f"{б.вид}, деталей {len(б.детали)}" + ("; номера выводов — по порядку в файле" if б.по_порядку else ""))
        for имя_ in sys.argv[2:]:
            б.где(имя_)
            д_ = б.детали[имя_.upper()]
            print(имя_.upper(), д_.сторона, "; ".join(f"{k}: {v[2] or '—'} ({v[0]:.0f}, {v[1]:.0f})" for k, v in list(д_.выводы.items())[:40]))
    except (НеЧитается, OSError, IndexError) as e:
        sys.exit(f"НЕ ПРОЧИТАНО: {e}")
