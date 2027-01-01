"""Adds readings and lines to a repair record with one short command, without replacing text by hand.
One command may hold several changes: either all of them are written or none.

  python -I -X utf8 tools/record.py <part of the file name of the record> <changes>

  --measure "point|net|state, mode|expected|reading|healthy board"
                                   a new row of the table; no reading yet: the cell says "waiting"; the healthy board may be left out
  --number "point" "6 kohm"        the repairer's reading, into the row of this point that is still waiting; the date is added by itself
  --donor "point" "50 kohm"        the same into the column of the healthy (donor) board
  --theory "theory|which measurement tested it|outcome"
  --theory-result "theory" "disproved: 6 kohm"
  --field "Result" "text"          the whole line "- **Result:** ..."; the field is found by the beginning of its name
  --line "What was done" "text"    a new item at the end of a section; if the section has a table of parts, above it
  --part "marking|place on the board|where it came from"
                                   a row of the table of parts; the last one may be left out. A Russian record has five columns:
                                   "marking|place|how many|where from|what became of the donor", the last two may be left out
  --dry-run                        show the changes, write nothing

"point" and "theory" are any piece of the first column that is found in one row of the table.
Section and field names, and the words the script writes itself, are in the language of the record (English or Russian template):
it is told by the headings of the record, not by the language of the messages.
The folder of records is "folders": {"repairs": ...} in workshop.json next to the folder of this script; without it, "repairs" or its
Russian counterpart, whichever exists.
What it does not do: it never overwrites an old reading, does not touch a field that takes several lines, and does not guess
between two rows that look alike. Such places are for editing by hand."""
import datetime
import json
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))             # with -I the folder of the script is not in the path
from lang import RU, english, t  # noqa: E402

HELP_RU = """Дописать числа и строки в запись ремонта одной короткой командой, без замен текста вручную.
Правок в одной команде может быть несколько: либо вносятся все, либо ни одной.

  python -I -X utf8 tools/record.py <часть имени файла записи> <правки>

  --measure "точка|цепь|состояние, режим|норма|число|донор"   новая строка таблицы; число пустое — «ждём»; донор можно не писать
  --number "точка" "6 кОм"        число владельца в строку этой точки, где стоит «ждём»; дата ставится сама
  --donor "точка" "50 кОм"        то же в столбец «Донор»
  --theory "версия|чем проверяли|итог"
  --theory-result "версия" "опровергнута: 6 кОм"
  --field "Итог" "текст"          строка «- **Итог:** …» целиком; поле ищется по началу названия
  --line "Что сделано" "текст"    пункт в конец раздела; если в разделе есть таблица «Детали» — над ней
  --part "маркировка|позиция|сколько|откуда|что стало с донором"   строка таблицы «Детали»; два последних можно не писать.
                                  В английской записи столбцов три: "маркировка|место|откуда", последний можно не писать
  --dry-run                       показать, ничего не записывать

«точка» и «версия» — любой кусок первого столбца, который встречается в одной строке таблицы.
Язык записи определяется по её заголовкам: разделы и поля называть так, как они названы в записи.
Прежние русские ключи тоже принимаются."""

ROOT = Path(__file__).resolve().parent.parent
VALUES = {"--measure": 1, "--number": 2, "--donor": 2, "--theory": 1, "--theory-result": 2, "--field": 2, "--line": 2, "--part": 1}
RUSSIAN_OPTIONS = {"--замер": "--measure", "--число": "--number", "--донор": "--donor", "--версия": "--theory", "--итог-версии": "--theory-result",
                   "--поле": "--field", "--строка": "--line", "--деталь": "--part", "--проба": "--dry-run"}
NOT_RECORDS = ("ИНДЕКС.md", "_ШАБЛОН.md", "INDEX.md", "_TEMPLATE.md")

