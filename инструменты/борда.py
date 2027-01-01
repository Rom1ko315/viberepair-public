# Борда, открытая в NexusBV 1.2.2: спросить и показать точку, не занимая мышь владельца. Проверено 27.12 вместе с ним на .cad и .fz.
#
#   python -I -X utf8 инструменты\борда.py что                      какая борда открыта и что на ней выделил владелец
#   python -I -X utf8 инструменты\борда.py деталь PU12 PR245        маркировка, сторона, выводы и цепи
#   python -I -X utf8 инструменты\борда.py цепь 24780_ACDET         все детали и выводы цепи
#   python -I -X utf8 инструменты\борда.py искать BQ24780           по маркировке, номеру или цепи
#   python -I -X utf8 инструменты\борда.py точка PR245 2 [масштаб] [--борда Z8EMB8C0] [--цепь 24780_ACDET]
#                                                                   выделить вывод и приблизить (по умолчанию 1.2; вся плата — около 0.17)
#   python -I -X utf8 инструменты\борда.py рядом PR245 [2] [--борда …] кто стоит возле детали: микросхемы, транзисторы, дроссели, разъёмы; «точка» печатает это сама
#   --борда (часть имени файла) и --цепь — из предыдущего ответа «деталь»: открыта другая борда или на выводе другая цепь — точка не показывается.
#
# Борду открывать командой explorer.exe "путь к борде", не запуском nexusbv.exe: у того Windows держит отдельные настройки, и связь рвётся. «точка» двигает вид владельца:
# только когда он ждёт точку. Борду не правит. Координаты для «рядом» берёт из экспорта
# во временную папку, он сразу удаляется.
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading

# Где лежит nexusbv_mcp.exe: переменная NEXUSBV_MCP. Сервер брать из той же папки, откуда запущена программа, иначе он не ответит:, и наоборот (проверено 27.12).
EXES = [os.environ.get("NEXUSBV_MCP", ""), r"C:\Program Files\NexusBV\nexusbv_mcp.exe"]


def ask(calls, check=None):
    """Выполнить вызовы: [(инструмент, аргументы)] → [текст ответа]. Пробует оба пути к серверу.
    check(ответы) зовётся после каждого ответа и может прервать работу до следующего вызова."""
    for exe in filter(os.path.exists, EXES):
        out = session(exe, calls, check)
        if out is not None:
            return out
    sys.exit("NexusBV не отвечает. Открыть борду в версии 1.2.2: explorer.exe \"путь к борде\"; если открыта — Options → MCP включить.")


def session(exe, calls, check=None):
    """Один запуск сервера; None — программа ему не ответила."""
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
            out.append("\n".join(x.get("text", "") for x in r.get("content", []) if x.get("type") == "text") or "нет ответа")
            if "Failed to send command" in out[-1]:
                return None
            if check:
                check(out)
    finally:
        p.stdin.close()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()                                            # свой же процесс, запущенный выше
    return out


def state(text):
    """Из ответа get_board_state: борда, сторона, что выделено."""
    d = dict(x.split(": ", 1) for x in text.splitlines() if ": " in x)
    print("борда:", d.get("Active board", "не открыта"), "| сторона:", {"T": "верх", "B": "низ"}.get(d.get("Side"), "?"), "| схема:", d.get("Attached schematic/PDF", "?"))
    if "Selected component" in d:
        print("выделено:", d["Selected component"], "|", d.get("Selected component info", ""), "| вывод", d.get("Selected pin", "не выбран"))
    return d


def fields(text):
    return dict(x.split(": ", 1) for x in text.splitlines() if ": " in x)


def pin_net(text, refdes, pin):
    """Цепь вывода из ответа о детали; None — вывода там нет или формат другой."""
    for x in text.splitlines():
        m = re.match(rf"\W*(?:(?:pin|вывод)\s+)?(?:{re.escape(refdes)}[\s.:]+)?{re.escape(pin)}\s*(?::|->|→|=|\|)\s*(.+?)(?:\s*\[\w\])?$", x.strip(), re.I)
        if m:
            return m[1]
    return None


