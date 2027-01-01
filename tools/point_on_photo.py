"""A measuring point on a photo or a scan of the board: the place comes from the boardview, not from a guess by eye.

1. Fit the photo to the board, once per photo. Anchors are parts or holes seen both on the photo and on the board: x,y of their middle on the photo
  python -I -X utf8 tools/point_on_photo.py fit <photo> --board <board file or NexusBV> --side top|bottom
      --anchor "PU12=2310,1480" --anchor "U3202:1=4100,2250" …   five or more, all over the photo, not in one corner; ":1" is the middle of a pin
  Take the coordinates of the anchors piece by piece: cutout.py photo <photo> --area … --grid. The fit is written next to the photo: <photo>.fit.json
  --board NexusBV takes the board open in the program (.fz, .tvw, .pcb): its .nbv export is written next to the photo. NexusBV:X409JA also checks the name
2. Look with your own eyes that the pins of the board lie on the pads
  python -I -X utf8 tools/point_on_photo.py overlay <photo> --around U3202 --out check.png
3. Show the point: on the left the whole photo with a frame, on the right a close-up with a circle and labels
  python -I -X utf8 tools/point_on_photo.py point <photo> PR245 2 [--neighbour PU12 …] [--margin 7] [--net NAME] --out point.png
      --margin is millimetres around the point

If it does not fit (the error is over 1 mm), there is no fit and no point is placed. Another side, no such part or pin, another net — a refusal.
Writes only into the project folder and the temporary one: copy a photo from a library or an archive into the repair folder first."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_file  # noqa: E402
from cutout import label, load_font  # noqa: E402
from lang import t, english  # noqa: E402

Image.MAX_IMAGE_PIXELS = 400_000_000                                  # board scans can be 14040×10200
MIL = 0.0254                                                          # millimetres in a mil
REFUSE, GOOD = 1.0, 0.4                                               # mm: beyond the first it is not a fit; up to the second small 0402 parts cannot be mixed up
NEXUS = "NexusBV"
RED, BLUE = (215, 0, 0), (0, 90, 200)
COMMANDS = {"привязать": "fit", "наложить": "overlay", "точка": "point", "--борда": "--board", "--сторона": "--side", "--опора": "--anchor",
            "--сосед": "--neighbour", "--поле": "--margin", "--цепь": "--net", "--в": "--out", "--около": "--around"}
SIDES = {"верх": board_file.TOP, "низ": board_file.BOTTOM}
FIT, OLD_FIT = ".fit.json", ".привязка.json"
# fit files written before the translation have Russian keys
OLD_KEYS = {"размер": "size", "борда": "board", "сторона": "side", "вид": "kind", "ошибка_мм": "error_mm", "матрица": "matrix", "опоры": "anchors",
            "деталь": "part", "вывод": "pin", "фото": "photo"}


HELP_RU = """Точка замера на фото или скане платы: место берётся из борды, а не на глаз.

1. Привязать фото к борде, один раз на фото. Опоры — детали или отверстия, которые видно и на фото, и на борде: x,y их середины на фото
  python -I -X utf8 tools/point_on_photo.py fit <фото> --board <файл борды или NexusBV> --side top|bottom
      --anchor "PU12=2310,1480" --anchor "U3202:1=4100,2250" …   пять и больше, по всему фото, а не в одном углу; «:1» — середина вывода
  Координаты опор снимать кусками: cutout.py photo <фото> --area … --grid. Привязка ложится рядом с фото: <фото>.fit.json
  --board NexusBV — взять борду, открытую в программе (.fz, .tvw, .pcb): её экспорт .nbv ляжет рядом с фото. NexusBV:X409JA — и сверить имя
2. Посмотреть глазами, что контакты борды легли на площадки
  python -I -X utf8 tools/point_on_photo.py overlay <фото> --around U3202 --out проверка.png
3. Показать точку: слева всё фото с рамкой, справа крупно с кружком и подписями
  python -I -X utf8 tools/point_on_photo.py point <фото> PR245 2 [--neighbour PU12 …] [--margin 7] [--net ИМЯ] --out точка.png
      --margin — миллиметров вокруг точки

