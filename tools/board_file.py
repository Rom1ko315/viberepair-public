"""Where parts and pins are on the board: coordinates, nets and sides from a boardview file. point_on_photo.py needs it.

  python -I -X utf8 tools/board_file.py "board.cad" PR245 PU12     side, pins, nets, coordinates in mils (thousandths of an inch)
  python -I -X utf8 tools/board_file.py export "folder"            write the board open in NexusBV into that folder as a .nbv file

Reads: .cad (GenCAD), .brd and .gr (plain and encoded), .bdv, .asc (parts.asc and pins.asc in one folder), .nbv.
Does not read: .fz (encrypted), .tvw, .pcb, .bv: open those in NexusBV and take the export. The export changes neither the board nor the library.
A .brd has no pin numbers, only the order: "1, 2, 3" there is the order in the file, so check the pins of a chip against the schematic.
Files are only read, one at a time."""
import math
import os
import re
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lang import t, english  # noqa: E402

TOP, BOTTOM = "top", "bottom"                                         # kept in files and compared; for people — side_name()
COMMANDS = {"экспорт": "export"}
HELP_RU = """Где на плате стоят детали и выводы: координаты, цепи и стороны из файла борды. Нужен для point_on_photo.py.

  python -I -X utf8 tools/board_file.py "борда.cad" PR245 PU12     сторона, выводы, цепи, координаты в тысячных дюйма
  python -I -X utf8 tools/board_file.py export "папка"             борду, открытую в NexusBV, записать туда файлом .nbv

Читает: .cad (GenCAD), .brd и .gr (текстовые и перекодированные), .bdv, .asc (parts.asc и pins.asc из одной папки), .nbv.
Не читает: .fz (зашифрован), .tvw, .pcb, .bv — их открыть в NexusBV и взять экспорт. Борду и библиотеку экспорт не меняет.
В .brd номеров выводов нет, только порядок: «1, 2, 3» там — порядок в файле, на микросхемах сверять со схемой.
Файлы только читает, по одному."""


def side_name(side):
    return {TOP: t("top", "верх"), BOTTOM: t("bottom", "низ")}.get(side, side)


class Unreadable(Exception):
    pass


class Part:
    def __init__(self, side):
        self.side, self.pins = side, {}                               # pin name → (x, y, net)

    def center(self):
        x, y = [p[0] for p in self.pins.values()], [p[1] for p in self.pins.values()]
        return (min(x) + max(x)) / 2, (min(y) + max(y)) / 2


class Board:
    def __init__(self, path, kind, parts, pins_by_order=False):
        self.path, self.kind, self.pins_by_order = path, kind, pins_by_order
        self.total = len(parts)
        self.parts = {k.upper(): v for k, v in parts.items() if v.pins}

    def where(self, name, pin=""):
        """(x, y, net, side); without a pin — the middle of the part."""
        part = self.parts.get(name.upper())
        if not part:
            raise Unreadable(t(f"this board has no {name.upper()}: the number is from another board or revision",
                               f"на этой борде нет {name.upper()}: номер с другой платы или ревизии"))
        if not pin:
            return *part.center(), "", part.side
        found = {k.upper(): v for k, v in part.pins.items()}.get(pin.upper())
        if not found:
            known = ", ".join(list(part.pins)[:20])
            raise Unreadable(t(f"{name.upper()} has no pin {pin}, it has: {known}", f"у {name.upper()} нет вывода {pin}, есть: {known}"))
        return *found, part.side


