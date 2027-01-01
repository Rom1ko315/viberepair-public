"""Checks board_file.py, board.py and point_on_photo.py on an artificial board and photo. Touches neither the project files nor NexusBV: its answers are made up.
  python -I -X utf8 tools/test_point_on_photo.py     (if anything fails, the exit code is 1)
The language of the messages comes from VIBEREPAIR_LANG: run it with en and with ru. The last line must say: failed 0."""
import contextlib
import io
import json
import math
import os
import struct
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board as viewer  # noqa: E402
import board_file  # noqa: E402
import point_on_photo as pop  # noqa: E402
from lang import t  # noqa: E402

TOP, BOTTOM = board_file.TOP, board_file.BOTTOM
WARNING = t("WARNING", "ВНИМАНИЕ")
failed = total = 0


def expect(name, condition):
    global failed, total
    total += 1
    if not condition:
        failed += 1
        print(t("WRONG:", "НЕ ТАК:"), name)


def refusal(name, word, action, *args):
    """The action must refuse and name the reason with this word."""
    said = t("no refusal", "отказа нет")
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            action(*args)
        except (SystemExit, board_file.Unreadable, pop.PointError) as e:
            said = str(e)
    expect(t(f"{name}: the reason is \"{word}\", and it said \"{said}\"", f"{name}: причина «{word}», а сказано «{said}»"), word in said)


