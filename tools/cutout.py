"""Cuts the needed piece out of a schematic sheet or a photo of a board and labels a point on it. The piece is small: a picture of
1000 pixels takes several times less room in a conversation with an agent than the whole sheet.

A schematic sheet, the piece around a part or a net:
  python -I -X utf8 tools/cutout.py sheet <schematic.pdf> <page> --find PR300 --out piece.png
  --margin 170              how many points of the sheet to take around it (72 points are an inch)
  --area x,y,width,height   in points, instead of --find
  --number 2                which one to take when the word is on the sheet several times
  A part is looked up exactly: R30 is R30 and @R30, but not PR300; if it is not on the sheet, the script refuses. A net (a name with
  "_", "+", "#" or without digits) may be given by a part of its name, then the script says what it really took.
  If the sheet has no text, look at the whole of it: --area 0,0,99999,99999
A photo of a board:
  python -I -X utf8 tools/cutout.py photo <photo> --area x,y,width,height --out piece.png
  --mark "x,y,label"        a red circle and a label; --neighbour "x,y,label" is a blue label. Coordinates are those of the original photo
  --grid                    coordinates of the original photo along the edges, to help place a mark
Both: --width 1000 is the longer side of the finished picture, do not go over 1500 without need.

It does not recognise anything in a photo and does not read a scanned sheet: the coordinates of a mark are yours.
Sheets need Poppler, photos do not."""
import argparse
import html
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))             # with -I the folder of the script is not in the path
from lang import english, t  # noqa: E402
from poppler import program  # noqa: E402

HELP_RU = """Вырезать нужный кусок листа схемы или фото платы и подписать точку. Кусок маленький: картинка в 1000 точек занимает
в переписке в несколько раз меньше места, чем лист целиком.

Лист схемы, кусок вокруг детали или цепи:
  python -I -X utf8 tools/cutout.py sheet <схема.pdf> <страница> --find PR300 --out кусок.png
  --margin 170 — сколько пунктов листа взять вокруг (72 пункта — дюйм); вместо --find можно --area x,y,ширина,высота в пунктах
  Деталь ищется точно: R30 — это R30 и @R30, но не PR300; нет её на листе — отказ. Цепь (в имени «_», «+», «#» или нет цифр) можно
  дать частью имени, тогда скрипт пишет, что взял на самом деле. Текста нет — лист смотреть целиком, --area 0,0,99999,99999
Фото платы:
  python -I -X utf8 tools/cutout.py photo <фото> --area x,y,ширина,высота --out кусок.png
  --mark "x,y,подпись"         красный кружок и подпись; --neighbour "x,y,подпись" — синяя подпись. Координаты — исходного фото
  --grid                       координаты исходного фото по краям, чтобы попасть меткой
Общее: --width 1000 — сторона готовой картинки, больше 1500 не делать без нужды.
Прежние русские команды и ключи тоже принимаются."""

Image.MAX_IMAGE_PIXELS = 400_000_000                                  # scans of boards can be 14040×10200
ARIAL = "C:/Windows/Fonts/arialbd.ttf"
FONT = ARIAL if os.path.exists(ARIAL) else "DejaVuSans-Bold.ttf"      # a bare name: Pillow searches the font folders of the system
PART = re.compile(r"[A-Z]{1,6}\d{1,5}")                               # PR300, U1, JNGFF1: the name of a part, not of a net
RUSSIAN_NAMES = {"лист": "sheet", "фото": "photo", "--найти": "--find", "--номер": "--number", "--поле": "--margin", "--метка": "--mark",
                 "--сосед": "--neighbour", "--сетка": "--grid", "--область": "--area", "--ширина": "--width", "--в": "--out"}


def load_font(size):
    """The font for labels. Without Arial and DejaVu, the one built into Pillow: it has no Russian letters."""
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default(size)


def match(target, sheet_words):
    """Which words of the sheet fit, and what to say if it is not the exact name. A wrong part is worse than a refusal: a probe will be put on it."""
    target = target.upper()
    found = [w for w in sheet_words if w[0].upper() == target]
    if found:
        return found, ""
    whole = lambda tail: [w for w in sheet_words if re.search(r"(?<![A-Z0-9_])" + re.escape(target) + tail + r"(?![A-Z0-9_])", w[0].upper())]
    found = whole("")                                                 # @R30, EMC@R30, R30/R31
    if found or not PART.fullmatch(target):
        found = found or [w for w in sheet_words if target in w[0].upper()]
        return found, t("there is no such exact word, a similar one is taken", "точного слова нет, взято похожее")
    return whole("[A-Z]"), t("a piece of the part is taken, the schematic shows it with a letter", "взята часть детали, на схеме она с буквой")   # U1A, U1B are one chip drawn in pieces


