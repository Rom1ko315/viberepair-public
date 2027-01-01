"""The board open in NexusBV 1.2.2: ask about it and show a point without taking the repairer's mouse. Checked with the repairer on .cad and .fz.

  python -I -X utf8 tools/board.py what                      which board is open and what the repairer has selected on it
  python -I -X utf8 tools/board.py part PU12 PR245           marking, side, pins and nets
  python -I -X utf8 tools/board.py net 24780_ACDET           all parts and pins of the net
  python -I -X utf8 tools/board.py search BQ24780            by marking, number or net
  python -I -X utf8 tools/board.py point PR245 2 [zoom] [--board Z8EMB8C0] [--net 24780_ACDET]
                                                             select the pin and zoom in (1.2 by default; the whole board is about 0.17)
  python -I -X utf8 tools/board.py near PR245 [2] [--board …]   what stands around the part: chips, transistors, inductors, connectors; "point" prints it too

--board (a part of the file name) and --net come from the previous answer of "part": if another board is open or the pin is on another net,
the point is not shown.

Open a board with: explorer.exe "path to the board", not by starting nexusbv.exe: Windows keeps separate settings for that one and the link breaks.
"point" moves the repairer's view: use it only when they are waiting for a point. The board is not edited. Coordinates for "near" come from
an export into a temporary folder, which is deleted at once.
Where nexusbv_mcp.exe is: the NEXUSBV_MCP variable. It must come from the same folder the program was started from, otherwise it will not answer."""
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lang import t, english  # noqa: E402

EXES = [os.environ.get("NEXUSBV_MCP", ""), r"C:\Program Files\NexusBV\nexusbv_mcp.exe"]
NO_ANSWER = t("no answer", "нет ответа")
COMMANDS = {"что": "what", "деталь": "part", "цепь": "net", "искать": "search", "точка": "point", "рядом": "near"}
OPTIONS = {"--борда": "--board", "--цепь": "--net"}
HELP_RU = """Борда, открытая в NexusBV 1.2.2: спросить и показать точку, не занимая мышь владельца. Проверено вместе с ним на .cad и .fz.

  python -I -X utf8 tools/board.py what                      какая борда открыта и что на ней выделил владелец
  python -I -X utf8 tools/board.py part PU12 PR245           маркировка, сторона, выводы и цепи
  python -I -X utf8 tools/board.py net 24780_ACDET           все детали и выводы цепи
  python -I -X utf8 tools/board.py search BQ24780            по маркировке, номеру или цепи
  python -I -X utf8 tools/board.py point PR245 2 [масштаб] [--board Z8EMB8C0] [--net 24780_ACDET]
                                                             выделить вывод и приблизить (по умолчанию 1.2; вся плата — около 0.17)
  python -I -X utf8 tools/board.py near PR245 [2] [--board …]   кто стоит возле детали: микросхемы, транзисторы, дроссели, разъёмы; «point» печатает это сама

--board (часть имени файла) и --net — из предыдущего ответа «part»: открыта другая борда или на выводе другая цепь — точка не показывается.

Борду открывать командой explorer.exe "путь к борде", не запуском nexusbv.exe: у того Windows держит отдельные настройки, и связь рвётся.
«point» двигает вид владельца: только когда он ждёт точку. Борду не правит. Координаты для «near» берёт из экспорта во временную папку, он сразу удаляется.
Где лежит nexusbv_mcp.exe: переменная NEXUSBV_MCP. Сервер брать из той же папки, откуда запущена программа, иначе он не ответит."""


def ask(calls, check=None):
    """Make the calls: [(tool, arguments)] → [text of the answer]. Tries both paths to the server.
    check(answers) is called after every answer and can stop the work before the next call."""
    for exe in filter(os.path.exists, EXES):
        out = session(exe, calls, check)
        if out is not None:
            return out
    sys.exit(t("NexusBV does not answer. Open the board in version 1.2.2: explorer.exe \"path to the board\"; if it is open — Options → MCP, turn it on.",
               "NexusBV не отвечает. Открыть борду в версии 1.2.2: explorer.exe \"путь к борде\"; если открыта — Options → MCP включить."))