def output(action, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        action(*args)
    return out.getvalue()


def run(*args):
    return output(pop.main, [str(x) for x in args])


# ---------------------------------------------------------------- one board in all formats: 6000×4000 mils
# part → (side, x, y, angle, shape); for bottom parts GenCAD keeps the shape mirrored
SHAPES = {"R": {"1": (-20, 0), "2": (20, 0)}, "U": {"1": (-60, -60), "2": (60, -60), "3": (60, 60), "4": (-60, 60)}, "H": {"1": (0, 0)}}
PARTS = {"H1": (TOP, 300, 300, 0, "H"), "H2": (TOP, 5700, 300, 0, "H"), "H3": (TOP, 5700, 3700, 0, "H"), "H4": (TOP, 300, 3700, 0, "H"),
         "U1": (TOP, 1500, 1200, 90, "U"), "U2": (TOP, 4300, 2800, 0, "U"), "U3": (TOP, 1400, 3000, 0, "U"), "U4": (TOP, 4500, 900, 30, "U"),
         "PR245": (TOP, 3000, 2000, 90, "R"), "PU9": (BOTTOM, 2000, 2500, 90, "U"), "R7": (BOTTOM, 3500, 1500, 0, "R")}
WANTED = {}
for part_name, (part_side, part_x, part_y, part_angle, part_shape) in PARTS.items():
    for pin_name, (pin_x, pin_y) in SHAPES[part_shape].items():
        pin_x = -pin_x if part_side == BOTTOM else pin_x
        w = math.radians(part_angle)
        WANTED[part_name, pin_name] = (part_x + pin_x * math.cos(w) - pin_y * math.sin(w), part_y + pin_x * math.sin(w) + pin_y * math.cos(w),
                                       f"NET_{part_name}_{pin_name}", part_side)


def gencad(parts=PARTS, wanted=WANTED):
    s = ["$HEADER", "GENCAD 1.4", "UNITS USER 1000", "$ENDHEADER", "$SHAPES"]
    for shape, pins in SHAPES.items():
        s += [f"SHAPE {shape}"] + [f"PIN {pin} PAD {x:.3f} {y:.3f} TOP 0.00 0" for pin, (x, y) in pins.items()]
    s += ["$ENDSHAPES", "$COMPONENTS"]
    for name, (side, x, y, angle, shape) in parts.items():
        s += [f"COMPONENT {name}", f"PLACE {x:.3f} {y:.3f}", f"LAYER {'TOP' if side == TOP else 'BOTTOM'}", f"ROTATION {angle:.2f}",
              f"SHAPE {shape} {'0 0' if side == TOP else 'MIRRORY FLIP'}", "DEVICE x"]
    s += ["$ENDCOMPONENTS", "$SIGNALS"]
    for (name, pin), z in wanted.items():
        s += [f"SIGNAL {z[2]}", f"NODE {name} {pin}"]
    return "\r\n".join(s + ["$ENDSIGNALS", ""]).encode()


def brdout():
    nets = [z[2] for z in WANTED.values()]
    s, n = ["0", "BRDOUT: 0 6000 4000", "", f"NETS: {len(nets)}"] + [f"{i} {net}" for i, net in enumerate(nets, 1)] + ["", f"PARTS: {len(PARTS)}"], 0
    for name, v in PARTS.items():
        s.append(f"{name} 0 0 1 1 {n} {1 if v[0] == TOP else 2}")
        n += len(SHAPES[v[4]])
    s += ["", f"PINS: {n}"] + [f"{z[0]:.0f} {z[1]:.0f} {i} 1" for i, z in enumerate(WANTED.values(), 1)] + ["", "NAILS: 1", "1 5 5 1 1", ""]
    return "\r\n".join(s).encode()


def landrex():
    names = list(PARTS)
    s = ["str_length:", "8 22", "", "var_data:", "1 1 1 1 1 1", "", "Format:", "0 0", "", "Pins1:"] + [f"{name} {5 if v[0] == TOP else 10} 1" for name, v in PARTS.items()]
    s += ["", "Pins2:"] + [f"{z[0]:.0f} {z[1]:.0f} 1 {names.index(name) + 1} {z[2]}" for (name, _), z in WANTED.items()] + ["", "Nails:", "1 5 5 1 GND", ""]
    return bytes(c if c in (0, 10, 13) else ((~c & 255) >> 2 | (~c & 3) << 6) for c in "\r\n".join(s).encode())


def asc():
    s = [" X   eM-Test Expert", "", " Part Pins List   INCH units", ""]
    for name, v in PARTS.items():
        s += [f"Part {name}     ({'T' if v[0] == TOP else 'B'})", ""]
        s += [f" {i}  {pin}  {WANTED[name, pin][0] / 1000:.4f}  {WANTED[name, pin][1] / 1000:.4f}  1  {WANTED[name, pin][2]}  77" for i, pin in enumerate(SHAPES[v[4]], 1)] + [""]
    return "\r\n".join(s)


def packed(x):
    return struct.pack("<Q", len(x.encode())) + x.encode()


def nbv(spoil=lambda x: x, scale=1, from_one=False):
    """An export of NexusBV: attributes, outlines of pads and the drawing of a part may or may not be there — they alternate."""
    nets = [z[2] for z in WANTED.values()]
    s = packed("NBV_PAYLOAD_2") + packed("NBV") + packed("FZ") + packed("A") + packed("") + packed("2.0") + bytes(8) + b"\xff" * 4 + bytes(33)
    s += struct.pack("<Q", len(nets)) + b"".join(struct.pack("<IB", i, 0) + packed(net) for i, net in enumerate(nets, from_one)) + struct.pack("<Q", len(PARTS))
    for n, (name, v) in enumerate(PARTS.items()):
        side, x, y = b"T" if v[0] == TOP else b"B", v[1] / scale, v[2] / scale
        s += packed(name) + packed("RES 10K") + packed("") + packed("10G21") + packed("") + packed("") + struct.pack("<Q", n % 2) + packed("COMPONENT_1 SMD") * (n % 2)
        s += struct.pack("<3f", x, y, v[3]) + side + b"\0" + struct.pack("<2f", x, y) + b"\1" + struct.pack("<4f", 0, 0, 0, 0) + struct.pack("<IQQ", 1, len(SHAPES[v[4]]) + 1, len(SHAPES[v[4]]))
        for pin in SHAPES[v[4]]:
            z = WANTED[name, pin]
            points, outlines = struct.pack("<8f", *range(8)) if n % 3 else b"", n % 3 == 2
            s += struct.pack("<3f", z[0] / scale, z[1] / scale, 10) + side + struct.pack("<i", -1) + packed(z[2]) + packed(pin) + struct.pack("<I5f", 1, 0, 0, 56, 0, 0)
            s += struct.pack("<Q", len(points) // 8) + points + struct.pack("<Q", outlines) + (struct.pack("<Q", 4) + points if outlines else b"") + struct.pack("<4f", 0, 0, 1, 1) + b"\1" + bytes(15)
        s += bytes(59) + b"\xff" * 4 + (packed("U77") + packed("a label in the drawing") if n % 4 == 1 else b"") + bytes(63) + b"\xff" * 4 + bytes(12)
    z = zlib.compressobj(9, zlib.DEFLATED, -15)
    return b"NBV 1.0\0\0" + z.compress(spoil(s)) + z.flush()


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "b.cad").write_bytes(gencad())
    (tmp / "plain.brd").write_bytes(brdout())
    (tmp / "encoded.brd").write_bytes(landrex())
    (tmp / "pins.asc").write_bytes(asc().encode("latin-1"))
    (tmp / "format.asc").write_text("x")
    (tmp / "b.bdv").write_bytes(board_file.decode_bdv(("<<format.asc>>\r\n x\r\n<<pins.asc>>\r\n" + asc() + "<<nails.asc>>\r\n y\r\n").encode()))      # the encoding is the same both ways
    (tmp / "b.nbv").write_bytes(nbv())
    (tmp / "hundredths.nbv").write_bytes(nbv(scale=100, from_one=True))
    (tmp / "mm.nbv").write_bytes(nbv(scale=1 / 0.0254))
    for file, kind in (("b.nbv", "NBV"), ("hundredths.nbv", "NBV"), ("mm.nbv", "NBV"), ("b.cad", "GenCAD"), ("plain.brd", "BRDOUT"), ("encoded.brd", "BRD"), ("format.asc", "ASC"), ("b.bdv", "BDV")):
        b = board_file.read(str(tmp / file))
        expect(f"{file}: kind {b.kind}, parts {len(b.parts)}", b.kind == kind and len(b.parts) == len(PARTS))
        worst = max(math.dist(b.where(*k)[:2], z[:2]) for k, z in WANTED.items())
        expect(f"{file}: coordinates, off by {worst:.2f}", worst < 1.1)
        expect(f"{file}: nets and sides", all(b.where(*k)[2:] == z[2:] for k, z in WANTED.items()))
        expect(f"{file}: honest about pin numbers", b.pins_by_order == (kind in ("BRDOUT", "BRD")))
        refusal(f"{file}: no such part", t("no PR999", "нет PR999"), b.where, "PR999")
        refusal(f"{file}: no such pin", t("no pin 9", "нет вывода 9"), b.where, "PR245", "9")
    (tmp / "locked.fz").write_bytes(bytes(range(256)) * 4)
    refusal("encrypted .fz", "NexusBV", board_file.read, str(tmp / "locked.fz"))

    # ---------------------------------------------------------------- a photo at an angle: the perspective is known
    H = np.array([[0.30, 0.02, 200], [0.015, -0.30, 1500], [6e-6, 9e-6, 1.0]])
    photo = tmp / "photo.png"
    im = Image.new("RGB", (2200, 1700), (20, 90, 40))
    d = ImageDraw.Draw(im)
    for z in WANTED.values():
        if z[3] == TOP:
            u, v = pop.transform(H, z[:2])[0]
            d.ellipse((u - 3, v - 3, u + 3, v + 3), fill="white")
    im.save(photo)
    on_photo = lambda name, pin="": pop.transform(H, board_file.read(str(tmp / "b.cad")).where(name, pin)[:2])[0]
    anchor = lambda name, dx=0, dy=0: ["--anchor", f"{name}={on_photo(*name.split(':'))[0] + dx:.1f},{on_photo(*name.split(':'))[1] + dy:.1f}"]
    every = ["H1", "H2", "H3", "H4", "U1", "U2", "U3", "U4:1"]
    fit_args = lambda anchors, board="b.cad", side="top", ph=photo: ["fit", str(ph), "--board", str(tmp / board) if "NexusBV" not in board else board, "--side", side] + sum(anchors, [])
    fit_file = Path(str(photo) + ".fit.json")
    old_fit_file = Path(str(photo) + ".привязка.json")

    out = run(*fit_args([anchor(x) for x in every]))
    expect("fit with perspective: " + out[-90:].strip(), t("with perspective", "с перспективой") in out and json.loads(fit_file.read_text(encoding="utf-8"))["error_mm"] < 0.1)
    H2 = np.array(json.loads(fit_file.read_text(encoding="utf-8"))["matrix"])
    expect("a point that was not among the anchors is in its place", math.dist(pop.transform(H2, WANTED["PR245", "2"][:2])[0], on_photo("PR245", "2")) < 1)
    before = photo.read_bytes()
    out = run("point", photo, "pr245", "2", "--net", "NET_PR245_2", "--out", tmp / "point.png")
    expect("point: the net and the side are named", "NET_PR245_2" in out and t("side top", "сторона верх") in out and WARNING not in out)
    with Image.open(tmp / "point.png") as picture:
        expect("point: the whole view and the close-up side by side", picture.width > 1500)
        a = np.array(picture.convert("RGB")).astype(int)
        red = np.argwhere((a[:, 920:, 0] > 200) & (a[:, 920:, 1] < 30) & (a[:, 920:, 2] < 30))
        expect("point: there is a red circle", len(red) > 200)
    expect("the photo is untouched", photo.read_bytes() == before)
    expect("a part without a pin", "R3215" not in run("point", photo, "U2", "--out", tmp / "point2.png") and (tmp / "point2.png").exists())
    expect("numbers by order: a warning", t("the order in the file", "порядок в файле") in (run(*fit_args([anchor(x) for x in every], "plain.brd")), run("point", photo, "PR245", "1", "--out", tmp / "point.png"))[1])
    run(*fit_args([anchor(x) for x in every]))
    expect("overlay", t("parts", "деталей") in run("overlay", photo, "--around", "PR245", "--out", tmp / "overlay.png"))
    refusal("another net", t("expected GND", "а ждали GND"), run, "point", photo, "PR245", "2", "--net", "GND", "--out", tmp / "no.png")
    refusal("a part of the other side", t("on the bottom side", "на стороне «низ»"), run, "point", photo, "PU9", "1", "--out", tmp / "no.png")
    refusal("no such part", t("no PR999", "нет PR999"), run, "point", photo, "PR999", "1", "--out", tmp / "no.png")
    refusal("no such pin", t("no pin 3", "нет вывода 3"), run, "point", photo, "PR245", "3", "--out", tmp / "no.png")
    refusal("overwrite the photo", t("not overwritten", "не затираю"), run, "point", photo, "PR245", "1", "--out", photo)
    library, photos = ("X:/library", "Y:/photos") if os.name == "nt" else ("/library", "/photos")
    for target in (library + "/no.png", photos + "/no.png", str(Path.home() / "Desktop" / "no.png")):
        refusal(f"point writes to {target}", t("write only", "пишу только"), run, "point", photo, "PR245", "1", "--out", target)
        refusal(f"overlay writes to {target}", t("write only", "пишу только"), run, "overlay", photo, "--around", "PR245", "--out", target)
    expect("no picture after a refusal", not (tmp / "no.png").exists())

    # ---------------------------------------------------------------- Russian commands and a fit file from before the translation
    out = run("привязать", photo, "--борда", tmp / "b.cad", "--сторона", "верх", *["--опора" if x == "--anchor" else x for x in sum([anchor(x) for x in every], [])])
    expect("Russian names: fit", t("fitted", "привязано") in out and json.loads(fit_file.read_text(encoding="utf-8"))["side"] == TOP)
    out = run("точка", photo, "PR245", "2", "--цепь", "NET_PR245_2", "--сосед", "U2", "--поле", "60", "--в", tmp / "point.png")
    expect("Russian names: point", "NET_PR245_2" in out)
    expect("Russian names: overlay", t("parts", "деталей") in run("наложить", photo, "--около", "PR245", "--поле", "12", "--в", tmp / "overlay.png"))
    new = json.loads(fit_file.read_text(encoding="utf-8"))
    old = {"sha256": new["sha256"], "размер": new["size"], "борда": new["board"], "сторона": "верх", "вид": "с перспективой", "ошибка_мм": new["error_mm"], "матрица": new["matrix"],
           "опоры": [{"деталь": x["part"], "вывод": x["pin"], "борда": x["board"], "фото": x["photo"]} for x in new["anchors"]]}
    fit_file.unlink()
    old_fit_file.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    expect("an old fit file is read", "NET_PR245_2" in run("point", photo, "PR245", "2", "--net", "NET_PR245_2", "--out", tmp / "point.png"))
    refusal("an old fit file: the side is understood", t("on the bottom side", "на стороне «низ»"), run, "point", photo, "PU9", "1", "--out", tmp / "no.png")
    run(*fit_args([anchor(x) for x in every]))
    expect("a new fit replaces the old file", fit_file.exists() and not old_fit_file.exists())

    im.save(tmp / "scan.png")
    middle = board_file.read(str(tmp / "b.cad")).where
    straight = [["--anchor", f"{x}={middle(x)[0] * 0.3 + 100:.1f},{1400 - middle(x)[1] * 0.3:.1f}"] for x in ("H1", "H2", "H3", "U1", "U2")]
    expect("scan: five anchors are enough, flat", t("flat", "плоское") in run(*fit_args(straight, ph=tmp / "scan.png")))
    expect("a point away from the anchors: a warning", t("away from the anchors", "в стороне от опор") in run("point", tmp / "scan.png", "H4", "--out", tmp / "point.png"))

    (tmp / "line.cad").write_bytes(gencad({f"L{i}": (TOP, 1000 * i, 1000 * i, 0, "U") for i in range(1, 6)}, {}))
    for name, word, anchors, extra in (
        ("one anchor is shifted", t("Without U2 it fits", "Без U2 сходится"), [anchor(x) for x in every if x != "U2"] + [anchor("U2", 90, 40)], {}),
        ("too few anchors", t("five different", "нужно пять"), [anchor(x) for x in every[:4]], {}),
        ("one anchor five times", t("five different", "нужно пять"), [anchor("U1")] * 5, {}),
        ("the other side", t("check the side", "проверить сторону"), [anchor(x) for x in every], {"side": "bottom"}),
        ("only holes", t("almost all holes", "отверстия"), [anchor(x) for x in ("H1", "H2", "H3", "H4", "U1")], {}),
        ("anchors on a line", t("on one line", "на одной линии"), [["--anchor", f"{x}={100 + i * 90},{100 + i * 90}"] for i, x in enumerate(("L1", "L2", "L3", "L4", "L5"))], {"board": "line.cad"}),
        ("an anchor outside the photo", t("outside the photo", "вне фото"), [anchor(x) for x in every[:-1]] + [["--anchor", "U4=9000,10"]], {}),
        ("an unclear anchor", t("PART=x,y", "нужно ДЕТАЛЬ=x,y"), [["--anchor", "U1 100 200"]], {}),
    ):
        fit_file.write_text("old", encoding="utf-8")
        old_fit_file.write_text("old", encoding="utf-8")
        refusal(name, word, run, *fit_args(anchors, **extra))
        expect(f"{name}: the old fit is removed", not fit_file.exists() and not old_fit_file.exists())
    refusal("not fitted", t("run \"fit\" first", "сначала «fit»"), run, "point", photo, "PR245", "1", "--out", tmp / "no.png")
    run(*fit_args([anchor(x) for x in every]))
    im.putpixel((0, 0), (1, 2, 3))
    im.save(photo)
    refusal("the photo was replaced", t("fit it again", "привязать заново"), run, "point", photo, "PR245", "1", "--out", tmp / "no.png")
    for where in (library + "/none.jpg", photos + "/none.jpg"):
        refusal(f"photo {where}", t("copy the photo", "скопировать"), pop.main, fit_args([anchor(x) for x in every], ph=where))

    # ---------------------------------------------------------------- NexusBV: the answers are made up, the export has the real layout of .nbv
    def program(board="A.fz", data=None, parts=len(PARTS), then=None):
        asked = [0]

        def ask(calls, check=None):
            out = []
            for name, a in calls:
                if name == "export_nbv":
                    if data:
                        Path(a["path"]).write_bytes(data)
                    out.append("NEXUSBV_NBV_EXPORTED" if data else "Failed")
                else:
                    asked[0] += 1
                    out.append(f"Active board: {then if then and asked[0] > 1 else board}\nComponents: {parts}")
            return out
        return ask

    viewer.ask = program(data=nbv())
    out = run(*fit_args([anchor(x) for x in every], "NexusBV:a.f"))
    expect("NexusBV: the export is next to the photo and named", (tmp / "A.nbv").exists() and "A.nbv" in out)
    viewer.ask = None                                                 # the program is not needed any more
    expect("NexusBV: a point is placed on a pin", "NET_PR245_2" in run("point", photo, "PR245", "2", "--net", "NET_PR245_2", "--out", tmp / "point.png"))
    expect("NexusBV: overlay works", t("parts", "деталей") in run("overlay", photo, "--around", "U1", "--out", tmp / "overlay.png"))
    refusal("NexusBV: another net", t("expected GND", "а ждали GND"), run, "point", photo, "PR245", "2", "--net", "GND", "--out", tmp / "no.png")
    refusal("NexusBV: no such pin", t("no pin 9", "нет вывода 9"), run, "point", photo, "PR245", "9", "--out", tmp / "no.png")
    previous = (tmp / "A.nbv").read_bytes()
    for name, word, ask, expected in (
        ("another board", t("another board", "другую борду"), program(data=nbv()), "B77"), ("no board", t("no board is open", "не открыта"), program(board="", data=nbv()), ""),
        ("did not write", t("did not write", "не записала"), program(), ""), ("fewer parts than in the program", t("the program has 99 parts", "в программе деталей 99"), program(data=nbv(), parts=99), ""),
        ("the board was switched meanwhile", t("switched", "сменили"), program(data=nbv(), then="C.fz"), ""), ("the export is cut short", t("could not parse", "разобрать не вышло"), program(data=nbv()[:-300]), "")):
        viewer.ask = ask
        refusal("export, " + name, word, board_file.export, str(tmp), expected)
        expect(f"export, {name}: the previous one is intact, no stray files", (tmp / "A.nbv").read_bytes() == previous and [f.name for f in tmp.glob("A*")] == ["A.nbv"])

    for name, word, spoil in (
        ("another net on a pin", t("parts read", "прочитано деталей"), lambda x: x.replace(packed("NET_U1_2") + packed("2"), packed("NET_U1_X") + packed("2"))),
        ("more parts promised", t("parts read", "прочитано деталей"), lambda x: x.replace(struct.pack("<Q", len(PARTS)) + packed("H1"), struct.pack("<Q", len(PARTS) + 1) + packed("H1"))),
        ("another version", t("another version of the export", "другая версия экспорта"), lambda x: x.replace(b"PAYLOAD_2", b"PAYLOAD_3")),
        ("a byte of a pin is missing", t("could not parse", "разобрать не вышло"), lambda x: x.replace(b"\xff" * 4 + packed("NET_U1_2") + packed("2"), b"\xff" * 3 + packed("NET_U1_2") + packed("2")))):
        (tmp / "spoiled.nbv").write_bytes(nbv(spoil))
        refusal("spoiled .nbv, " + name, word, board_file.read, str(tmp / "spoiled.nbv"))

    # ---------------------------------------------------------------- board.py: its commands on made-up answers
    def server(pin_side="T", on_pin="NET_PR245_2"):
        def ask(calls, check=None):
            out = []
            for name, a in calls:
                if name == "export_nbv":
                    Path(a["path"]).write_bytes(nbv())
                selected = f"\nSelected component: PR245\nSelected pin: 2: {on_pin} [T]" if len(calls) == 5 and len(out) == 4 else ""
                out.append({"get_board_state": f"Active board: A.fz\nSide: T\nComponents: {len(PARTS)}{selected}",
                            "get_component_info": f"Component {a['refdes']} not found" if a.get("refdes") == "PR999" else "Value field: 10K\n  1: NET_PR245_1 [T]\n  2: NET_PR245_2 [T]",
                            "get_net_info": f"Net {a.get('net')}: PR245", "list_components": f"Found {a.get('query')}",
                            "get_view_state": json.dumps({"side": pin_side, "world_to_view": {"m11": 1, "m12": 0, "m21": 0, "m22": 1}})}.get(name, "ok"))
                if check:
                    check(out)
            return out
        return ask

    viewer.ask = server()
    show = lambda *args: output(viewer.main, list(args))
    for english_name, russian_name in (("what", "что"), ("part PR245", "деталь PR245"), ("net GND", "цепь GND"), ("search BQ24780", "искать BQ24780"),
                                       ("near PR245 2 --board A.f", "рядом PR245 2 --борда A.f"), ("point PR245 2 --net NET_PR245_2", "точка PR245 2 --цепь NET_PR245_2")):
        out = show(*english_name.split())
        expect(f"board.py: {english_name} and {russian_name} say the same", out.strip() and out == show(*russian_name.split()))
    expect("board.py: near names a part, its value and the distance", "U2 10K" in show("near", "PR245") and t("mm", "мм") in show("near", "PR245"))
    viewer.ask = server(pin_side="B")
    expect("board.py: the other side is on the screen: no directions", t("not given", "не названы") in show("near", "PR245"))
    viewer.ask = server()
    refusal("board.py: another board", t("another board is open", "открыта другая борда"), viewer.main, ["point", "PR245", "2", "--board", "B77"])
    refusal("board.py: another net", t("expected GND", "а ждали GND"), viewer.main, ["point", "PR245", "2", "--net", "GND"])
    refusal("board.py: no such part", t("HAS NO PR999", "НЕТ PR999"), viewer.main, ["point", "PR999", "2"])
    refusal("board.py: no such pin", t("no pin 9", "нет вывода 9"), viewer.main, ["point", "PR245", "9"])
    viewer.ask = server(on_pin="GND")
    refusal("board.py: the wrong pin got selected", t("is on net GND", "цепь GND"), viewer.main, ["point", "PR245", "2"])


# ---------------------------------------------------------------- what is near a part
def made_part(side, x, y, n, pitch=20):
    part = board_file.Part(side)
    part.pins = {str(i + 1): (x + pitch * i, y, "") for i in range(n)}
    return part


around = board_file.Board("", "trial", {
    "PR1": made_part(TOP, 1000, 1000, 1), "PU1": made_part(TOP, 1000, 400, 33, 1), "PQ1": made_part(TOP, 1300, 1000, 3), "PL1": made_part(TOP, 1000, 1500, 2),
    "PC1": made_part(TOP, 1010, 1000, 2), "R2": made_part(TOP, 1000, 1010, 2), "RP1": made_part(TOP, 1000, 1020, 8), "H1": made_part(TOP, 1005, 1005, 1),
    "CN1": made_part(TOP, 200, 1000, 6), "U9": made_part(BOTTOM, 1001, 1001, 8), "D7": made_part(TOP, 1000, 9000, 2), "J1": made_part(BOTTOM, 0, 0, 50, 100), "Q8": made_part(BOTTOM, 2000, 0, 3)})
directions = lambda *a: {z[0]: z[3] for z in board_file.near(around, *a)}
LEFT, RIGHT, ABOVE, BELOW = t("to the left", "левее"), t("to the right", "правее"), t("above", "выше"), t("below", "ниже")
expect("near: only noticeable parts of its side, the nearest first, a large one is there", list(directions("PR1")) == ["PQ1", "PL1", "PU1"])
expect("near: without a view no directions are invented", set(directions("PR1").values()) == {""})
expect("near: straight view", directions("PR1", "", (1, 0, 0, 1)) == {"PQ1": RIGHT, "PL1": BELOW, "PU1": ABOVE})
expect("near: mirrored view", directions("PR1", "1", (-1, 0, 0, 1)) == {"PQ1": LEFT, "PL1": BELOW, "PU1": ABOVE})
expect("near: rotated by 90°", directions("PR1", "", (0, 1, -1, 0)) == {"PQ1": BELOW, "PL1": LEFT, "PU1": RIGHT})
expect("near: distance in mm", abs(board_file.near(around, "PR1")[0][2] - 7.62) < 0.01)
expect("near: the point is inside a long connector", directions("Q8", "", (1, 0, 0, 1))["J1"] == t("the point is inside its outline", "точка внутри её контура"))
expect("near: diagonally", board_file.direction(-10, -9) == t("above and to the left", "выше и левее") and board_file.direction(9, 10) == t("below and to the right", "ниже и правее"))
refusal("near: no such part", t("this board has no", "на этой борде нет"), board_file.near, around, "PR999")
expect("noticeable: connector CN1 yes, a capacitor and a resistor no", board_file.noticeable("CN1", 6) and not board_file.noticeable("PC12", 2) and not board_file.noticeable("PR700", 4)
       and board_file.noticeable("PL700", 2) and not board_file.noticeable("TP5", 1))

print(t(f"checks {total}, failed {failed}", f"проверок {total}, ошибок {failed}"))
sys.exit(1 if failed else 0)
