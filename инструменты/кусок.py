# Вырезать нужный кусок листа схемы или фото платы и подписать точку. Кусок маленький: картинка в 1000 точек занимает
# в переписке в несколько раз меньше места, чем лист целиком.
#
# Лист схемы, кусок вокруг детали или цепи:
#   python -I -X utf8 инструменты\кусок.py лист <схема.pdf> <страница> --найти PR300 --в кусок.png
#   --поле 170 — сколько пунктов листа взять вокруг (72 пункта — дюйм); вместо --найти можно --область x,y,ширина,высота в пунктах
#   Деталь ищется точно: R30 — это R30 и @R30, но не PR300; нет её на листе — отказ. Цепь (в имени «_», «+», «#» или нет цифр) можно
#   дать частью имени, тогда скрипт пишет, что взял на самом деле. Текста нет — лист смотреть целиком, --область 0,0,99999,99999
# Фото платы:
#   python -I -X utf8 инструменты\кусок.py фото <фото> --область x,y,ширина,высота --в кусок.png
#   --метка "x,y,подпись"        красный кружок и подпись; --сосед "x,y,подпись" — синяя подпись. Координаты — исходного фото
#   --сетка                      координаты исходного фото по краям, чтобы попасть меткой
# Общее: --ширина 1000 — сторона готовой картинки, больше 1500 не делать без нужды.
import argparse
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from poppler import программа  # noqa: E402

Image.MAX_IMAGE_PIXELS = 400_000_000                                  # сканы плат бывают 14040×10200
ШРИФТ = "C:/Windows/Fonts/arialbd.ttf"
ДЕТАЛЬ = re.compile(r"[A-Z]{1,6}\d{1,5}")                             # PR300, U1, JNGFF1 — позиция детали, а не имя цепи


def совпали(цель, слова_):
    """Какие слова листа подходят и что сказать, если взято не точное имя. Чужая деталь хуже отказа: по ней поставят щуп."""
    цель = цель.upper()
    есть = [w for w in слова_ if w[0].upper() == цель]
    if есть:
        return есть, ""
    край = lambda хвост: [w for w in слова_ if re.search(r"(?<![A-Z0-9_])" + re.escape(цель) + хвост + r"(?![A-Z0-9_])", w[0].upper())]
    есть = край("")                                                   # @R30, EMC@R30, R30/R31
    if есть or not ДЕТАЛЬ.fullmatch(цель):
        есть = есть or [w for w in слова_ if цель in w[0].upper()]
        return есть, "точного слова нет, взято похожее"
    return край("[A-Z]"), "взята часть детали, на схеме она с буквой"      # U1A, U1B — одна микросхема, нарисованная по частям


