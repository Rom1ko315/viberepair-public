"""Checks record.py and cutout.py in a temporary folder. Real records are not touched; the record templates, Russian and English,
are read to make sure that the tables the script looks for are still there.
  python -I -X utf8 tools/test_record_and_cutout.py     the last line must say: failed 0 (with errors the exit code is 1)
Checks of schematic sheets need Poppler and pypdf. Without them those checks are skipped, and the script says how many."""
import contextlib
import datetime
import importlib.util
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                                         # with -I the folder of the script is not in the path
import cutout  # noqa: E402
import poppler  # noqa: E402
import record  # noqa: E402
from lang import t  # noqa: E402

TODAY = datetime.date.today()
CYRILLIC = re.compile("[\u0400-\u04ff]")
total = failed = 0
skipped = {}                                                          # reason: how many checks


def check(name, condition):
    global total, failed
    total += 1
    if not condition:
        failed += 1
        print(t("WRONG:", "НЕ ТАК:"), name)


def skip(reason, count=1):
    skipped[reason] = skipped.get(reason, 0) + count


def run_record(folder, *args):
    with contextlib.redirect_stdout(io.StringIO()) as output:
        code = record.main(list(args), folder)
    return code, output.getvalue()


def run_cutout(*args):
    return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(HERE / "cutout.py"), *map(str, args)], capture_output=True, text=True, encoding="utf-8")


# The same checks for a record in each language: what to type and what must appear in the file
RUSSIAN = SimpleNamespace(
    name="ru", places=("kit/templates/ru/ремонты/_ШАБЛОН.md", "ремонты/_ШАБЛОН.md"), template="_ШАБЛОН", words=record.RUSSIAN, date=f"{TODAY:%d.%m}",
    measure="PR300, верхний конец|`CHG_VIN`|блок подключён, В|20 В", measured="| PR300, верхний конец | `CHG_VIN` | блок подключён, В | 20 В | ждём | — |",
    theory="КЗ на B+", theory_piece="КЗ", tested="| КЗ на B+ | — | проверяем |", disproved="опровергнута", disproved_row="| КЗ на B+ | — | опровергнута |",
    result="Итог", removed="Сейчас снято", removed_line="- **Сейчас снято / изменено на платах:** с донора снята PU300\n", removed_text="с донора снята PU300",
    done="Что сделано", after="После ремонта", hint="<замеры и проверка", item="перепаяна PU300", second="второй пункт", cool="нагрева нет",
    parts_start="**Детали**", parts_after="**Детали:**\n\n",
    parts=("ISL88738|PU300|1", "AP22850|U22|1|первая плата|стала донором"),
    parts_rows="|---|---|---|---|---|\n| ISL88738 | PU300 | 1 | не записано | — |\n| AP22850 | U22 | 1 | первая плата | стала донором |\n\n## После",
    part_row="| ISL88738 | PU300 | 1 | не записано | — |\n\n## После", part_short="ISL88738|PU300", part_long="1|2|3|4|5|6",
    readings=("19,8 В", "20 В"), readings_row="| 20 В | 19,8 В ({0}) | 20 В ({0}) |", ohms="Ом", dash="—")