# ---------------------------------------------------------------- formats
def words(line):
    return [a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', line)]


def gencad(text):
    units = re.search(r"^UNITS\s+(\S+)(?:\s+(\S+))?", text, re.M)
    scale = {"INCH": 1000, "THOU": 1, "MM": 1 / 0.0254, "MM100": 1 / 2.54}.get(units[1].upper()) if units else 1
    if units and units[1].upper() == "USER":
        scale = 1000 / float(units[2])
    if scale is None:
        raise Unreadable(t(f"unknown GenCAD units: {units[0]}", f"неизвестные единицы GenCAD: {units[0]}"))
    section = lambda name: text[text.find("$" + name):text.find("$END" + name)].splitlines()[1:]
    shapes, shape = {}, {}
    for line in section("SHAPES"):
        w = words(line)
        if w[:1] == ["SHAPE"]:
            shape = shapes.setdefault(w[1], {})
        elif w[:1] == ["PIN"]:
            shape[w[1]] = float(w[3]), float(w[4])
    nets, net = {}, ""
    for line in section("SIGNALS"):
        w = words(line)
        if w[:1] == ["SIGNAL"]:
            net = w[1] if len(w) > 1 else ""
        elif w[:1] == ["NODE"] and len(w) > 2:
            nets[w[1], w[2]] = net
    parts, comp = {}, {}

    def finish():
        if "SHAPE" not in comp or "PLACE" not in comp:
            return
        x0, y0 = map(float, comp["PLACE"][:2])
        angle = math.radians(float(comp.get("ROTATION", ["0"])[0]))
        flags = comp["SHAPE"][1:]
        part = parts[comp["COMPONENT"][0]] = Part(BOTTOM if comp.get("LAYER", ["TOP"])[0].upper().startswith("BOT") else TOP)
        for pin, (x, y) in shapes.get(comp["SHAPE"][0], {}).items():
            x, y = -x if "MIRRORY" in flags else x, -y if "MIRRORX" in flags else y
            part.pins[pin] = ((x0 + x * math.cos(angle) - y * math.sin(angle)) * scale, (y0 + x * math.sin(angle) + y * math.cos(angle)) * scale,
                              nets.get((comp["COMPONENT"][0], pin), ""))

    for line in section("COMPONENTS"):
        w = words(line)
        if w[:1] == ["COMPONENT"]:
            finish()
            comp = {}
        if w and w[0] in ("COMPONENT", "PLACE", "LAYER", "ROTATION", "SHAPE") and w[0] not in comp:
            comp[w[0]] = w[1:]
    finish()
    return parts


def brdout(text):
    """BRDOUT / NETS / PARTS / PINS, numbers in mils. A part holds the number of its first pin."""
    section = lambda name: [s.split() for s in re.search(rf"^{name}:\s*\d+\s*$(.*?)(?=^[A-Z]+:|\Z)", text, re.M | re.S)[1].splitlines() if s.strip()]
    nets = {w[0]: w[1] for w in section("NETS") if len(w) > 1}
    pin_rows, part_rows = section("PINS"), section("PARTS")
    parts = {}
    for i, w in enumerate(part_rows):
        first, last = int(w[5]), int(part_rows[i + 1][5]) if i + 1 < len(part_rows) else len(pin_rows)
        part = parts[w[0]] = Part(BOTTOM if w[6] == "2" else TOP)
        for n, row in enumerate(pin_rows[first:last], 1):
            part.pins[str(n)] = float(row[0]), float(row[1]), nets.get(row[2], "")
    return parts


def landrex(text):
    """str_length / var_data / Format / Pins1 (parts) / Pins2 (pins); some files have Parts and Pins instead."""
    sections = {}
    for line in text.splitlines():
        m = re.match(r"([A-Za-z_]+\d?):\s*$", line.strip())
        if m:
            name = m[1].lower()
            sections.setdefault(name, [])
        elif line.strip() and sections:
            sections[name].append(line.split())
    part_rows, pin_rows = sections.get("pins1") or sections.get("parts"), sections.get("pins2") or sections.get("pins")
    if not part_rows or not pin_rows:
        raise Unreadable(t("no list of parts or pins found in this .brd", "в этом .brd не нашёл списка деталей или выводов"))
    parts = {}
    for w in part_rows:
        kind = int(w[1])
        parts[w[0]] = Part(TOP if kind == 1 or 4 <= kind < 8 else BOTTOM)
    names = [w[0] for w in part_rows]
    for w in pin_rows:
        if 1 <= int(w[3]) <= len(names):
            part = parts[names[int(w[3]) - 1]]
            part.pins[str(len(part.pins) + 1)] = float(w[0]), float(w[1]), w[4] if len(w) > 4 else ""
    return parts


def asc(text):
    """The contents of pins.asc: "Part U0301 (T)", then "number name X Y layer net"."""
    scale = 1 / 0.0254 if re.search(r"\bMM units", text, re.I) else 1000
    parts, part = {}, None
    for line in text.splitlines():
        m = re.match(r"\s*Part\s+(\S+)\s+\(([TB])\)", line)
        if m:
            part = parts[m[1]] = Part(TOP if m[2] == "T" else BOTTOM)
            continue
        m = re.match(r"\s*(\d+)\s+(\S+)\s+(-?\d*\.\d+)\s+(-?\d*\.\d+)\s+\d+\s*(\S*)", line)
        if m and part is not None:
            part.pins[m[2] if m[2] not in part.pins else m[1]] = float(m[3]) * scale, float(m[4]) * scale, m[5]
    return parts


def nbv(data):
    """The export of NexusBV 1.2.2: "NBV 1.0" and compressed data. The format is not documented, the layout was worked out from exports
    of .fz, .cad, .tvw and .pcb boards. The reading is strict: a field out of place, an unknown net, a wrong number of parts mean
    a refusal, not shifted coordinates."""
    try:
        d = zlib.decompressobj(-15).decompress(data[9:])
        if d[:21] != b"\r\0\0\0\0\0\0\0NBV_PAYLOAD_2":
            raise ValueError(t("another version of the export", "другая версия экспорта"))
        unpack = lambda fmt, p: struct.unpack_from("<" + fmt, d, p)
        decode = lambda raw: raw.decode("utf-8", "replace")

        def string(p, limit=2000):
            n = unpack("Q", p)[0]
            if n > limit:
                raise ValueError(t(f"string length at {p}", f"длина строки на {p}"))
            return d[p + 8:p + 8 + n], p + 8 + n

        def nets_start(p):                                            # the header varies in length: look for a counter with two nets in a row after it; the first is 0 or 1
            if unpack("I", p + 8)[0] > 1 or not 1 < unpack("Q", p)[0] < 200000 or not 0 < unpack("Q", p + 13)[0] < 200:
                return False
            return unpack("I", p + 21 + unpack("Q", p + 13)[0])[0] == unpack("I", p + 8)[0] + 1
        p = next((x for x in range(21, 8000) if nets_start(x)), None)
        if p is None:
            raise ValueError(t("no list of nets", "нет списка цепей"))
        n, p, nets = unpack("Q", p)[0], p + 8, {b""}
        for i in range(unpack("I", p)[0], unpack("I", p)[0] + n):     # nets: number, byte, name
            if unpack("I", p)[0] != i:
                raise ValueError(t("list of nets", "список цепей"))
            name, p = string(p + 5)
            nets.add(name)

        def read_part(p):
            """The part that starts here: (name, Part, where its pins end)."""
            name, p = string(p, 60)
            for _ in range(5):                                        # value, package, part number and so on
                _, p = string(p)
            attributes, p = unpack("Q", p)[0], p + 8
            if attributes > 200:
                raise ValueError(t("attributes", "атрибуты"))
            for _ in range(attributes):
                _, p = string(p)
            side, highest, pin_count = d[p + 12:p + 13], *unpack("QQ", p + 43)      # x, y, angle, side, byte, x, y, byte, frame, kind, pins by numbering and in fact
            if side not in (b"T", b"B") or pin_count > 20000 or highest > 20000 or not name.strip() or not all(abs(v) < 1e6 for v in unpack("3f", p)):
                raise ValueError(t(f"part {decode(name)}", f"деталь {decode(name)}"))
            part, p = Part(TOP if side == b"T" else BOTTOM), p + 59
            for k in range(pin_count):
                x, y, _ = unpack("3f", p)
                net, p = string(p + 17)
                pin, p = string(p, 40)
                if net not in nets or not abs(x) + abs(y) < 1e6:      # one byte off, and there will be no such net
                    raise ValueError(t(f"pin {k + 1} of {decode(name)}", f"вывод {k + 1} у {decode(name)}"))
                p += 24                                               # kind, sizes, hole
                points = unpack("Q", p)[0]                            # outline of the pad
                outlines = unpack("Q", p + 8 + points * 8)[0] if points < 5000 else 5000      # and more outlines, on through-hole pads
                if outlines > 50:
                    raise ValueError(t(f"pad {k + 1} of {decode(name)}", f"площадка {k + 1} у {decode(name)}"))
                p += 16 + points * 8
                for _ in range(outlines):
                    points = unpack("Q", p)[0]
                    if points > 5000:
                        raise ValueError(t(f"outline {k + 1} of {decode(name)}", f"контур {k + 1} у {decode(name)}"))
                    p += 8 + points * 8
                p += 32                                               # frame and the rest
                pin = decode(pin) or str(k + 1)
                part.pins[pin if pin not in part.pins else f"{pin}#{k + 1}"] = x, y, decode(net)
            return decode(name), part, p

        n, p, parts = unpack("Q", p)[0], p + 8, {}
        for k in range(n):
            if k:                                                     # after the pins comes the drawing of the part, of any length: look for the start of the next part
                for m in re.compile(rb"(?=[\x01-\x3c]\0{7}[!-~])").finditer(d, p):
                    try:
                        name, part, end = read_part(m.start())
                        break
                    except (ValueError, struct.error):
                        continue
                else:
                    raise ValueError(t(f"parts read: {k} of {n}", f"прочитано деталей {k} из {n}"))
            else:
                name, part, end = read_part(p)
            parts[name.upper() if name.upper() not in parts else f"{name.upper()}#{k}"] = part
            p = end
    except (ValueError, struct.error, zlib.error, OverflowError) as e:
        raise Unreadable(t(f"could not parse the NexusBV export ({e}): another version of the program",
                           f"экспорт NexusBV разобрать не вышло ({e}): другая версия программы"))
    return to_mils(parts)


def to_mils(parts):
    """The export does not name its units: tell them by the pitch of two-pin resistors, about 38 mils for 0402."""
    pitches = sorted(math.dist(*[p[:2] for p in part.pins.values()]) for name, part in parts.items()
                     if re.match(r"P?R[A-Z]{0,2}\d", name) and len(part.pins) == 2)
    if not pitches or not pitches[len(pitches) // 2]:
        raise Unreadable(t("no resistors in the export, cannot tell the units", "в экспорте нет резисторов, единицы не узнать"))
    pitch = pitches[len(pitches) // 2]
    scale = min((1, 10, 100, 1000, 0.1, 0.01, 0.001, 1 / 0.0254), key=lambda z: abs(math.log(pitch * z / 38)))
    if not 20 < pitch * scale < 75:
        raise Unreadable(t(f"cannot tell the units of the export: the resistor pitch is {pitch:.3g}", f"единицы экспорта не понял: шаг резисторов {pitch:.3g}"))
    for part in parts.values():
        part.pins = {pin: (x * scale, y * scale, net) for pin, (x, y, net) in part.pins.items()}
    return parts


def decode_landrex(data):
    return bytes(c if c in (0, 10, 13) else ~((c >> 6 & 3) | c << 2) & 255 for c in data)


def decode_bdv(data):
    """The same operation encodes and decodes."""
    out, k = bytearray(data), 160
    for i, c in enumerate(data):
        if c == 13 and data[i + 1:i + 2] == b"\n":
            k += 1
        if c not in (0, 10, 13):
            out[i] = (k - c) & 255
        if k > 285:
            k = 159
    return bytes(out)


def read(path):
    with open(path, "rb") as f:
        data = f.read()
    decode = lambda raw: raw.decode("latin-1")
    if data[:7] == b"NBV 1.0":
        board = Board(path, "NBV", nbv(data))
    elif data[:200].lstrip().startswith(b"$HEADER") or b"GENCAD" in data[:200]:
        board = Board(path, "GenCAD", gencad(decode(data)))
    elif b"BRDOUT:" in data[:400]:
        board = Board(path, "BRDOUT", brdout(decode(data)), True)
    elif data[:10] == b"str_length" or decode_landrex(data[:10]) == b"str_length":
        board = Board(path, "BRD", landrex(decode(data if data[:1] == b"s" else decode_landrex(data))), True)
    elif decode_bdv(data[:12]) == b"<<format.asc":
        m = re.search(r"<<pins\.asc>>(.*?)(?=<<\w+\.asc>>|\Z)", decode(decode_bdv(data)), re.S | re.I)
        board = Board(path, "BDV", asc(m[1]) if m else {})
    elif path.lower().endswith(".asc"):
        beside = [f for f in os.listdir(os.path.dirname(path) or ".") if f.lower() == "pins.asc"]
        if not beside:
            raise Unreadable(t("there is no pins.asc next to this .asc", "рядом с этим .asc нет pins.asc"))
        with open(os.path.join(os.path.dirname(path), beside[0]), encoding="latin-1") as f:
            board = Board(path, "ASC", asc(f.read()))
    else:
        raise Unreadable(t("the script does not read this format: open the board in NexusBV (explorer.exe \"path\") and take the export",
                           "этот формат скрипт не читает: открыть борду в NexusBV (explorer.exe \"путь\") и взять экспорт"))
    if not board.parts:
        raise Unreadable(t("no parts with coordinates found in the file", "деталей с координатами в файле не нашёл"))
    return board


# ---------------------------------------------------------------- what is nearby
def noticeable(name, pin_count):
    """A part the repairer can find the place by: a chip, a transistor, an inductor, a diode, a connector — not a resistor, a capacitor or a hole."""
    if pin_count >= 10:
        return True
    if re.match(r"P?R|P?C(?!N|ON)", name):
        return False
    return pin_count >= 3 or pin_count == 2 and bool(re.match(r"P?[LDFQY][A-Z]{0,2}\d", name))


def direction(dx, dy):
    """The direction in words; y grows downwards on the screen."""
    vertical = t("above", "выше") if dy < 0 else t("below", "ниже")
    horizontal = t("to the left", "левее") if dx < 0 else t("to the right", "правее")
    if abs(dx) > 2.4 * abs(dy):
        return horizontal
    return vertical if abs(dy) > 2.4 * abs(dx) else t(f"{vertical} and {horizontal}", f"{vertical} и {horizontal}")


def near(board, name, pin="", view=None, count=4):
    """The nearest noticeable parts of the same side: [(name, pins, mm to its edge, direction)]. One of them is always large, eight pins or more.
    view — (m11, m12, m21, m22) from NexusBV: how the board is rotated and mirrored on the screen. Without it the direction is empty."""
    name = name.upper()
    x, y, _, side = board.where(name, pin)
    found = []
    for other, part in board.parts.items():
        if other == name or part.side != side or not noticeable(other, len(part.pins)):
            continue
        xs, ys = [p[0] for p in part.pins.values()], [p[1] for p in part.pins.values()]
        dx, dy = min(max(x, min(xs)), max(xs)) - x, min(max(y, min(ys)), max(ys)) - y        # to the nearest edge, not to the middle: a connector can be long
        mm = math.hypot(dx, dy) * 0.0254
        where = ""
        if view:
            where = direction(view[0] * dx + view[2] * dy, view[1] * dx + view[3] * dy) if mm else t("the point is inside its outline", "точка внутри её контура")
        found.append((other, len(part.pins), mm, where))
    found.sort(key=lambda z: z[2])
    result = found[:1] + [z for z in found[1:count] if z[2] <= 15]                           # far ones do not help to find the place
    if not any(z[1] >= 8 for z in result):
        result += [z for z in found if z[1] >= 8 and z not in result][:1]
    return result


# ---------------------------------------------------------------- the open board
def export(folder, expected=""):
    """Write the board open in NexusBV into the folder as a .nbv file and return the path. Does not touch the repairer's screen.
    With several copies of the program open the first one answers, not the one on the screen: check the name of the board."""
    import board as viewer
    name = viewer.fields(viewer.ask([("get_board_state", {})])[0]).get("Active board", "")
    if not name:
        raise Unreadable(t("no board is open in NexusBV", "в NexusBV борда не открыта"))
    if expected.lower() not in name.lower():
        raise Unreadable(t(f"NexusBV answers about another board: {name}, and {expected} is needed. With several copies of the program open the first one answers",
                           f"NexusBV отвечает про другую борду: {name}, а нужна {expected}. Открыто несколько копий программы — отвечает первая"))
    target = os.path.join(os.path.abspath(folder), os.path.splitext(name)[0] + ".nbv")
    fresh = target[:-4] + ".new.nbv"
    if os.path.exists(fresh):
        os.remove(fresh)
    answers = viewer.ask([("export_nbv", {"path": fresh}), ("get_board_state", {})])
    if not os.path.exists(fresh):
        raise Unreadable(t(f"NexusBV did not write the export: {answers[0][:150]}", f"NexusBV не записала экспорт: {answers[0][:150]}"))
    try:
        if viewer.fields(answers[1]).get("Active board", "") != name:
            raise Unreadable(t("the board in NexusBV was switched during the export: repeat", "пока записывали, в NexusBV сменили борду: повторить"))
        m = re.search(r"^Components: (\d+)", answers[1], re.M)
        board = read(fresh)
        if m and int(m[1]) != board.total:
            raise Unreadable(t(f"the program has {m[1]} parts, and the export has {board.total}", f"в программе деталей {m[1]}, а в экспорте {board.total}"))
        os.replace(fresh, target)
    finally:
        if os.path.exists(fresh):
            os.remove(fresh)
    return target


def main(args=None):
    args = english(sys.argv[1:] if args is None else args, COMMANDS)
    if not args or args[0] in ("-h", "--help"):
        print(t(__doc__, HELP_RU))
        sys.exit(0 if args else 1)
    try:
        if args[0] == "export":
            if len(args) < 2:
                sys.exit(t("export needs a folder to write to", "после export нужна папка, куда записать"))
            print(export(args[1]))
            return
        board = read(args[0])
        print(t(f"{board.kind}, parts {len(board.parts)}", f"{board.kind}, деталей {len(board.parts)}")
              + (t("; pin numbers are the order in the file", "; номера выводов — по порядку в файле") if board.pins_by_order else ""))
        for name in args[1:]:
            board.where(name)
            part = board.parts[name.upper()]
            print(name.upper(), side_name(part.side), "; ".join(f"{k}: {v[2] or '—'} ({v[0]:.0f}, {v[1]:.0f})" for k, v in list(part.pins.items())[:40]))
    except (Unreadable, OSError, IndexError) as e:
        sys.exit(t(f"NOT READ: {e}", f"НЕ ПРОЧИТАНО: {e}"))


if __name__ == "__main__":
    main()