def слова(pdf, стр):
    """Слова листа с координатами в пунктах и размер листа."""
    т = subprocess.run([программа("pdftotext"), "-f", str(стр), "-l", str(стр), "-bbox", str(pdf), "-"], capture_output=True)
    if т.returncode:
        raise SystemExit(f"лист {стр} не читается: нет такого листа или файла")
    т = т.stdout.decode("utf-8", "replace")
    лист = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', т)
    сл = [(html.unescape(m[5]), *map(float, m.groups()[:4])) for m in
          re.finditer(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>', т)]
    if not лист:
        raise SystemExit(f"листа {стр} нет или он не читается")
    ш, в = float(лист[1]), float(лист[2])
    # У повёрнутого листа слова даны как на экране, а размер — до поворота
    св = subprocess.run([программа("pdfinfo"), "-f", str(стр), "-l", str(стр), str(pdf)], capture_output=True)
    пов = re.search(rb"rot:\s*(\d+)", св.stdout)
    if пов and int(пов[1]) % 180:
        ш, в = в, ш
    return сл, ш, в


def четыре(s):
    ч = [float(x) for x in s.split(",")]
    if len(ч) != 4 or ч[2] <= 0 or ч[3] <= 0:
        raise SystemExit("--область: x,y,ширина,высота")
    return ч


def ужать(im, сторона):
    k = min(1.0, сторона / max(im.size))
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS), k


def сохранить(im, путь):
    путь = Path(путь) if путь else Path(tempfile.gettempdir()) / "кусок.png"
    im.save(путь)
    print(f"{путь}  {im.width}x{im.height}")


def лист(a):
    сл, ш, в = слова(a.файл, a.страница)
    if a.найти:
        наш, оговорка = совпали(a.найти, сл)
        if not наш:
            raise SystemExit(f"«{a.найти}» в тексте листа {a.страница} нет (слов на листе: {len(сл)}). Другой лист или смотреть глазами: --область 0,0,99999,99999")
        if len(наш) > 1:
            print(f"«{a.найти}» на листе {len(наш)} раз, беру №{a.номер}: " + "; ".join(f"{w[0]} {w[1]:.0f},{w[2]:.0f}" for w in наш[:12]))
        if not 1 <= a.номер <= len(наш):
            raise SystemExit(f"--номер от 1 до {len(наш)}")
        имя, x0, y0, x1, y1 = наш[a.номер - 1]
        if оговорка:
            print(f"ВНИМАНИЕ, {оговорка}: искали «{a.найти}», на листе «{имя}»")
        цx, цy = (x0 + x1) / 2, (y0 + y1) / 2
        x, y, шк, вк = цx - a.поле, цy - a.поле * 0.75, a.поле * 2, a.поле * 1.5
    elif a.область:
        x, y, шк, вк = четыре(a.область)
    else:
        raise SystemExit("нужно --найти или --область")
    x, y = max(0, x), max(0, y)
    шк, вк = min(шк, ш - x), min(вк, в - y)
    if шк <= 0 or вк <= 0:
        raise SystemExit(f"область мимо листа, лист {ш:.0f}x{в:.0f} пунктов")
    т = min(600, a.ширина / max(шк, вк) * 72)
    k = т / 72
    with tempfile.TemporaryDirectory() as врем:
        выход = Path(врем) / "l"
        subprocess.run([программа("pdftoppm"), "-r", f"{т:.2f}", "-f", str(a.страница), "-l", str(a.страница), "-singlefile", "-x", str(int(x * k)),
                        "-y", str(int(y * k)), "-W", str(int(шк * k)), "-H", str(int(вк * k)), "-png", str(a.файл), str(выход)],
                       check=True, capture_output=True)
        with Image.open(str(выход) + ".png") as f:
            im = f.convert("RGB")
    сохранить(im, a.в)


def подпись(d, x, y, текст, цвет, шр, размер):
    """Подпись рядом с точкой, целиком внутри картинки."""
    л, в, п, н = d.textbbox((0, 0), текст, font=шр)
    ш, вс = п - л, н - в
    x = min(max(6, x), max(6, размер[0] - ш - 6))
    y = min(max(6, y), max(6, размер[1] - вс - 6))
    d.rectangle((x - 5, y - 4, x + ш + 5, y + вс + 5), fill=цвет)
    d.text((x - л, y - в), текст, font=шр, fill="white")


def фото(a):
    with Image.open(a.файл) as f:
        im = ImageOps.exif_transpose(f).convert("RGB")
    полн = im.size
    x, y, ш, в = четыре(a.область) if a.область else (0, 0, *im.size)
    x, y = int(max(0, x)), int(max(0, y))
    ш, в = int(min(ш, полн[0] - x)), int(min(в, полн[1] - y))
    if ш <= 0 or в <= 0:
        raise SystemExit(f"область мимо фото, фото {полн[0]}x{полн[1]}")
    im = im.crop((x, y, x + ш, y + в))
    k = a.ширина / max(im.size)
    if k < 1:
        im, k = ужать(im, a.ширина)
    elif a.область:  # маленький кусок увеличить, но не больше чем вчетверо
        k = min(k, 4)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    else:
        k = 1
    d = ImageDraw.Draw(im)
    кегль = max(16, im.width // 42)
    шр = ImageFont.truetype(ШРИФТ, кегль)
    for метки, цвет, круг in ((a.сосед, (0, 90, 200), False), (a.метка, (215, 0, 0), True)):
        for м in метки or []:
            ч = м.split(",", 2)
            if len(ч) != 3:
                raise SystemExit(f"метка «{м}»: нужно x,y,подпись")
            mx, my = (float(ч[0]) - x) * k, (float(ч[1]) - y) * k
            if not (0 <= mx <= im.width and 0 <= my <= im.height):
                raise SystemExit(f"метка «{м}» вне куска: координаты нужны исходного фото, {полн[0]}x{полн[1]}")
            r = кегль
            if круг:
                d.ellipse((mx - r, my - r, mx + r, my + r), outline=цвет, width=max(3, кегль // 6))
            подпись(d, mx + r * 1.3, my - r * 1.9, ч[2].strip(), цвет, шр, im.size)
    if a.сетка:
        мш = ImageFont.truetype(ШРИФТ, 13)
        for i in range(1, 10):
            px, py = im.width * i / 10, im.height * i / 10
            d.line((px, 0, px, 10), fill="yellow", width=2)
            d.line((0, py, 10, py), fill="yellow", width=2)
            подпись(d, px - 14, 12, str(round(x + px / k)), (60, 60, 60), мш, im.size)
            подпись(d, 14, py - 7, str(round(y + py / k)), (60, 60, 60), мш, im.size)
    print(f"фото {полн[0]}x{полн[1]}, масштаб {k:.2f}")
    сохранить(im, a.в)


def main():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="что", required=True)
    л = s.add_parser("лист")
    л.add_argument("файл")
    л.add_argument("страница", type=int)
    л.add_argument("--найти")
    л.add_argument("--номер", type=int, default=1)
    л.add_argument("--поле", type=float, default=170)
    ф = s.add_parser("фото")
    ф.add_argument("файл")
    ф.add_argument("--метка", action="append")
    ф.add_argument("--сосед", action="append")
    ф.add_argument("--сетка", action="store_true")
    for q in (л, ф):
        q.add_argument("--область")
        q.add_argument("--ширина", type=int, default=1000)
        q.add_argument("--в")
    a = p.parse_args()
    if a.в and Path(a.в).exists() and Path(a.в).resolve() == Path(a.файл).resolve():
        raise SystemExit("--в указывает на сам исходник, его не затираю")
    if not 200 <= a.ширина <= 3000:
        raise SystemExit("--ширина от 200 до 3000")
    лист(a) if a.что == "лист" else фото(a)


if __name__ == "__main__":
    main()