ENGLISH = SimpleNamespace(
    name="en", places=("kit/templates/en/repairs/_TEMPLATE.md", "repairs/_TEMPLATE.md"), template="_TEMPLATE", words=record.ENGLISH,
    date=f"{TODAY.day} {'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[TODAY.month - 1]}",
    measure="PR300, upper end|`CHG_VIN`|supply connected, V|20 V", measured="| PR300, upper end | `CHG_VIN` | supply connected, V | 20 V | waiting | - |",
    theory="short on B+", theory_piece="short", tested="| short on B+ | - | testing |", disproved="disproved", disproved_row="| short on B+ | - | disproved |",
    result="Result", removed="Removed or changed", removed_line="- **Removed or changed on the boards right now:** PU300 taken off the donor\n", removed_text="PU300 taken off the donor",
    done="What was done", after="After the repair", hint="<voltages, heat", item="PU300 resoldered", second="second item", cool="no heating",
    parts_start="| Part: marking |", parts_after="",
    parts=("ISL88738|PU300", "AP22850|U22|the first board"),
    parts_rows="|---|---|---|\n| ISL88738 | PU300 | not recorded |\n| AP22850 | U22 | the first board |\n\n## After",
    part_row="| ISL88738 | PU300 | not recorded |\n\n## After", part_short="ISL88738", part_long="1|2|3|4",
    readings=("19.8 V", "20 V"), readings_row="| 20 V | 19.8 V ({0}) | 20 V ({0}) |", ohms="ohms", dash="-")


def record_checks(folder, w, template, newline):
    """All the checks of record.py on one template with one kind of line breaks."""
    def check_record(name, condition):
        check(f"{w.name}, {'CRLF' if newline != chr(10) else 'LF'}: {name}", condition)

    def run(*args):
        return run_record(folder, *args)

    file = folder / "2026-01-01_Проба.md"
    file.write_bytes(template.replace("\n", newline).encode("utf-8"))
    text = lambda: file.read_bytes().decode("utf-8").replace("\r\n", "\n")
    header = record.join_row(w.words.parts_header)
    code, _ = run("Проба", "--measure", w.measure, "--theory", w.theory, "--field", w.result, "ok so far", "--line", w.done, w.item, "--line", w.after, w.cool)
    check_record("five changes at once", code == 0)
    check_record("the new measurement waits for a reading", w.measured in text())
    check_record("theory", w.tested in text())
    check_record("field", f"- **{w.result}:** ok so far\n" in text())
    check_record("item of a section", f"- {w.item}" in text())
    check_record("the item is above the table of parts", text().index(f"- {w.item}") < text().index(w.parts_start) and f"\n\n{w.parts_start}" in text())
    run("Проба", "--line", w.done, w.second)
    check_record("the second item right under the first", f"- {w.item}\n- {w.second}\n\n{w.parts_start}" in text())
    code, _ = run("Проба", "--part", w.parts[0], "--part", w.parts[1])
    check_record("rows of parts", code == 0 and w.parts_rows in text())
    check_record("the hint about removing the table is gone", w.parts_after in text() and "таблицу убрать" not in text())
    code, _ = run("Проба", "--field", w.removed, w.removed_text)
    check_record("what is off the boards", code == 0 and w.removed_line in text())
    with_table = file.read_bytes()
    start, end = text().index(w.parts_after + header), text().index(f"## {w.after}")
    file.write_bytes((text()[:start] + text()[end:]).replace("\n", newline).encode("utf-8"))
    removed = header not in text()
    code, _ = run("Проба", "--part", w.parts[0])
    check_record("the table was removed and is back", removed and code == 0 and f"- {w.second}\n\n{w.parts_after}{header}\n" in text() and w.part_row in text())
    check_record("the header of the table is the one in the template", header in template)
    file.write_bytes(with_table)
    check_record("the hint of the template is replaced", f"- {w.cool}" in text() and w.hint in template and w.hint not in text())
    check_record("date of the change", f"updated: {TODAY:%Y-%m-%d}" in text())
    check_record("line breaks are kept", (b"\r\n" in file.read_bytes()) == (newline == "\r\n") and b"\r\r" not in file.read_bytes())
    code, _ = run("Проба", "--number", "PR300", w.readings[0], "--donor", "PR300", w.readings[1], "--theory-result", w.theory_piece, w.disproved)
    check_record("reading and healthy board", code == 0 and w.readings_row.format(w.date) in text())
    check_record("outcome of a theory", w.disproved_row in text())
    before = text()
    for name, args in {
        "an old reading is not overwritten": ("Проба", "--number", "PR300", "5"),
        "no such point": ("Проба", "--number", "PR999", "5"),
        "the second change is bad, the first is not written": ("Проба", "--line", w.done, "extra", "--number", "PR999", "1"),
        "unknown option": ("Проба", "--delete", "x"),
        "a value is missing": ("Проба", "--number", "PR300"),
        "an option instead of a value": ("Проба", "--number", "PR300", "--donor", "PR300", "1"),
        "no such section": ("Проба", "--line", "Nothing like this", "x"),
        "too many columns": ("Проба", "--measure", "1|2|3|4|5|6|7"),
        "a part with too little": ("Проба", "--part", w.part_short),
        "a part with too much": ("Проба", "--part", w.part_long),
        "a line break": ("Проба", "--line", w.done, "a\nb"),
        "no such record": ("Другая", "--field", w.result, "x"),
        "the template is not touched": (w.template, "--field", w.result, "x"),
    }.items():
        code, output = run(*args)
        check_record(name, code == 1 and t("NOT WRITTEN", "НЕ ЗАПИСАНО") in output and text() == before)
    code, output = run("Проба", "--field", w.result, "ready", "--dry-run")
    check_record("a dry run does not write", code == 0 and t("DRY RUN", "ПРОБА") in output and text() == before)
    run("Проба", "--measure", f"PQ1|x|{w.ohms}|{w.dash}", "--measure", f"PQ1|x|V|{w.dash}")
    code, _ = run("Проба", "--number", "PQ1", "1")
    check_record("two points that look alike: no guessing", code == 1)
    code, _ = run("Проба", "--measure", f"PQ2|a\\|b|{w.ohms}|{w.dash}|3 {w.ohms}")
    check_record("a bar inside a cell", code == 0 and f"| PQ2 | a\\|b | {w.ohms} | {w.dash} | 3 {w.ohms} ({w.date}) | {w.dash} |" in text())
    if w is ENGLISH:
        check_record("nothing Russian got into an English record", not CYRILLIC.search(text()))
    else:
        check_record("nothing English got into a Russian record", not re.search("waiting|testing|not recorded", text()))

    # The former Russian options do the same as the English ones
    commands = (["--measure", w.measure, "--theory", w.theory, "--field", w.result, "x", "--line", w.done, w.item, "--part", w.parts[1]],
                ["--number", "PR300", "1", "--donor", "PR300", "2", "--theory-result", w.theory_piece, w.disproved])
    russian = {new: old for old, new in record.RUSSIAN_OPTIONS.items()}
    results = []
    for names in ({}, russian):
        file.write_bytes(template.encode("utf-8"))
        codes = [run("Проба", *(names.get(a, a) for a in command))[0] for command in commands]
        results.append((codes, text()))
    check_record("the Russian options do the same", results[0] == results[1] and results[0][0] == [0, 0] and results[0][1] != template)
    code, output = run("Проба", "--поле", w.result, "ready", "--проба")
    check_record("the Russian dry run does not write", code == 0 and t("DRY RUN", "ПРОБА") in output and text() == results[1][1])


