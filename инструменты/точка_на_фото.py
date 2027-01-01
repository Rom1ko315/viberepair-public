# Точка замера на фото или скане платы: место берётся из борды, а не на глаз. Порядок показа — в правилах агента, «Показ точки».
#
# 1. Привязать фото к борде, один раз на фото. Опоры — детали или отверстия, которые видно и на фото, и на борде: x,y их середины на фото
#   python -I -X utf8 инструменты\точка_на_фото.py привязать <фото> --борда <файл борды или NexusBV> --сторона верх|низ
#       --опора "PU12=2310,1480" --опора "U3202:1=4100,2250" …   пять и больше, по всему фото, а не в одном углу; «:1» — середина вывода
#   Координаты опор снимать кусками: кусок.py фото <фото> --область … --сетка. Привязка ложится рядом с фото: <фото>.привязка.json
#   --борда NexusBV — взять борду, открытую в программе (.fz, .tvw, .pcb): её экспорт .nbv ляжет рядом с фото. NexusBV:X409JA — и сверить имя
# 2. Посмотреть глазами, что контакты борды легли на площадки
#   … наложить <фото> --около U3202 --в проверка.png
# 3. Показать точку: слева всё фото с рамкой, справа крупно с кружком и подписями
#   … точка <фото> PR245 2 [--сосед PU12 …] [--поле 7] [--цепь ИМЯ] --в точка.png       --поле — миллиметров вокруг точки
#
# Не сошлось (ошибка больше 1 мм) — привязки нет и точку не ставит. Другая сторона, нет детали или вывода, чужая цепь — отказ.
# Пишет только в папку проекта и временную: фото из библиотеки или выгрузок сначала скопировать в папку ремонта.
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import борда_файл as бф  # noqa: E402
from кусок import ШРИФТ, подпись  # noqa: E402

Image.MAX_IMAGE_PIXELS = 400_000_000                                  # сканы плат бывают 14040×10200
МИЛ = 0.0254                                                          # миллиметров в тысячной дюйма
ОТКАЗ, ХОРОШО = 1.0, 0.4                                              # мм: дальше — не привязка; до этого мелочь 0402 не спутать
NEXUS = "NexusBV"
КРАСНЫЙ, СИНИЙ = (215, 0, 0), (0, 90, 200)


class Ошибка(Exception):
    pass


# ---------------------------------------------------------------- преобразование борда → фото
def плоское(A, B):
    """Сдвиг, поворот, растяжение: скан и съёмка строго сверху."""
    M = np.linalg.lstsq(np.c_[A, np.ones(len(A))], B, rcond=None)[0]
    return np.vstack([M.T, [0, 0, 1]])


def наклонное(A, B):
    """С перспективой: фото с телефона."""
    def норма(P):
        ц, к = P.mean(0), np.sqrt(2) / max(np.hypot(*(P - P.mean(0)).T).mean(), 1e-9)
        return np.array([[к, 0, -к * ц[0]], [0, к, -к * ц[1]], [0, 0, 1]])
    Ta, Tb = норма(A), норма(B)
    a, b = перенести(Ta, A), перенести(Tb, B)
    стр = []
    for (x, y), (u, v) in zip(a, b):
        стр += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    H = np.linalg.inv(Tb) @ np.linalg.svd(np.array(стр))[2][-1].reshape(3, 3) @ Ta
    return H / H[2, 2]


def перенести(H, P):
    q = np.c_[np.atleast_2d(P), np.ones(len(np.atleast_2d(P)))] @ np.asarray(H).T
    return q[:, :2] / q[:, 2:]


def точек_на_мил(H, т):
    т = np.asarray(т, float)
    о = перенести(H, [т, т + [10, 0], т + [0, 10]])
    return (np.hypot(*(о[1] - о[0])) + np.hypot(*(о[2] - о[0]))) / 20


def без_одной(способ, A, B):
    """Честная ошибка: каждую опору угадать по остальным, миллиметры."""
    ош = []
    for i in range(len(A)):
        ост = [k for k in range(len(A)) if k != i]
        H = способ(A[ост], B[ост])
        ош.append(np.hypot(*(перенести(H, A[i])[0] - B[i])) / max(точек_на_мил(H, A[i]), 1e-9) * МИЛ)
    return np.array(ош)