# What the two templates call things and what the script writes into a record of each language
RUSSIAN = SimpleNamespace(
    measurements="Замеры", theories="Версии", done="Что сделано",
    waiting="ждём", testing="проверяем", source_unknown="не записано", dash="—", empty=("ждём", "—", ""), placeholder=r"—|<[^>]*>",
    parts_start="**Детали", parts_title=["**Детали:**", ""], parts_hint="таблицу убрать",
    parts_header=["Деталь: маркировка, номер", "Позиция на плате", "Сколько", "Откуда: новая, магазин; донор — модель, код и ревизия платы", "Что стало с донором"],
    parts_required=3, parts_source=3,
    date=lambda day: f"{day:%d.%m}")
ENGLISH = SimpleNamespace(
    measurements="Measurements", theories="Theories", done="What was done",
    waiting="waiting", testing="testing", source_unknown="not recorded", dash="-", empty=("waiting", "-", "—", ""), placeholder=r"—|-|<[^>]*>",
    parts_start="| Part", parts_title=[], parts_hint=None,
    parts_header=["Part: marking", "Place on the board", "Where it came from"],
    parts_required=2, parts_source=2,
    date=lambda day: f"{day.day} {'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[day.month - 1]}")


class RecordError(Exception):
    pass


def record_language(lines):
    """RUSSIAN or ENGLISH, by the headings of the record itself."""
    headings = [s[2:].strip() for s in lines if re.match(r"##\s", s)]
    known = lambda words: sum(h.lower().startswith(name.lower()) for h in headings for name in (words.measurements, words.theories, words.done))
    in_russian, in_english = known(RUSSIAN), known(ENGLISH)
    if in_russian != in_english:
        return RUSSIAN if in_russian > in_english else ENGLISH
    return RUSSIAN if re.search("[\u0400-\u04ff]", "".join(headings or lines)) else ENGLISH


def split_row(line):
    r"""Cells of a table row; "\|" inside a cell does not divide it."""
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def join_row(cells):
    return "| " + " | ".join(cells) + " |"


def section(lines, name):
    """Bounds of a section: the number of its heading line and of the first line after it."""
    starts = [i for i, s in enumerate(lines) if re.match(r"##\s", s) and s[2:].strip().lower().startswith(name.lower())]
    if len(starts) != 1:
        present = "; ".join(s[2:].strip() for s in lines if re.match(r"##\s", s))
        raise RecordError(t(f'section "{name}": found {len(starts)}, one is needed. There are: {present}',
                            f"раздел «{name}»: найдено {len(starts)}, нужен один. Есть: {present}"))
    start = starts[0]
    end = next((k for k in range(start + 1, len(lines)) if re.match(r"##\s", lines[k])), len(lines))
    return start, end


def table(lines, name, columns):
    """The number of the ruler line under the table header and of the first line after the table."""
    start, end = section(lines, name)
    for k in range(start + 1, end - 1):
        if lines[k].startswith("|") and re.fullmatch(r"\|[\s:|-]+\|", lines[k + 1].strip()):
            found = len(split_row(lines[k]))
            if found != columns:
                raise RecordError(t(f'the table in "{name}" has {found} columns, not {columns}: edit it by hand',
                                    f"в таблице «{name}» {found} столбцов, а не {columns}: править вручную"))
            after = k + 2
            while after < end and lines[after].startswith("|"):
                after += 1
            return k + 1, after
    raise RecordError(t(f'there is no table in section "{name}"', f"в разделе «{name}» нет таблицы"))


def parts_place(lines, start, end, words):
    """The line where the table of parts begins inside a section (its title, or its header where there is no title), or None."""
    return next((k for k in range(start + 1, end) if lines[k].startswith(words.parts_start)), None)


def find_rows(lines, name, columns, piece):
    ruler, after = table(lines, name, columns)
    # The record has backticks, the command usually has not
    plain = lambda s: s.replace("`", "").lower()
    return [k for k in range(ruler + 1, after) if plain(piece) in plain(split_row(lines[k])[0])]