Не сошлось (ошибка больше 1 мм) — привязки нет и точку не ставит. Другая сторона, нет детали или вывода, чужая цепь — отказ.
Пишет только в папку проекта и временную: фото из библиотеки или выгрузок сначала скопировать в папку ремонта."""


class PointError(Exception):
    pass


# ---------------------------------------------------------------- transformation board → photo
def affine(A, B):
    """Shift, rotation, stretching: a scan or a shot strictly from above."""
    M = np.linalg.lstsq(np.c_[A, np.ones(len(A))], B, rcond=None)[0]
    return np.vstack([M.T, [0, 0, 1]])


def perspective(A, B):
    """With perspective: a photo from a phone."""
    def normalize(P):
        center, scale = P.mean(0), np.sqrt(2) / max(np.hypot(*(P - P.mean(0)).T).mean(), 1e-9)
        return np.array([[scale, 0, -scale * center[0]], [0, scale, -scale * center[1]], [0, 0, 1]])
    Ta, Tb = normalize(A), normalize(B)
    a, b = transform(Ta, A), transform(Tb, B)
    rows = []
    for (x, y), (u, v) in zip(a, b):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    H = np.linalg.inv(Tb) @ np.linalg.svd(np.array(rows))[2][-1].reshape(3, 3) @ Ta
    return H / H[2, 2]


def transform(H, P):
    q = np.c_[np.atleast_2d(P), np.ones(len(np.atleast_2d(P)))] @ np.asarray(H).T
    return q[:, :2] / q[:, 2:]


def pixels_per_mil(H, point):
    point = np.asarray(point, float)
    o = transform(H, [point, point + [10, 0], point + [0, 10]])
    return (np.hypot(*(o[1] - o[0])) + np.hypot(*(o[2] - o[0]))) / 20


def leave_one_out(method, A, B):
    """The honest error: guess every anchor from the others, millimetres."""
    errors = []
    for i in range(len(A)):
        rest = [k for k in range(len(A)) if k != i]
        H = method(A[rest], B[rest])
        errors.append(np.hypot(*(transform(H, A[i])[0] - B[i])) / max(pixels_per_mil(H, A[i]), 1e-9) * MIL)
    return np.array(errors)


def best_fit(A, B):
    """(kind, matrix, error of every anchor in mm). Perspective is taken only if it is clearly more accurate."""
    spread = np.linalg.svd(A - A.mean(0), compute_uv=False)
    if spread[1] < 0.15 * spread[0]:
        raise PointError(t("the anchors are almost on one line: more are needed away from it", "опоры стоят почти на одной линии: нужны ещё в стороне от неё"))
    methods = [("flat", affine)] + ([("perspective", perspective)] if len(A) >= 6 else [])
    fits = [(kind, f(A, B), leave_one_out(f, A, B)) for kind, f in methods]
    return fits[1] if len(fits) > 1 and fits[1][2].max() < 0.7 * fits[0][2].max() else fits[0]


# ---------------------------------------------------------------- files
def open_photo(path):
    with Image.open(path) as f:
        return ImageOps.exif_transpose(f).convert("RGB")


def checksum(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_writable(path):
    """Only the project and the temporary folder: the script leaves no traces in a library, in archives or on the desktop."""
    path = Path(path).resolve()
    if not any(path.is_relative_to(Path(x).resolve()) for x in (Path(__file__).resolve().parent.parent, tempfile.gettempdir())):
        raise PointError(t(f"I write only into the project folder and the temporary one, not into {path.parent}: copy the photo into the repair folder first",
                           f"пишу только в папку проекта и временную, а не в {path.parent}: фото сначала скопировать в папку ремонта"))


def load_fit(photo):
    path = next((p for p in (Path(str(photo) + FIT), Path(str(photo) + OLD_FIT)) if p.exists()), None)
    if not path:
        raise PointError(t("the photo is not fitted to the board: run \"fit\" first", "фото не привязано к борде: сначала «fit»"))
    fit_data = json.loads(path.read_text(encoding="utf-8"), object_hook=lambda d: {OLD_KEYS.get(k, k): v for k, v in d.items()})
    fit_data["side"] = SIDES.get(fit_data["side"], fit_data["side"])
    if fit_data["sha256"] != checksum(photo):
        raise PointError(t("the photo has changed since the fit: fit it again", "фото изменилось после привязки: привязать заново"))
    return fit_data


def places(board_path, requests):
    """[(part, pin)] → (path to the board, the board, [(x, y, net, side, whether the pin was named)])."""
    board = board_file.read(board_path)
    return os.path.abspath(board_path).replace("\\", "/"), board, [(*board.where(part, pin), bool(pin)) for part, pin in requests]


# ---------------------------------------------------------------- commands
def fit(args):
    check_writable(args.photo)
    for suffix in (FIT, OLD_FIT):                                     # if the new fit fails, no point may be placed by the old one
        Path(str(args.photo) + suffix).unlink(missing_ok=True)
    names, B = [], []
    for anchor in args.anchor:
        m = re.fullmatch(r"\s*([\w$./+-]+)(?::(\w+))?\s*=\s*([\d.]+)\s*,\s*([\d.]+)\s*", anchor)
        if not m:
            raise PointError(t(f"anchor \"{anchor}\": PART=x,y or PART:PIN=x,y is needed", f"опора «{anchor}»: нужно ДЕТАЛЬ=x,y или ДЕТАЛЬ:ВЫВОД=x,y"))
        names.append((m[1].upper(), m[2] or ""))
        B.append((float(m[3]), float(m[4])))
    if len(set(names)) < 5:
        raise PointError(t(f"anchors: {len(set(names))}, five different ones or more are needed", f"опор {len(set(names))}, нужно пять разных и больше"))
    if args.board.lower().startswith(NEXUS.lower()):
        args.board = board_file.export(os.path.dirname(os.path.abspath(args.photo)), args.board.partition(":")[2].strip())
        print(t("board from NexusBV:", "борда из NexusBV:"), os.path.basename(args.board))
    board_path, _, found = places(args.board, names)
    is_hole = lambda part: re.match(r"H\d|HOLE|MH|SCREW", part)
    other_side = [part for (part, _), x in zip(names, found) if x[3] != args.side and not is_hole(part)]
    if other_side:
        listed, side = ", ".join(other_side), board_file.side_name(args.side)
        raise PointError(t(f"{listed}: on the other side by the boardview. The photo is the {side} side — check the side or the anchor",
                           f"{listed}: по борде на другой стороне. Фото сторона «{side}» — проверить сторону или опору"))
    this_side = [part for (part, _), x in zip(names, found) if x[3] == args.side and not is_hole(part)]
    if len(this_side) < 2:
        raise PointError(t("the anchors are almost all holes, and those are seen from both sides: at least two parts of this side are needed",
                           "опоры — почти одни отверстия, а они видны с обеих сторон: нужны хотя бы две детали этой стороны"))
    im = open_photo(args.photo)
    if any(not (0 <= x < im.width and 0 <= y < im.height) for x, y in B):
        raise PointError(t(f"an anchor is outside the photo, the photo is {im.width}x{im.height}", f"опора вне фото, фото {im.width}x{im.height}"))
    A, B = np.array([x[:2] for x in found], float), np.array(B)
    kind, H, errors = best_fit(A, B)
    for (part, pin), e in sorted(zip(names, errors), key=lambda x: -x[1]):
        print(f"  {part}{':' + pin if pin else ''}: " + t(f"error {e:.2f} mm", f"ошибка {e:.2f} мм"))
    if errors.max() > REFUSE:
        advice = ""
        if len(A) >= 6:
            i = min(range(len(A)), key=lambda k: best_fit(np.delete(A, k, 0), np.delete(B, k, 0))[2].max())
            if best_fit(np.delete(A, i, 0), np.delete(B, i, 0))[2].max() <= REFUSE:
                advice = t(f" Without {names[i][0]} it fits: check its place on the photo.", f" Без {names[i][0]} сходится: проверить её место на фото.")
        raise PointError(t(f"does not fit, the error is up to {errors.max():.1f} mm.{advice} The board is of another revision, the side is mixed up or an anchor was taken wrong",
                           f"не сходится, ошибка до {errors.max():.1f} мм.{advice} Борда другой ревизии, перепутана сторона или неверно снята опора"))
    fit_data = {"sha256": checksum(args.photo), "size": [im.width, im.height], "board": board_path, "side": args.side, "kind": kind, "error_mm": round(float(errors.max()), 2),
                "matrix": H.tolist(), "anchors": [{"part": part, "pin": pin, "board": list(map(float, x)), "photo": list(map(float, y))} for (part, pin), x, y in zip(names, A, B)]}
    Path(str(args.photo) + FIT).write_text(json.dumps(fit_data, ensure_ascii=False, indent=1), encoding="utf-8")
    kind_name = {"flat": t("flat", "плоское"), "perspective": t("with perspective", "с перспективой")}[kind]
    scale = pixels_per_mil(H, A.mean(0)) / MIL
    print(t(f"fitted, {kind_name}; error up to {errors.max():.2f} mm, 1 mm is {scale:.0f} pixels of the photo",
            f"привязано, {kind_name}; ошибка до {errors.max():.2f} мм, 1 мм — {scale:.0f} точек фото"))
    if errors.max() > GOOD:
        print(t(f"WARNING: coarser than {GOOD} mm. Large parts can be shown; check small ones (0402, 0201) by their neighbours or add anchors next to them",
                f"ВНИМАНИЕ: грубее {GOOD} мм. Крупное показывать можно, мелочь (0402, 0201) сверять по соседям или добавить опор рядом с ней"))


def outside_anchors(fit_data, point):
    """Whether the point is far from the area of the anchors: outside it the error grows. As a share of the spread of the anchors."""
    A = np.array([x["board"] for x in fit_data["anchors"]])
    ordered = sorted(map(tuple, A))

    def chain(points):
        h = []
        for p in points:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    hull = np.array(chain(ordered)[:-1] + chain(ordered[::-1])[:-1])
    distance = 0.0
    for a, b in zip(hull, np.roll(hull, -1, 0)):
        normal = np.array([b[1] - a[1], a[0] - b[0]]) / max(np.hypot(*(b - a)), 1e-9)
        distance = max(distance, float(np.dot(np.asarray(point) - a, normal)))
    return distance / max(np.ptp(A, 0).max(), 1e-9)


def point(args):
    check_writable(args.out)
    fit_data = load_fit(args.photo)
    H = np.array(fit_data["matrix"])
    part, pin = args.part.upper(), args.pin or ""
    board_path, board, found = places(fit_data["board"], [(part, pin)] + [(n.upper(), "") for n in args.neighbour or []])
    x, y, net, side, exact = found[0]
    if side != fit_data["side"]:
        here, there = board_file.side_name(side), board_file.side_name(fit_data["side"])
        raise PointError(t(f"{part} is on the {here} side by the boardview, and this photo is the {there} side", f"{part} по борде на стороне «{here}», а это фото — «{there}»"))
    if args.net and args.net.upper() != net.upper():
        raise PointError(t(f"{part}:{pin} is on net {net or 'without a name'}, expected {args.net}", f"на {part}:{pin} цепь {net or 'не названа'}, а ждали {args.net}"))
    im = open_photo(args.photo)
    px, py = transform(H, [x, y])[0]
    if not (0 <= px < im.width and 0 <= py < im.height):
        raise PointError(t(f"{part} is not seen on this photo, it is beyond the edge", f"{part} на этом фото не видно, она за краем"))
    mm = pixels_per_mil(H, [x, y]) / MIL
    beyond = outside_anchors(fit_data, [x, y])

    # the close-up
    r = max(args.margin * mm, 40)
    box = [int(px - r), int(py - r * 0.8), int(px + r), int(py + r * 0.8)]
    box = [max(0, box[0]), max(0, box[1]), min(im.width, box[2]), min(im.height, box[3])]
    closeup = im.crop(box)
    s = min(1100 / closeup.width, 880 / closeup.height, 6)
    closeup = closeup.resize((round(closeup.width * s), round(closeup.height * s)), Image.LANCZOS)
    d, big, small = ImageDraw.Draw(closeup), load_font(26), load_font(19)
    on_closeup = lambda q: (transform(H, q) - box[:2]) * s
    center = on_closeup([x, y])[0]
    board_part = board.parts[part]
    for other_pin, z in board_part.pins.items():
        if exact and other_pin.upper() == pin.upper() or len(board_part.pins) > 40:
            continue
        u, v = on_closeup(z[:2])[0]
        d.ellipse((u - 4, v - 4, u + 4, v + 4), outline="yellow", width=2)
    neighbours = [(n.upper(), z[:2], z[3]) for n, z in zip(args.neighbour or [], found[1:])]
    if not neighbours:                                          # the nearest noticeable parts: the repairer finds the place by them
        visible = [(name, p.center(), p.side) for name, p in board.parts.items() if name != part and p.side == side and
                   (len(p.pins) >= 3 and len(p.pins) < 400 or re.match(r"P?[LDFQ]\d", name))]
        visible.sort(key=lambda z: np.hypot(z[1][0] - x, z[1][1] - y))
        neighbours = [z for z in visible if all(20 < q < l - 20 for q, l in zip(on_closeup(z[1])[0], closeup.size))][:4]
    ring = max(14, 0.45 * mm * s)
    if not exact:
        z = on_closeup([q[:2] for q in board_part.pins.values()])
        ring = max(14, float(np.hypot(*(z - center).T).max()) * 1.25)
    text = t(f"{part}, pin {pin}", f"{part}, вывод {pin}") if exact else part
    left, top, right, bottom = d.textbbox((0, 0), text, font=big)
    width, height, taken = right - left + 12, bottom - top + 12, [on_closeup(z)[0] for _, z, _ in neighbours]
    corners = [(center[0] + ring + 8, center[1] - ring - height), (center[0] - ring - 8 - width, center[1] - ring - height),
               (center[0] + ring + 8, center[1] + ring), (center[0] - ring - 8 - width, center[1] + ring)]
    obstacles = lambda c: (sum(c[0] - 90 < q[0] < c[0] + width + 30 and c[1] - 30 < q[1] < c[1] + height + 30 for q in taken)
                           + 5 * (c[0] < 0 or c[0] + width > closeup.width or c[1] < 0 or c[1] + height > closeup.height))
    place = min(corners, key=obstacles)
    for name, z, its_side in neighbours:
        u, v = on_closeup(z)[0]
        if its_side != side or not (0 < u < closeup.width and 0 < v < closeup.height):
            print(t(f"neighbour {name} is not labelled: another side or beyond the edge of the close-up", f"сосед {name} не подписан: другая сторона или за краем куска"))
            continue
        label(d, u - 20, v - 10, name, BLUE, small, closeup.size)
    d.ellipse((center[0] - ring, center[1] - ring, center[0] + ring, center[1] + ring), outline=RED, width=5)
    label(d, *place, text, RED, big, closeup.size)

    # the whole photo with a frame
    overview = im.copy()
    overview.thumbnail((900, closeup.height), Image.LANCZOS)
    k = overview.width / im.width
    draw = ImageDraw.Draw(overview)
    draw.rectangle([q * k for q in box], outline=RED, width=4)
    draw.ellipse((px * k - 5, py * k - 5, px * k + 5, py * k + 5), fill=RED)
    sheet = Image.new("RGB", (overview.width + 12 + closeup.width, max(overview.height, closeup.height)), "white")
    sheet.paste(overview, (0, 0))
    sheet.paste(closeup, (overview.width + 12, 0))
    sheet.save(args.out)

    print(f"{args.out}  {sheet.width}x{sheet.height}")
    full_name, side, board_name = f"{part}{':' + pin if pin else ''}", board_file.side_name(side), board_path.rsplit("/", 1)[-1]
    print(t(f"{full_name} | net {net or 'without a name'} | side {side} | board {board_name} | fit error up to {fit_data['error_mm']} mm",
            f"{full_name} | цепь {net or 'не названа'} | сторона {side} | борда {board_name} | ошибка привязки до {fit_data['error_mm']} мм"))
    if board.pins_by_order and exact:
        print(t("WARNING: the pin numbers of this board are the order in the file; on a chip check with the schematic by the net name",
                "ВНИМАНИЕ: в этой борде номера выводов — порядок в файле; у микросхемы сверить со схемой по имени цепи"))
    if beyond > 0.05:
        print(t("WARNING: the point is away from the anchors, the fit is not checked there: add an anchor nearby or check by the neighbours",
                "ВНИМАНИЕ: точка в стороне от опор, там привязка не проверена: добавить опору рядом или сверить по соседям"))
    if fit_data["error_mm"] > GOOD:
        print(t("WARNING: the fit is coarse, check a small part by its neighbours with your own eyes", "ВНИМАНИЕ: привязка грубая, мелкую деталь сверить по соседям глазами"))


def overlay(args):
    check_writable(args.out)
    fit_data = load_fit(args.photo)
    H, (_, board, found) = np.array(fit_data["matrix"]), places(fit_data["board"], [(args.around, "")])
    im = open_photo(args.photo)
    center, mm = transform(H, found[0][:2])[0], pixels_per_mil(H, found[0][:2]) / MIL
    r = args.margin * mm
    box = [int(max(0, center[0] - r)), int(max(0, center[1] - r)), int(min(im.width, center[0] + r)), int(min(im.height, center[1] + r))]
    if box[2] <= box[0] or box[3] <= box[1]:
        raise PointError(t(f"{args.around} is beyond the edge of the photo", f"{args.around} за краем фото"))
    closeup = im.crop(box)
    s = min(1200 / max(closeup.size), 6)
    closeup = closeup.resize((round(closeup.width * s), round(closeup.height * s)), Image.LANCZOS)
    d, small = ImageDraw.Draw(closeup), load_font(14)
    n = 0
    for name, part in board.parts.items():
        if part.side != fit_data["side"]:
            continue
        z = (transform(H, [q[:2] for q in part.pins.values()]) - box[:2]) * s
        inside = (z[:, 0] > 0) & (z[:, 0] < closeup.width) & (z[:, 1] > 0) & (z[:, 1] < closeup.height)
        if not inside.any():
            continue
        n += 1
        for u, v in z[inside]:
            d.ellipse((u - 4, v - 4, u + 4, v + 4), outline="red", width=2)
        if len(z) == 2:
            d.line([tuple(z[0]), tuple(z[1])], fill="yellow", width=1)
        if len(z) < 40:
            d.text(tuple(z.mean(0) + [5, -16]), name, font=small, fill="white", stroke_width=2, stroke_fill="black")
    closeup.save(args.out)
    print(f"{args.out}  {closeup.width}x{closeup.height}, " + t(f"parts {n}. The red circles must lie on the pads, at empty places on the bare ones",
                                                                f"деталей {n}. Красные кружки должны лежать на площадках, у пустых мест — на голых"))


def main(args=None):
    args = english(sys.argv[1:] if args is None else args, COMMANDS)
    parser = argparse.ArgumentParser(description=t(__doc__, HELP_RU), formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("fit", help=t("fit the photo to the board", "привязать фото к борде"))
    p.add_argument("photo")
    p.add_argument("--board", required=True, help=t("board file, or NexusBV, or NexusBV:part of the name", "файл борды, или NexusBV, или NexusBV:часть имени"))
    p.add_argument("--side", required=True, type=lambda s: SIDES.get(s, s), choices=[board_file.TOP, board_file.BOTTOM],
                   help=t("the side of the board on the photo", "сторона платы на фото"))
    p.add_argument("--anchor", action="append", required=True, help=t("PART=x,y or PART:PIN=x,y on the photo, five or more", "ДЕТАЛЬ=x,y или ДЕТАЛЬ:ВЫВОД=x,y на фото, пять и больше"))
    p = commands.add_parser("point", help=t("mark a part or a pin on the photo", "отметить деталь или вывод на фото"))
    p.add_argument("photo")
    p.add_argument("part")
    p.add_argument("pin", nargs="?")
    p.add_argument("--neighbour", action="append", help=t("a part to label nearby", "какую деталь рядом подписать"))
    p.add_argument("--margin", type=float, default=7, help=t("millimetres around the point", "миллиметров вокруг точки"))
    p.add_argument("--net", default="", help=t("the expected net; another one is a refusal", "какой цепи ждём; другая — отказ"))
    p.add_argument("--out", required=True, help=t("the finished picture", "готовая картинка"))
    p = commands.add_parser("overlay", help=t("draw the pins of the board over the photo", "наложить контакты борды на фото"))
    p.add_argument("photo")
    p.add_argument("--around", required=True, help=t("the part in the middle", "деталь в середине"))
    p.add_argument("--margin", type=float, default=10, help=t("millimetres around the part", "миллиметров вокруг детали"))
    p.add_argument("--out", required=True, help=t("the finished picture", "готовая картинка"))
    if not args:
        parser.print_help()
        sys.exit(2)
    a = parser.parse_args(args)
    if a.command != "fit" and Path(a.out).resolve() == Path(a.photo).resolve():
        sys.exit(t("NOT DONE: the original photo is not overwritten, give another name in --out", "НЕ СДЕЛАНО: исходное фото не затираю, другое имя в --out"))
    try:
        {"fit": fit, "point": point, "overlay": overlay}[a.command](a)
    except (PointError, board_file.Unreadable, OSError) as e:
        sys.exit(t(f"NOT DONE: {e}", f"НЕ СДЕЛАНО: {e}"))


if __name__ == "__main__":
    main()