def session(exe, calls, check=None):
    """One run of the server; None — the program did not answer it."""
    p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    got = queue.Queue()
    threading.Thread(target=lambda: [got.put(x) for x in iter(p.stdout.readline, b"")], daemon=True).start()

    def send(**m):
        p.stdin.write((json.dumps({"jsonrpc": "2.0", **m}) + "\n").encode("utf-8"))
        p.stdin.flush()

    def wait(i):
        while True:
            try:
                m = json.loads(got.get(timeout=15).decode("utf-8", "replace"))
            except queue.Empty:
                return {}
            except ValueError:
                continue
            if m.get("id") == i:
                return m

    out = []
    try:
        send(id=1, method="initialize", params={"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "viberepair", "version": "1"}})
        wait(1)
        send(method="notifications/initialized")
        for i, (name, args) in enumerate(calls, 2):
            send(id=i, method="tools/call", params={"name": name, "arguments": args})
            r = wait(i).get("result", {})
            out.append("\n".join(x.get("text", "") for x in r.get("content", []) if x.get("type") == "text") or NO_ANSWER)
            if "Failed to send command" in out[-1]:
                return None
            if check:
                check(out)
    finally:
        p.stdin.close()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()                                            # our own process, started above
    return out


def state(text):
    """From the answer of get_board_state: the board, the side, what is selected."""
    d = fields(text)
    side = {"T": t("top", "верх"), "B": t("bottom", "низ")}.get(d.get("Side"), "?")
    print(t("board:", "борда:"), d.get("Active board", t("not open", "не открыта")), t("| side:", "| сторона:"), side,
          t("| schematic:", "| схема:"), d.get("Attached schematic/PDF", "?"))
    if "Selected component" in d:
        print(t("selected:", "выделено:"), d["Selected component"], "|", d.get("Selected component info", ""),
              t("| pin", "| вывод"), d.get("Selected pin", t("not selected", "не выбран")))
    return d


def fields(text):
    return dict(x.split(": ", 1) for x in text.splitlines() if ": " in x)


def pin_net(text, refdes, pin):
    """The net of the pin from the answer about the part; None — no such pin there or the format is different.
    The Russian word for "pin" in the pattern is for a program answering in Russian."""
    for x in text.splitlines():
        m = re.match(rf"\W*(?:(?:pin|вывод)\s+)?(?:{re.escape(refdes)}[\s.:]+)?{re.escape(pin)}\s*(?::|->|→|=|\|)\s*(.+?)(?:\s*\[\w\])?$", x.strip(), re.I)
        if m:
            return m[1]
    return None


def show_point(refdes, pin, zoom, board="", net=""):
    """Show a pin. The board, the part and the net are checked before the selection and after it: the repairer could switch boards between the commands."""
    refdes, seen = refdes.upper(), {}

    def stop(why):
        sys.exit(t(f"POINT NOT SHOWN: {why}. Do not send the repairer to it", f"ТОЧКА НЕ ПОКАЗАНА: {why}. Владельца к точке не вести"))

    def check(out):
        if len(out) == 1:
            seen["board"] = fields(out[0]).get("Active board", "")
            if not seen["board"]:
                stop(t("no board is open or NexusBV did not answer", "борда не открыта или NexusBV не ответила"))
            if board and board.lower() not in seen["board"].lower():
                stop(t(f"another board is open, {seen['board']}, expected {board}", f"открыта другая борда, {seen['board']}, а ждали {board}"))
        if len(out) == 2:
            if "not found" in out[1]:
                state(out[0])
                stop(t(f"THIS BOARD HAS NO {refdes}: the number is from another board or revision", f"НА ЭТОЙ БОРДЕ НЕТ {refdes}: номер с другой платы или ревизии"))
            if out[1] == NO_ANSWER:
                stop(t("no answer about the part", "нет ответа о детали"))
            seen["net"] = pin_net(out[1], refdes, pin)
            if not seen["net"]:
                stop(t(f"the list of {refdes} has no pin {pin} with a net: check the pin number with the command \"part\"",
                       f"у {refdes} в списке нет вывода {pin} с цепью: проверить номер вывода командой «part»"))
            if net and seen["net"].upper() != net.upper():
                stop(t(f"pin {refdes}:{pin} is on net {seen['net']}, expected {net}", f"на выводе {refdes}:{pin} цепь {seen['net']}, а ждали {net}"))

    first = ("get_board_state", {})
    r = ask([first, ("get_component_info", {"refdes": refdes}), ("select_pin", {"refdes": refdes, "pin": pin}), ("set_view_state", {"zoom": zoom}), first], check)
    d = state(r[4])
    if d.get("Active board") != seen["board"]:
        stop(t(f"the board was switched meanwhile: it was {seen['board']}, now it is {d.get('Active board', 'not open')}",
               f"пока показывал, борду сменили: была {seen['board']}, стала {d.get('Active board', 'не открыта')}"))
    if d.get("Selected component", "").upper() != refdes or not d.get("Selected pin", "").upper().startswith(pin.upper() + ":"):
        stop(t("something else is selected, not what was asked for; repeat", "выделено не то, что просили; повторить"))
    now = d["Selected pin"].split(":", 1)[1].split("[")[0].strip()
    if now.upper() != seen["net"].upper():
        stop(t(f"the selected pin is on net {now or 'without a name'}, expected {seen['net']}", f"на выделенном выводе цепь {now or 'не названа'}, а ждали {seen['net']}"))


def near(refdes, pin="", board=""):
    """Neighbours of the part: the directions are as on the repairer's screen now."""
    import board_file
    refdes = refdes.upper()
    try:
        with tempfile.TemporaryDirectory() as d:
            b = board_file.read(board_file.export(d, board))
        side = b.where(refdes, pin)[3]
        v = json.loads(ask([("get_view_state", {})])[0])
        m, seen = v["world_to_view"], {"T": board_file.TOP, "B": board_file.BOTTOM}.get(v.get("side")) == side
        rows = board_file.near(b, refdes, pin, [m["m11"], m["m12"], m["m21"], m["m22"]] if seen else None)
    except (board_file.Unreadable, OSError, ValueError, KeyError, TypeError) as e:
        print(t(f"neighbours unknown: {e}", f"соседей не узнал: {e}"))
        return
    side = board_file.side_name(side)
    if not rows:
        print(t(f"no noticeable parts around {refdes} on the {side} side", f"рядом с {refdes} на стороне «{side}» нет заметных деталей"))
        return
    info = [fields(x).get("Value field", "") for x in ask([("get_component_info", {"refdes": r[0]}) for r in rows])]
    print(t(f"around {refdes}, {side} side, directions ", f"рядом с {refdes}, сторона «{side}», направления ")
          + (t("as on the screen now:", "как сейчас на экране:") if seen else
             t("not given: the screen shows the other side, use \"point\" first", "не названы: на экране другая сторона, сначала «point»")))
    for (name, pins, mm, where), what in zip(rows, info):
        print(f"  {name}" + (f" {what}" if what else "") + t(f", pins {pins}: ", f", выводов {pins}: ") + (f"{where}, " if where else "") + t(f"{mm:.1f} mm", f"{mm:.1f} мм"))


def main(args=None):
    args, opt = english(sys.argv[1:] if args is None else args, OPTIONS), {}
    if not args or args[0] in ("-h", "--help"):
        print(t(__doc__, HELP_RU))
        sys.exit(0 if args else 1)
    for k in ("--board", "--net"):
        if k in args[:-1]:
            i = args.index(k)
            opt[k] = args[i + 1]
            args = args[:i] + args[i + 2:]
    args = english(args, COMMANDS)
    if not args or args[0] not in COMMANDS.values() or args[0] != "what" and len(args) < 2:
        sys.exit(t("usage: what | part NUMBER … | net NAME … | search WORD | point NUMBER PIN [zoom] | near NUMBER [PIN]",
                   "нужно: what | part НОМЕР … | net ИМЯ … | search СЛОВО | point НОМЕР ВЫВОД [масштаб] | near НОМЕР [ВЫВОД]"))
    first = ("get_board_state", {})
    if args[0] == "what":
        state(ask([first])[0])
        return
    if args[0] == "point":
        if len(args) < 3:
            sys.exit(t("a pin is needed: point PR245 2", "нужен вывод: point PR245 2"))
        show_point(args[1], args[2], float(args[3]) if len(args) > 3 else 1.2, opt.get("--board", ""), opt.get("--net", ""))
        near(args[1], args[2], opt.get("--board", ""))
        return
    if args[0] == "near":
        near(args[1], args[2] if len(args) > 2 else "", opt.get("--board", ""))
        return
    tool, field = {"part": ("get_component_info", "refdes"), "net": ("get_net_info", "net"), "search": ("list_components", "query")}[args[0]]
    r = ask([first] + [(tool, {field: x}) for x in args[1:]])
    active = state(r[0]).get("Active board", "")
    if args[0] == "part" and active:
        print(t(f'to show a pin: board.py point {args[1].upper()} PIN --board "{active}" --net NET',
                f'показать вывод: board.py point {args[1].upper()} ВЫВОД --board "{active}" --net ЦЕПЬ'))
    for x in r[1:]:
        print("\n" + "\n".join(l for l in x.splitlines() if l.strip() and not l.startswith(("Source:", "Board:", "No connect"))))


if __name__ == "__main__":
    main()