def put_reading(lines, words, point, reading, column, date):
    rows = find_rows(lines, words.measurements, 6, point)
    if not rows:
        raise RecordError(t(f'there is no point "{point}" in the table of measurements: add it with --measure',
                            f"точки «{point}» в таблице замеров нет: добавить через --measure"))
    free = [k for k in rows if split_row(lines[k])[column] in words.empty]
    if len(free) != 1:
        shown = "\n  ".join(lines[k] for k in rows)
        raise RecordError(t(f'point "{point}": {len(free)} free rows, one is needed. An old reading is never replaced. Rows:\n  {shown}',
                            f"точка «{point}»: свободных строк {len(free)}, нужна одна. Старое число не заменяю. Строки:\n  {shown}"))
    cells = split_row(lines[free[0]])
    cells[column] = f"{reading} ({date})"
    lines[free[0]] = join_row(cells)


def split_value(text, most, least):
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", text)]
    if not least <= len(cells) <= most:
        raise RecordError(t(f'"{text}" has {len(cells)} parts, {least} to {most} are needed, divided by |',
                            f"в «{text}» частей {len(cells)}, нужно от {least} до {most}, делить чертой |"))
    return cells + [""] * (most - len(cells))


def edit(text, changes, today):
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.replace("\r\n", "\n").split("\n")
    words = record_language(lines)
    date = words.date(today)
    for option, values in changes:
        if any("\n" in x for x in values):
            raise RecordError(t("a line break inside a change: give every line separately", "перевод строки внутри правки: каждую строку давать отдельно"))
        if option == "--measure":
            cells = split_value(values[0], 6, 4)
            cells[4] = words.waiting if cells[4] in ("", RUSSIAN.waiting, ENGLISH.waiting) else f"{cells[4]} ({date})"
            cells[5] = cells[5] or words.dash
            _, after = table(lines, words.measurements, 6)
            lines.insert(after, join_row(cells))
        elif option in ("--number", "--donor"):
            put_reading(lines, words, values[0], values[1], 4 if option == "--number" else 5, date)
        elif option == "--theory":
            cells = split_value(values[0], 3, 1)
            _, after = table(lines, words.theories, 3)
            lines.insert(after, join_row([cells[0], cells[1] or words.dash, cells[2] or words.testing]))
        elif option == "--theory-result":
            rows = find_rows(lines, words.theories, 3, values[0])
            if len(rows) != 1:
                raise RecordError(t(f'theory "{values[0]}": {len(rows)} rows, one is needed', f"версия «{values[0]}»: строк {len(rows)}, нужна одна"))
            cells = split_row(lines[rows[0]])
            cells[2] = values[1]
            lines[rows[0]] = join_row(cells)
        elif option == "--field":
            rows = [k for k, s in enumerate(lines) if (m := re.match(r"- \*\*(.+?):\*\*", s)) and m[1].lower().startswith(values[0].lower())]
            if len(rows) != 1:
                raise RecordError(t(f'field "{values[0]}": {len(rows)} lines, one is needed', f"поле «{values[0]}»: строк {len(rows)}, нужна одна"))
            k = rows[0]
            if k + 1 < len(lines) and re.match(r"\s+\S", lines[k + 1]):
                raise RecordError(t(f'field "{values[0]}" takes several lines: edit it by hand', f"поле «{values[0]}» занимает несколько строк: править вручную"))
            lines[k] = re.match(r"- \*\*.+?:\*\*", lines[k])[0] + " " + values[1]
        elif option == "--line":
            start, end = section(lines, values[0])
            end = parts_place(lines, start, end, words) or end
            while end - 1 > start and not lines[end - 1].strip():
                end -= 1
            # An empty section of the template: a dash or a hint in angle brackets
            if end - 1 > start and re.fullmatch(words.placeholder, lines[end - 1].strip()):
                lines[end - 1] = "- " + values[1]
            else:
                if end - 1 == start or not re.match(r"(- |\s+\S)", lines[end - 1]):
                    lines.insert(end, "")
                    end += 1
                lines.insert(end, "- " + values[1])
        elif option == "--part":
            columns = len(words.parts_header)
            cells = split_value(values[0], columns, words.parts_required)
            cells[words.parts_source] = cells[words.parts_source] or words.source_unknown
            cells = [c or words.dash if i > words.parts_source else c for i, c in enumerate(cells)]
            start, end = section(lines, words.done)
            place = parts_place(lines, start, end, words)
            if place is None:                                         # the table was removed as not needed: put it back
                while end - 1 > start and not lines[end - 1].strip():
                    end -= 1
                lines[end:end] = ["", *words.parts_title, join_row(words.parts_header), "|" + "---|" * columns]
            elif words.parts_hint and words.parts_hint in lines[place]:
                lines[place] = words.parts_title[0]
            _, after = table(lines, words.done, columns)
            lines.insert(after, join_row(cells))
    header_end = next((k for k in range(1, len(lines)) if lines[k] == "---"), 0)
    for k in range(header_end):
        if lines[k].startswith("updated:"):
            lines[k] = f"updated: {today:%Y-%m-%d}"
    return newline.join(lines)