def words_of(pdf, page):
    """Words of a sheet with their coordinates in points, and the size of the sheet."""
    answer = subprocess.run([program("pdftotext"), "-f", str(page), "-l", str(page), "-bbox", str(pdf), "-"], capture_output=True)
    if answer.returncode:
        raise SystemExit(t(f"sheet {page} cannot be read: there is no such sheet or file", f"лист {page} не читается: нет такого листа или файла"))
    text = answer.stdout.decode("utf-8", "replace")
    sheet_size = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', text)
    words = [(html.unescape(m[5]), *map(float, m.groups()[:4])) for m in
             re.finditer(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>', text)]
    if not sheet_size:
        raise SystemExit(t(f"there is no sheet {page}, or it cannot be read", f"листа {page} нет или он не читается"))
    width, height = float(sheet_size[1]), float(sheet_size[2])
    # On a rotated sheet the words are given as on the screen, but the size is the one before rotation
    info = subprocess.run([program("pdfinfo"), "-f", str(page), "-l", str(page), str(pdf)], capture_output=True)
    rotation = re.search(rb"rot:\s*(\d+)", info.stdout)
    if rotation and int(rotation[1]) % 180:
        width, height = height, width
    return words, width, height


def parse_area(text):
    numbers = [float(x) for x in text.split(",")]
    if len(numbers) != 4 or numbers[2] <= 0 or numbers[3] <= 0:
        raise SystemExit(t("--area: x,y,width,height", "--area: x,y,ширина,высота"))
    return numbers


def shrink(image, side):
    scale = min(1.0, side / max(image.size))
    return image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.LANCZOS), scale


def save(image, path):
    path = Path(path) if path else Path(tempfile.gettempdir()) / "cutout.png"
    image.save(path)
    print(f"{path}  {image.width}x{image.height}")


def cut_sheet(a):
    words, sheet_width, sheet_height = words_of(a.file, a.page)
    if a.find:
        found, warning = match(a.find, words)
        if not found:
            raise SystemExit(t(f'"{a.find}" is not in the text of sheet {a.page} (words on the sheet: {len(words)}). Try another sheet, or look with your eyes: --area 0,0,99999,99999',
                               f"«{a.find}» в тексте листа {a.page} нет (слов на листе: {len(words)}). Другой лист или смотреть глазами: --area 0,0,99999,99999"))
        if len(found) > 1:
            places = "; ".join(f"{w[0]} {w[1]:.0f},{w[2]:.0f}" for w in found[:12])
            print(t(f'"{a.find}" is on the sheet {len(found)} times, taking No. {a.number}: {places}', f"«{a.find}» на листе {len(found)} раз, беру №{a.number}: {places}"))
        if not 1 <= a.number <= len(found):
            raise SystemExit(t(f"--number must be from 1 to {len(found)}", f"--number от 1 до {len(found)}"))
        name, x0, y0, x1, y1 = found[a.number - 1]
        if warning:
            print(t(f'WARNING, {warning}: looked for "{a.find}", the sheet has "{name}"', f"ВНИМАНИЕ, {warning}: искали «{a.find}», на листе «{name}»"))
        centre_x, centre_y = (x0 + x1) / 2, (y0 + y1) / 2
        x, y, width, height = centre_x - a.margin, centre_y - a.margin * 0.75, a.margin * 2, a.margin * 1.5
    elif a.area:
        x, y, width, height = parse_area(a.area)
    else:
        raise SystemExit(t("--find or --area is needed", "нужно --find или --area"))
    x, y = max(0, x), max(0, y)
    width, height = min(width, sheet_width - x), min(height, sheet_height - y)
    if width <= 0 or height <= 0:
        raise SystemExit(t(f"the area is outside the sheet, the sheet is {sheet_width:.0f}x{sheet_height:.0f} points",
                           f"область мимо листа, лист {sheet_width:.0f}x{sheet_height:.0f} пунктов"))
    dpi = min(600, a.width / max(width, height) * 72)
    scale = dpi / 72
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "sheet"
        subprocess.run([program("pdftoppm"), "-r", f"{dpi:.2f}", "-f", str(a.page), "-l", str(a.page), "-singlefile", "-x", str(int(x * scale)),
                        "-y", str(int(y * scale)), "-W", str(int(width * scale)), "-H", str(int(height * scale)), "-png", str(a.file), str(output)],
                       check=True, capture_output=True)
        with Image.open(str(output) + ".png") as f:
            image = f.convert("RGB")
    save(image, a.out)


def label(draw, x, y, text, colour, font, image_size):
    """A label next to a point, the whole of it inside the picture."""
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    width, height = right - left, bottom - top
    x = min(max(6, x), max(6, image_size[0] - width - 6))
    y = min(max(6, y), max(6, image_size[1] - height - 6))
    draw.rectangle((x - 5, y - 4, x + width + 5, y + height + 5), fill=colour)
    draw.text((x - left, y - top), text, font=font, fill="white")


def cut_photo(a):
    with Image.open(a.file) as f:
        image = ImageOps.exif_transpose(f).convert("RGB")
    full = image.size
    x, y, width, height = parse_area(a.area) if a.area else (0, 0, *image.size)
    x, y = int(max(0, x)), int(max(0, y))
    width, height = int(min(width, full[0] - x)), int(min(height, full[1] - y))
    if width <= 0 or height <= 0:
        raise SystemExit(t(f"the area is outside the photo, the photo is {full[0]}x{full[1]}", f"область мимо фото, фото {full[0]}x{full[1]}"))
    image = image.crop((x, y, x + width, y + height))
    scale = a.width / max(image.size)
    if scale < 1:
        image, scale = shrink(image, a.width)
    elif a.area:  # enlarge a small piece, but not more than four times
        scale = min(scale, 4)
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    else:
        scale = 1
    draw = ImageDraw.Draw(image)
    text_size = max(16, image.width // 42)
    font = load_font(text_size)
    for marks, colour, circle in ((a.neighbour, (0, 90, 200), False), (a.mark, (215, 0, 0), True)):
        for mark in marks or []:
            fields = mark.split(",", 2)
            if len(fields) != 3:
                raise SystemExit(t(f'mark "{mark}": x,y,label is needed', f"метка «{mark}»: нужно x,y,подпись"))
            mark_x, mark_y = (float(fields[0]) - x) * scale, (float(fields[1]) - y) * scale
            if not (0 <= mark_x <= image.width and 0 <= mark_y <= image.height):
                raise SystemExit(t(f'mark "{mark}" is outside the piece: coordinates of the original photo are needed, {full[0]}x{full[1]}',
                                   f"метка «{mark}» вне куска: координаты нужны исходного фото, {full[0]}x{full[1]}"))
            radius = text_size
            if circle:
                draw.ellipse((mark_x - radius, mark_y - radius, mark_x + radius, mark_y + radius), outline=colour, width=max(3, text_size // 6))
            label(draw, mark_x + radius * 1.3, mark_y - radius * 1.9, fields[2].strip(), colour, font, image.size)
    if a.grid:
        small = load_font(13)
        for i in range(1, 10):
            grid_x, grid_y = image.width * i / 10, image.height * i / 10
            draw.line((grid_x, 0, grid_x, 10), fill="yellow", width=2)
            draw.line((0, grid_y, 10, grid_y), fill="yellow", width=2)
            label(draw, grid_x - 14, 12, str(round(x + grid_x / scale)), (60, 60, 60), small, image.size)
            label(draw, 14, grid_y - 7, str(round(y + grid_y / scale)), (60, 60, 60), small, image.size)
    print(t(f"photo {full[0]}x{full[1]}, scale {scale:.2f}", f"фото {full[0]}x{full[1]}, масштаб {scale:.2f}"))
    save(image, a.out)


def main():
    p = argparse.ArgumentParser(description=t(__doc__, HELP_RU), formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = p.add_subparsers(dest="command", required=True)
    sheet = commands.add_parser("sheet", help=t("a piece of a schematic sheet", "кусок листа схемы"))
    sheet.add_argument("file", help=t("the schematic, a PDF", "схема, PDF"))
    sheet.add_argument("page", type=int, help=t("number of the page", "номер страницы"))
    sheet.add_argument("--find", help=t("a part or a net", "деталь или цепь"))
    sheet.add_argument("--number", type=int, default=1, help=t("which one, if there are several", "которая по счёту, если их несколько"))
    sheet.add_argument("--margin", type=float, default=170, help=t("points of the sheet around it", "сколько пунктов листа взять вокруг"))
    photo = commands.add_parser("photo", help=t("a piece of a photo", "кусок фото"))
    photo.add_argument("file", help=t("the photo", "фото"))
    photo.add_argument("--mark", action="append", help=t('"x,y,label": red circle and label', "«x,y,подпись»: красный кружок и подпись"))
    photo.add_argument("--neighbour", action="append", help=t('"x,y,label": blue label', "«x,y,подпись»: синяя подпись"))
    photo.add_argument("--grid", action="store_true", help=t("coordinates along the edges", "координаты по краям"))
    for q in (sheet, photo):
        q.add_argument("--area", help=t("x,y,width,height", "x,y,ширина,высота"))
        q.add_argument("--width", type=int, default=1000, help=t("longer side of the picture, 200 to 3000", "сторона готовой картинки, от 200 до 3000"))
        q.add_argument("--out", help=t("the file to write", "куда записать"))
    if len(sys.argv) < 2:
        p.print_help()
        return 2
    a = p.parse_args(english(sys.argv[1:], RUSSIAN_NAMES))
    if a.out and Path(a.out).exists() and Path(a.out).resolve() == Path(a.file).resolve():
        raise SystemExit(t("--out points at the original itself, it will not be overwritten", "--out указывает на сам исходник, его не затираю"))
    if not 200 <= a.width <= 3000:
        raise SystemExit(t("--width must be from 200 to 3000", "--width от 200 до 3000"))
    cut_sheet(a) if a.command == "sheet" else cut_photo(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