def подобрать(A, B):
    """(вид, матрица, ошибка каждой опоры в мм). Перспективу брать, только если с ней заметно точнее."""
    размах = np.linalg.svd(A - A.mean(0), compute_uv=False)
    if размах[1] < 0.15 * размах[0]:
        raise Ошибка("опоры стоят почти на одной линии: нужны ещё в стороне от неё")
    в = [("плоское", плоское)] + ([("с перспективой", наклонное)] if len(A) >= 6 else [])
    ит = [(имя, f(A, B), без_одной(f, A, B)) for имя, f in в]
    return ит[1] if len(ит) > 1 and ит[1][2].max() < 0.7 * ит[0][2].max() else ит[0]


# ---------------------------------------------------------------- файлы
def открыть(путь):
    with Image.open(путь) as f:
        return ImageOps.exif_transpose(f).convert("RGB")


def сумма(путь):
    with open(путь, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def можно_писать(путь):
    """Только проект и временная папка: в библиотеке, выгрузках и на рабочем столе скрипт следов не оставляет."""
    путь = Path(путь).resolve()
    if not any(путь.is_relative_to(Path(x).resolve()) for x in (Path(__file__).resolve().parent.parent, tempfile.gettempdir())):
        raise Ошибка(f"пишу только в папку проекта и временную, а не в {путь.parent}: фото сначала скопировать в папку ремонта")


def прочесть_привязку(фото):
    ф = Path(str(фото) + ".привязка.json")
    if not ф.exists():
        raise Ошибка("фото не привязано к борде: сначала «привязать»")
    п = json.loads(ф.read_text(encoding="utf-8"))
    if п["sha256"] != сумма(фото):
        raise Ошибка("фото изменилось после привязки: привязать заново")
    return п


def места(п_борда, просьбы):
    """[(деталь, вывод)] → (путь к борде, борда, [(x, y, цепь, сторона, назван ли вывод)])."""
    б = бф.прочитать(п_борда)
    return os.path.abspath(п_борда).replace("\\", "/"), б, [(*б.где(д, в), bool(в)) for д, в in просьбы]


# ---------------------------------------------------------------- команды
def привязать(a):
    можно_писать(a.фото)
    Path(str(a.фото) + ".привязка.json").unlink(missing_ok=True)      # не вышло заново — по старой точку тоже не ставить
    имена, B = [], []
    for о in a.опора:
        м = re.fullmatch(r"\s*([\w$./+-]+)(?::(\w+))?\s*=\s*([\d.]+)\s*,\s*([\d.]+)\s*", о)
        if not м:
            raise Ошибка(f"опора «{о}»: нужно ДЕТАЛЬ=x,y или ДЕТАЛЬ:ВЫВОД=x,y")
        имена.append((м[1].upper(), м[2] or ""))
        B.append((float(м[3]), float(м[4])))
    if len(set(имена)) < 5:
        raise Ошибка(f"опор {len(set(имена))}, нужно пять разных и больше")
    if a.борда.lower().startswith(NEXUS.lower()):
        a.борда = бф.экспорт(os.path.dirname(os.path.abspath(a.фото)), a.борда.partition(":")[2].strip())
        print("борда из NexusBV:", os.path.basename(a.борда))
    борда, _, м = места(a.борда, имена)
    чужие = [д for (д, _), x in zip(имена, м) if x[3] != a.сторона and not re.match(r"H\d|HOLE|MH|SCREW", д)]
    if чужие:
        raise Ошибка(f"{', '.join(чужие)}: по борде на другой стороне. Фото сторона «{a.сторона}» — проверить сторону или опору")
    свои = [д for (д, _), x in zip(имена, м) if x[3] == a.сторона and not re.match(r"H\d|HOLE|MH|SCREW", д)]
    if len(свои) < 2:
        raise Ошибка("опоры — почти одни отверстия, а они видны с обеих сторон: нужны хотя бы две детали этой стороны")
    im = открыть(a.фото)
    if any(not (0 <= x < im.width and 0 <= y < im.height) for x, y in B):
        raise Ошибка(f"опора вне фото, фото {im.width}x{im.height}")
    A, B = np.array([x[:2] for x in м], float), np.array(B)
    вид, H, ош = подобрать(A, B)
    for (д, в), e in sorted(zip(имена, ош), key=lambda x: -x[1]):
        print(f"  {д}{':' + в if в else ''}: ошибка {e:.2f} мм")
    if ош.max() > ОТКАЗ:
        совет = ""
        if len(A) >= 6:
            i = min(range(len(A)), key=lambda k: подобрать(np.delete(A, k, 0), np.delete(B, k, 0))[2].max())
            if подобрать(np.delete(A, i, 0), np.delete(B, i, 0))[2].max() <= ОТКАЗ:
                совет = f" Без {имена[i][0]} сходится: проверить её место на фото."
        raise Ошибка(f"не сходится, ошибка до {ош.max():.1f} мм.{совет} Борда другой ревизии, перепутана сторона или неверно снята опора")
    п = {"sha256": сумма(a.фото), "размер": [im.width, im.height], "борда": борда, "сторона": a.сторона, "вид": вид, "ошибка_мм": round(float(ош.max()), 2),
         "матрица": H.tolist(), "опоры": [{"деталь": д, "вывод": в, "борда": list(map(float, x)), "фото": list(map(float, y))} for (д, в), x, y in zip(имена, A, B)]}
    Path(str(a.фото) + ".привязка.json").write_text(json.dumps(п, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"привязано, {вид}; ошибка до {ош.max():.2f} мм, 1 мм — {точек_на_мил(H, A.mean(0)) / МИЛ:.0f} точек фото")
    if ош.max() > ХОРОШО:
        print(f"ВНИМАНИЕ: грубее {ХОРОШО} мм. Крупное показывать можно, мелочь (0402, 0201) сверять по соседям или добавить опор рядом с ней")


def вне_опор(п, т):
    """Далеко ли точка от области опор: снаружи ошибка растёт. Доля размаха опор."""
    A = np.array([x["борда"] for x in п["опоры"]])
    o = sorted(map(tuple, A))

    def цепь(точки):
        h = []
        for p in точки:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    об = np.array(цепь(o)[:-1] + цепь(o[::-1])[:-1])
    д = 0.0
    for a, b in zip(об, np.roll(об, -1, 0)):
        н = np.array([b[1] - a[1], a[0] - b[0]]) / max(np.hypot(*(b - a)), 1e-9)
        д = max(д, float(np.dot(np.asarray(т) - a, н)))
    return д / max(np.ptp(A, 0).max(), 1e-9)


def точка(a):
    можно_писать(a.в)
    п = прочесть_привязку(a.фото)
    H = np.array(п["матрица"])
    деталь, вывод = a.деталь.upper(), a.вывод or ""
    имя, б, м = места(п["борда"], [(деталь, вывод)] + [(с.upper(), "") for с in a.сосед or []])
    x, y, цепь, сторона, точно = м[0]
    if сторона != п["сторона"]:
        raise Ошибка(f"{деталь} по борде на стороне «{сторона}», а это фото — «{п['сторона']}»")
    if a.цепь and a.цепь.upper() != цепь.upper():
        raise Ошибка(f"на {деталь}:{вывод} цепь {цепь or 'не названа'}, а ждали {a.цепь}")
    im = открыть(a.фото)
    px, py = перенести(H, [x, y])[0]
    if not (0 <= px < im.width and 0 <= py < im.height):
        raise Ошибка(f"{деталь} на этом фото не видно, она за краем")
    мм = точек_на_мил(H, [x, y]) / МИЛ
    край = вне_опор(п, [x, y])

    # крупный кусок
    r = max(a.поле * мм, 40)
    бокс = [int(px - r), int(py - r * 0.8), int(px + r), int(py + r * 0.8)]
    бокс = [max(0, бокс[0]), max(0, бокс[1]), min(im.width, бокс[2]), min(im.height, бокс[3])]
    к = im.crop(бокс)
    s = min(1100 / к.width, 880 / к.height, 6)
    к = к.resize((round(к.width * s), round(к.height * s)), Image.LANCZOS)
    d, шр, ш2 = ImageDraw.Draw(к), ImageFont.truetype(ШРИФТ, 26), ImageFont.truetype(ШРИФТ, 19)
    на_куске = lambda q: (перенести(H, q) - бокс[:2]) * s
    ц = на_куске([x, y])[0]
    п_дет = б.детали[деталь]
    for в2, z in п_дет.выводы.items():
        if точно and в2.upper() == вывод.upper() or len(п_дет.выводы) > 40:
            continue
        u, v = на_куске(z[:2])[0]
        d.ellipse((u - 4, v - 4, u + 4, v + 4), outline="yellow", width=2)
    соседи = [(с.upper(), z[:2], z[3]) for с, z in zip(a.сосед or [], м[1:])]
    if not соседи:                                              # ближайшие заметные детали: по ним владелец находит место
        вид_ = [(к_, v.центр(), v.сторона) for к_, v in б.детали.items() if к_ != деталь and v.сторона == сторона and
                (len(v.выводы) >= 3 and len(v.выводы) < 400 or re.match(r"P?[LDFQ]\d", к_))]
        вид_.sort(key=lambda z: np.hypot(z[1][0] - x, z[1][1] - y))
        соседи = [z for z in вид_ if all(20 < q < l - 20 for q, l in zip(на_куске(z[1])[0], к.size))][:4]
    кольцо = max(14, 0.45 * мм * s)
    if not точно:
        z = на_куске([q[:2] for q in п_дет.выводы.values()])
        кольцо = max(14, float(np.hypot(*(z - ц).T).max()) * 1.25)
    текст = f"{деталь}, вывод {вывод}" if точно else деталь
    л, в_, п_, н = d.textbbox((0, 0), текст, font=шр)
    ш, выс, занято = п_ - л + 12, н - в_ + 12, [на_куске(z)[0] for _, z, _ in соседи]
    углы = [(ц[0] + кольцо + 8, ц[1] - кольцо - выс), (ц[0] - кольцо - 8 - ш, ц[1] - кольцо - выс), (ц[0] + кольцо + 8, ц[1] + кольцо), (ц[0] - кольцо - 8 - ш, ц[1] + кольцо)]
    мешает = lambda у: sum(у[0] - 90 < q[0] < у[0] + ш + 30 and у[1] - 30 < q[1] < у[1] + выс + 30 for q in занято) + 5 * (у[0] < 0 or у[0] + ш > к.width or у[1] < 0 or у[1] + выс > к.height)
    место = min(углы, key=мешает)
    for имя_с, z, ст in соседи:
        u, v = на_куске(z)[0]
        if ст != сторона or not (0 < u < к.width and 0 < v < к.height):
            print(f"сосед {имя_с} не подписан: другая сторона или за краем куска")
            continue
        подпись(d, u - 20, v - 10, имя_с, СИНИЙ, ш2, к.size)
    d.ellipse((ц[0] - кольцо, ц[1] - кольцо, ц[0] + кольцо, ц[1] + кольцо), outline=КРАСНЫЙ, width=5)
    подпись(d, *место, текст, КРАСНЫЙ, шр, к.size)

    # всё фото с рамкой
    о = im.copy()
    о.thumbnail((900, к.height), Image.LANCZOS)
    k = о.width / im.width
    do = ImageDraw.Draw(о)
    do.rectangle([q * k for q in бокс], outline=КРАСНЫЙ, width=4)
    do.ellipse((px * k - 5, py * k - 5, px * k + 5, py * k + 5), fill=КРАСНЫЙ)
    лист = Image.new("RGB", (о.width + 12 + к.width, max(о.height, к.height)), "white")
    лист.paste(о, (0, 0))
    лист.paste(к, (о.width + 12, 0))
    лист.save(a.в)

    print(f"{a.в}  {лист.width}x{лист.height}")
    print(f"{деталь}{':' + вывод if вывод else ''} | цепь {цепь or 'не названа'} | сторона {сторона} | борда {имя.rsplit('/', 1)[-1]} | ошибка привязки до {п['ошибка_мм']} мм")
    if б.по_порядку and точно:
        print("ВНИМАНИЕ: в этой борде номера выводов — порядок в файле; у микросхемы сверить со схемой по имени цепи")
    if край > 0.05:
        print("ВНИМАНИЕ: точка в стороне от опор, там привязка не проверена: добавить опору рядом или сверить по соседям")
    if п["ошибка_мм"] > ХОРОШО:
        print("ВНИМАНИЕ: привязка грубая, мелкую деталь сверить по соседям глазами")


def наложить(a):
    можно_писать(a.в)
    п = прочесть_привязку(a.фото)
    H, (_, б, м) = np.array(п["матрица"]), места(п["борда"], [(a.около, "")])
    im = открыть(a.фото)
    ц, мм = перенести(H, м[0][:2])[0], точек_на_мил(H, м[0][:2]) / МИЛ
    r = a.поле * мм
    бокс = [int(max(0, ц[0] - r)), int(max(0, ц[1] - r)), int(min(im.width, ц[0] + r)), int(min(im.height, ц[1] + r))]
    if бокс[2] <= бокс[0] or бокс[3] <= бокс[1]:
        raise Ошибка(f"{a.около} за краем фото")
    к = im.crop(бокс)
    s = min(1200 / max(к.size), 6)
    к = к.resize((round(к.width * s), round(к.height * s)), Image.LANCZOS)
    d, шр = ImageDraw.Draw(к), ImageFont.truetype(ШРИФТ, 14)
    n = 0
    for имя, дет in б.детали.items():
        if дет.сторона != п["сторона"]:
            continue
        z = (перенести(H, [q[:2] for q in дет.выводы.values()]) - бокс[:2]) * s
        вн = (z[:, 0] > 0) & (z[:, 0] < к.width) & (z[:, 1] > 0) & (z[:, 1] < к.height)
        if not вн.any():
            continue
        n += 1
        for u, v in z[вн]:
            d.ellipse((u - 4, v - 4, u + 4, v + 4), outline="red", width=2)
        if len(z) == 2:
            d.line([tuple(z[0]), tuple(z[1])], fill="yellow", width=1)
        if len(z) < 40:
            d.text(tuple(z.mean(0) + [5, -16]), имя, font=шр, fill="white", stroke_width=2, stroke_fill="black")
    к.save(a.в)
    print(f"{a.в}  {к.width}x{к.height}, деталей {n}. Красные кружки должны лежать на площадках, у пустых мест — на голых")


def main(арг=None):
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="что", required=True)
    z = s.add_parser("привязать")
    z.add_argument("фото")
    z.add_argument("--борда", required=True)
    z.add_argument("--сторона", required=True, choices=[бф.ВЕРХ, бф.НИЗ])
    z.add_argument("--опора", action="append", required=True)
    z = s.add_parser("точка")
    z.add_argument("фото")
    z.add_argument("деталь")
    z.add_argument("вывод", nargs="?")
    z.add_argument("--сосед", action="append")
    z.add_argument("--поле", type=float, default=7)
    z.add_argument("--цепь", default="")
    z.add_argument("--в", required=True)
    z = s.add_parser("наложить")
    z.add_argument("фото")
    z.add_argument("--около", required=True)
    z.add_argument("--поле", type=float, default=10)
    z.add_argument("--в", required=True)
    a = p.parse_args(арг)
    if a.что != "привязать" and Path(a.в).resolve() == Path(a.фото).resolve():
        sys.exit("НЕ СДЕЛАНО: исходное фото не затираю, другое имя в --в")
    try:
        {"привязать": привязать, "точка": точка, "наложить": наложить}[a.что](a)
    except (Ошибка, бф.НеЧитается, OSError) as e:
        sys.exit(f"НЕ СДЕЛАНО: {e}")


if __name__ == "__main__":
    main()