def repairs_folder(root=ROOT):
    """The folder of records: from workshop.json, without it the one that exists."""
    try:
        named = json.loads((root / "workshop.json").read_text(encoding="utf-8-sig"))["folders"]["repairs"]
        if named and isinstance(named, str):
            return root / named
    except (OSError, ValueError, KeyError, TypeError):
        pass
    names = ("ремонты", "repairs") if RU else ("repairs", "ремонты")
    return next((root / n for n in names if (root / n).is_dir()), root / names[0])


def find_record(piece, folder):
    found = [p for p in sorted(folder.glob("*.md")) if piece.lower() in p.name.lower() and p.name not in NOT_RECORDS]
    if len(found) != 1:
        names = "; ".join(p.name for p in found)
        raise RecordError(t(f'records with "{piece}" in the name: {len(found)}, one is needed: {names}', f"записей с «{piece}» в имени {len(found)}, нужна одна: {names}"))
    return found[0]


def main(argv, folder=None):
    argv = english(argv, RUSSIAN_OPTIONS)
    if not argv or argv[0] in ("-h", "--help"):
        print(t(__doc__, HELP_RU))
        return 0 if argv else 2
    if len(argv) < 2:
        print(t("a part of the record's name and the changes are needed, see --help", "нужны часть имени записи и правки, порядок — в начале скрипта"))
        return 2
    dry_run = "--dry-run" in argv
    argv = [a for a in argv if a != "--dry-run"]
    try:
        file = find_record(argv[0], folder or repairs_folder())
        changes, i = [], 1
        while i < len(argv):
            count = VALUES.get(argv[i])
            if count is None:
                raise RecordError(t(f'unknown option "{argv[i]}": ', f"не знаю «{argv[i]}»: ") + " ".join(VALUES))
            values = argv[i + 1:i + 1 + count]
            if len(values) != count or any(x in VALUES for x in values):
                raise RecordError(t(f"values needed after {argv[i]}: {count}", f"после {argv[i]} нужно значений: {count}"))
            changes.append((argv[i], values))
            i += 1 + count
        if not changes:
            raise RecordError(t("no changes given", "правок нет"))
        before = file.read_bytes().decode("utf-8")
        after = edit(before, changes, datetime.date.today())
    except RecordError as e:
        print(t("NOT WRITTEN:", "НЕ ЗАПИСАНО:"), e)
        return 1
    old_lines = set(before.replace("\r\n", "\n").split("\n"))
    new_lines = [s for s in after.replace("\r\n", "\n").split("\n") if s and s not in old_lines]
    if not dry_run:
        temporary = file.with_suffix(".md.tmp")
        temporary.write_bytes(after.encode("utf-8"))
        os.replace(temporary, file)
    print((t("DRY RUN, not written: ", "ПРОБА, не записано: ") if dry_run else t("written: ", "записано: ")) + file.name)
    for s in new_lines:
        if not s.startswith("updated:"):
            print("  " + s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