def show_point(refdes, pin, zoom, board="", net=""):
    """Показать вывод. Борда, деталь и цепь сверяются до выделения и после: владелец мог переключить борду между командами."""
    refdes, seen = refdes.upper(), {}

    def stop(why):
        sys.exit(f"ТОЧКА НЕ ПОКАЗАНА: {why}. Владельца к точке не вести")

    def check(out):
        if len(out) == 1:
            seen["борда"] = fields(out[0]).get("Active board", "")
            if not seen["борда"]:
                stop("борда не открыта или NexusBV не ответила")
            if board and board.lower() not in seen["борда"].lower():
                stop(f"открыта другая борда, {seen['борда']}, а ждали {board}")
        if len(out) == 2:
            if "not found" in out[1]:
                state(out[0])
                stop(f"НА ЭТОЙ БОРДЕ НЕТ {refdes}: номер с другой платы или ревизии")
            if out[1] == "нет ответа":
                stop("нет ответа о детали")
            seen["цепь"] = pin_net(out[1], refdes, pin)
            if not seen["цепь"]:
                stop(f"у {refdes} в списке нет вывода {pin} с цепью: проверить номер вывода командой «деталь»")
            if net and seen["цепь"].upper() != net.upper():
                stop(f"на выводе {refdes}:{pin} цепь {seen['цепь']}, а ждали {net}")

    first = ("get_board_state", {})
    r = ask([first, ("get_component_info", {"refdes": refdes}), ("select_pin", {"refdes": refdes, "pin": pin}), ("set_view_state", {"zoom": zoom}), first], check)
    d = state(r[4])
    if d.get("Active board") != seen["борда"]:
        stop(f"пока показывал, борду сменили: была {seen['борда']}, стала {d.get('Active board', 'не открыта')}")
    if d.get("Selected component", "").upper() != refdes or not d.get("Selected pin", "").upper().startswith(pin.upper() + ":"):
        stop("выделено не то, что просили; повторить")
    now = d["Selected pin"].split(":", 1)[1].split("[")[0].strip()
    if now.upper() != seen["цепь"].upper():
        stop(f"на выделенном выводе цепь {now or 'не названа'}, а ждали {seen['цепь']}")


def near(refdes, pin="", board=""):
    """Соседи детали: стороны света — как сейчас на экране владельца."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import борда_файл as bf
    refdes = refdes.upper()
    try:
        with tempfile.TemporaryDirectory() as d:
            b = bf.прочитать(bf.экспорт(d, board))
        side = b.где(refdes, pin)[3]
        v = json.loads(ask([("get_view_state", {})])[0])
        m, seen = v["world_to_view"], {"T": bf.ВЕРХ, "B": bf.НИЗ}.get(v.get("side")) == side
        rows = bf.рядом(b, refdes, pin, [m["m11"], m["m12"], m["m21"], m["m22"]] if seen else None)
    except (bf.НеЧитается, OSError, ValueError, KeyError, TypeError) as e:
        print(f"соседей не узнал: {e}")
        return
    if not rows:
        print(f"рядом с {refdes} на стороне «{side}» нет заметных деталей")
        return
    info = [fields(x).get("Value field", "") for x in ask([("get_component_info", {"refdes": r[0]}) for r in rows])]
    print(f"рядом с {refdes}, сторона «{side}», направления " + ("как сейчас на экране:" if seen else "не названы: на экране другая сторона, сначала «точка»"))
    for (name, pins, mm, where), what in zip(rows, info):
        print(f"  {name}" + (f" {what}" if what else "") + f", выводов {pins}: " + (f"{where}, " if where else "") + f"{mm:.1f} мм")


def main(a):
    opt = {}
    for k in ("--борда", "--цепь"):
        if k in a[:-1]:
            i = a.index(k)
            opt[k] = a[i + 1]
            a = a[:i] + a[i + 2:]
    if not a or a[0] not in ("что", "деталь", "цепь", "искать", "точка", "рядом") or a[0] != "что" and len(a) < 2:
        sys.exit("нужно: что | деталь НОМЕР … | цепь ИМЯ … | искать СЛОВО | точка НОМЕР ВЫВОД [масштаб] | рядом НОМЕР [ВЫВОД]")
    first = ("get_board_state", {})
    if a[0] == "что":
        state(ask([first])[0])
        return
    if a[0] == "точка":
        if len(a) < 3:
            sys.exit("нужен вывод: точка PR245 2")
        show_point(a[1], a[2], float(a[3]) if len(a) > 3 else 1.2, opt.get("--борда", ""), opt.get("--цепь", ""))
        near(a[1], a[2], opt.get("--борда", ""))
        return
    if a[0] == "рядом":
        near(a[1], a[2] if len(a) > 2 else "", opt.get("--борда", ""))
        return
    tool, field = {"деталь": ("get_component_info", "refdes"), "цепь": ("get_net_info", "net"), "искать": ("list_components", "query")}[a[0]]
    r = ask([first] + [(tool, {field: x}) for x in a[1:]])
    board = state(r[0]).get("Active board", "")
    if a[0] == "деталь" and board:
        print(f'показать вывод: борда.py точка {a[1].upper()} ВЫВОД --борда "{board}" --цепь ЦЕПЬ')
    for x in r[1:]:
        print("\n" + "\n".join(l for l in x.splitlines() if l.strip() and not l.startswith(("Source:", "Board:", "No connect"))))


if __name__ == "__main__":
    main(sys.argv[1:])