with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary)
    done_checks, missing = 0, []
    for w in (RUSSIAN, ENGLISH):
        place = next((p for p in (HERE.parent / x for x in w.places) if p.exists()), None)
        if place is None:                                             # a workshop has the template of its own language only
            missing.append(w.name)
            continue
        count = total
        for newline in ("\n", "\r\n"):
            record_checks(folder, w, place.read_bytes().decode("utf-8").replace("\r\n", "\n"), newline)
        done_checks = total - count
    check("there is a record template", done_checks > 0)
    for name in missing:
        skip(t(f"no record template in this language here: {name}", f"здесь нет шаблона записи на этом языке: {name}"), done_checks)

    (folder / "2026-01-02_Проба.md").write_text("x", encoding="utf-8")
    check("two records with the same name", run_record(folder, "Проба", "--field", RUSSIAN.result, "x")[0] == 1)

    check("language of a record: a few headings are enough", record.record_language(["## Замеры", "## Notes"]) is record.RUSSIAN
          and record.record_language(["## Measurements", "## Заметки"]) is record.ENGLISH)
    check("language of a record without known headings", record.record_language(["## Заметки"]) is record.RUSSIAN and record.record_language(["## Notes"]) is record.ENGLISH)

    # Where the records are
    shop = folder / "shop"
    (shop / "ремонты").mkdir(parents=True)
    check("the folder of records: the one that exists, Russian", record.repairs_folder(shop) == shop / "ремонты")
    (shop / "ремонты").rmdir()
    (shop / "repairs").mkdir()
    check("the folder of records: the one that exists, English", record.repairs_folder(shop) == shop / "repairs")
    (shop / "workshop.json").write_text(json.dumps({"folders": {"repairs": "my records"}}), encoding="utf-8-sig")
    check("the folder of records: from workshop.json", record.repairs_folder(shop) == shop / "my records")

    original, piece = folder / "фото.png", folder / "к.png"
    Image.new("RGB", (2000, 1500), "gray").save(original)
    content = original.read_bytes()
    answer = run_cutout("photo", original, "--area", "500,500,500,400", "--mark", "600,600,point", "--grid", "--out", piece)
    with Image.open(piece) as image:
        check("size of the piece", answer.returncode == 0 and image.size == (1000, 800))
        red = image.getpixel((200 - 23, 200)) if image.size == (1000, 800) else None
        check("the mark is in its place", red is not None and red[0] > 180 and red[1] < 60)
    english_piece = piece.read_bytes()
    piece.unlink()
    answer = run_cutout("фото", original, "--область", "500,500,500,400", "--метка", "600,600,point", "--сетка", "--в", piece)
    check("the Russian command and options do the same", answer.returncode == 0 and piece.exists() and piece.read_bytes() == english_piece)
    check("a mark outside the piece is refused", run_cutout("photo", original, "--area", "0,0,100,100", "--mark", "600,600,point", "--out", piece).returncode != 0)
    check("an area outside the photo is refused", run_cutout("photo", original, "--area", "5000,0,100,100", "--out", piece).returncode != 0)
    check("the original is not overwritten", run_cutout("photo", original, "--out", original).returncode != 0 and original.read_bytes() == content)
    run_cutout("photo", original, "--out", piece)
    with Image.open(piece) as image:
        check("a large photo is shrunk", max(image.size) == 1000)

    # Sheets. Poppler is looked up the same way as in the script
    programs = []
    for name in ("pdftotext", "pdfinfo", "pdftoppm"):
        with contextlib.suppress(SystemExit):
            programs.append(poppler.program(name))
    lacking = [] if programs else ["Poppler"]
    if importlib.util.find_spec("pypdf") is None:
        lacking.append("pypdf")
    no_sheets = t("not installed: ", "не установлено: ") + ", ".join(lacking) if lacking else ""

    # A sheet rotated by 90°: red on one side, blue on the other, both edges must remain
    if not no_sheets:
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
        image = Image.new("RGB", (600, 800), "white")
        image.paste("red", (0, 700, 600, 800))
        image.paste("blue", (0, 0, 600, 100))
        image.save(folder / "picture.pdf", resolution=72)
    for rotation, size in ((0, (750, 1000)), (90, (1000, 750))):
        if no_sheets:
            skip(no_sheets)
            continue
        writer = PdfWriter()
        writer.add_page(PdfReader(folder / "picture.pdf").pages[0].rotate(rotation))
        writer.write(folder / "rotated.pdf")
        answer = run_cutout("sheet", folder / "rotated.pdf", 1, "--area", "0,0,99999,99999", "--out", piece)
        with Image.open(piece) as image:
            colours = {image.getpixel((20, 20)), image.getpixel((image.width - 20, image.height - 20))}
            check(f"the whole sheet, rotation {rotation}", answer.returncode == 0 and image.size == size and len(colours) == 2 and (255, 255, 255) not in colours)

    # A sheet with text: the part is on a red field, the piece cut out around it must be red at any rotation
    for rotation in (0, 90, 180, 270):
        if no_sheets:
            skip(no_sheets, 2)
            continue
        writer = PdfWriter()
        page = writer.add_blank_page(600, 800)
        stream = DecodedStreamObject()
        stream.set_data(b"1 0 0 rg 60 580 140 140 re f 0 g BT /F 10 Tf 120 650 Td (@R30) Tj ET BT /F 10 Tf 400 200 Td (PR300) Tj ET BT /F 10 Tf 400 300 Td (PU101) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(stream)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F"): font})})
        page.rotate(rotation)
        writer.write(folder / "text.pdf")
        piece.unlink(missing_ok=True)
        answer = run_cutout("sheet", folder / "text.pdf", 1, "--find", "R30", "--margin", "40", "--out", piece)
        check(f"the piece around @R30, rotation {rotation}: it says what was taken", answer.returncode == 0 and "@R30" in answer.stdout and "PR300" not in answer.stdout)
        if answer.returncode == 0:
            with Image.open(piece) as image:
                corners = ((5, 5), (image.width - 6, 5), (5, image.height - 6), (image.width - 6, image.height - 6))
                check(f"the piece is in its place, rotation {rotation}", all(image.getpixel(z)[0] > 200 and image.getpixel(z)[1] < 60 for z in corners))
    if no_sheets:
        skip(no_sheets, 2)
    else:
        piece.unlink(missing_ok=True)
        answer = run_cutout("sheet", folder / "text.pdf", 1, "--find", "U1", "--out", piece)
        check("the part is not on the sheet: a refusal, not PU101", answer.returncode != 0 and not piece.exists())
        answer = run_cutout("лист", folder / "text.pdf", 1, "--найти", "PR300", "--номер", "1", "--поле", "40", "--ширина", "500", "--в", piece)
        check("the Russian command for a sheet", answer.returncode == 0 and piece.exists())

    def matched(target, *names):
        words, warning = cutout.match(target, [(x, 0, 0, 0, 0) for x in names])
        return [w[0] for w in words], bool(warning)

    for target, names, expected in (
        ("PR300", ("PR300", "@PR300", "PR3001"), (["PR300"], False)),
        ("r30", ("PR300", "R301", "R30_SP", "XR30"), ([], True)),
        ("U1", ("PU101", "U10", "U1_VDD", "I2C_IRQ1_N"), ([], True)),
        ("R30", ("*R30", "EMC@R30", "R30/R31", "(R30)"), (["*R30", "EMC@R30", "R30/R31", "(R30)"], True)),
        ("UC1", ("UC1A", "UC1B", "UC10", "PUC1A"), (["UC1A", "UC1B"], True)),
        ("SLP_S4#", ("SIO_SLP_S4#", "SLP_S3#"), (["SIO_SLP_S4#"], True)),
        ("+3VS", ("+3VS", "+3VS_SSD"), (["+3VS"], False)),
    ):
        check(f"search on a sheet: {target} among {names}", matched(target, *names) == expected)

check("Poppler: the newest version is taken", poppler.version("a/poppler-26.10.1/b") > poppler.version("a/poppler-26.09.0/b") > poppler.version("a/poppler-9.1/b"))
if programs:
    check("Poppler: all three programs are there", len(programs) == 3 and all(Path(x).exists() for x in programs))
else:
    skip(t("not installed: ", "не установлено: ") + "Poppler")

for reason, count in skipped.items():
    print(t(f"skipped {count}: {reason}", f"пропущено {count}: {reason}"))
print(t(f"checks {total}, failed {failed}", f"проверок {total}, ошибок {failed}"))
sys.exit(1 if failed else 0)
