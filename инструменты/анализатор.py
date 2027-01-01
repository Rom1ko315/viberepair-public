# Запись логического анализатора 24 МГц / 8 каналов владельца (USB 0925:3881, «Saleae LLC, Logic»), без sigrok.
# sigrok-cli 0.7.2 с ним не работает: чужую прошивку прибор не принимает (LIBUSB_ERROR_PIPE). Здесь старый протокол Saleae Logic:
# команда 01 <делитель> в точку 0x01, дальше байты подряд из точки 0x82, бит 0 — CH1. Драйвер — WinUSB (ставится Zadig). Подобрано 31.12.2026.
#
#   python -X utf8 инструменты\анализатор.py ФАЙЛ.bin [--мгц 2] [--секунд 40] [--ждать БИТЫ] [--терпеть 900]
#   --ждать 0x0C   писать начинать, когда на любом из этих каналов появится высокий уровень (0x0C — CH3 и CH4), после хотя бы секунды тишины; две секунды до этого тоже останутся
#   --терпеть      сколько секунд ждать, потом выйти
# В сам прибор ничего не прошивается, ему уходит одна команда скорости.
# Дальше: sigrok-cli -i ФАЙЛ.bin -I binary:numchannels=8:samplerate=2000000 -P i2c:scl=2:sda=3:address_format=unshifted -A i2c
import argparse
import collections
import ctypes as C
import re
import subprocess
import time
from ctypes import wintypes as W

БЛОК, В_ОЧЕРЕДИ = 65536, 32
k, w = C.WinDLL("kernel32", use_last_error=True), C.WinDLL("winusb", use_last_error=True)


class OVERLAPPED(C.Structure):
    _fields_ = [("a", C.c_void_p), ("b", C.c_void_p), ("o", C.c_ulonglong), ("hEvent", W.HANDLE)]


k.CreateFileW.restype = W.HANDLE
k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
k.CreateEventW.restype = W.HANDLE
k.CreateEventW.argtypes = [C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
k.ResetEvent.argtypes = [W.HANDLE]
k.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
k.CloseHandle.argtypes = [W.HANDLE]
w.WinUsb_Initialize.argtypes = [W.HANDLE, C.POINTER(C.c_void_p)]
w.WinUsb_WritePipe.argtypes = w.WinUsb_ReadPipe.argtypes = [C.c_void_p, C.c_ubyte, C.c_void_p, W.ULONG, C.c_void_p, C.c_void_p]
w.WinUsb_GetOverlappedResult.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, W.BOOL]
w.WinUsb_AbortPipe.argtypes = w.WinUsb_ResetPipe.argtypes = [C.c_void_p, C.c_ubyte]
w.WinUsb_SetPipePolicy.argtypes = [C.c_void_p, C.c_ubyte, W.ULONG, W.ULONG, C.c_void_p]
w.WinUsb_Free.argtypes = [C.c_void_p]


def открыть():
    ветка = r"HKLM\SYSTEM\CurrentControlSet\Enum\USB\VID_0925&PID_3881"
    r = subprocess.run(["reg", "query", ветка, "/s"], capture_output=True, text=True, errors="replace").stdout
    for q in set(re.findall(r"DeviceInterfaceGUIDs?\s+REG_\w+\s+(\{[^}]+\})", r)):
        for i in set(re.findall(r"VID_0925&PID_3881\\([^\\\r\n]+)", r)):
            h = k.CreateFileW("\\\\?\\usb#vid_0925&pid_3881#" + i.lower() + "#" + q, 0xC0000000, 3, None, 3, 0x40000080, None)
            if h not in (None, W.HANDLE(-1).value):
                u = C.c_void_p()
                if w.WinUsb_Initialize(h, C.byref(u)):
                    return h, u
    raise SystemExit("анализатор не открылся: вставлен ли в USB, стоит ли драйвер WinUSB, не занят ли другой программой")


def поток(u, мгц):
    """Блоки по 64 КБ подряд: 32 запроса всегда стоят в очереди, поэтому паузы Python не рвут запись."""
    делитель = round(48 / мгц) - 1
    if not 1 <= делитель <= 255 or abs(48 / (делитель + 1) - мгц) > 1e-6:
        raise SystemExit("частота: 48 делится на неё нацело, от 0,1875 до 24")
    да = C.c_ubyte(1)
    w.WinUsb_ResetPipe(u, 0x82)
    w.WinUsb_SetPipePolicy(u, 0x82, 7, 1, C.byref(да))                # RAW_IO
    очередь = []
    for _ in range(В_ОЧЕРЕДИ):
        o = OVERLAPPED()
        o.hEvent = k.CreateEventW(None, True, False, None)
        очередь.append(((C.c_ubyte * БЛОК)(), o))

    def поставить(б, o):
        k.ResetEvent(o.hEvent)
        if not w.WinUsb_ReadPipe(u, 0x82, б, БЛОК, None, C.byref(o)) and C.get_last_error() != 997:
            raise SystemExit(f"чтение не встало, ошибка {C.get_last_error()}")

    for б, o in очередь:
        поставить(б, o)
    ком, n = (C.c_ubyte * 2)(1, делитель), W.ULONG()
    if not w.WinUsb_WritePipe(u, 1, ком, 2, C.byref(n), None):
        raise SystemExit(f"команда не принята, ошибка {C.get_last_error()}")
    try:
        while True:
            for б, o in очередь:
                if k.WaitForSingleObject(o.hEvent, 3000):
                    raise SystemExit("данные перестали идти: анализатор выдернули или он захлебнулся")
                if not w.WinUsb_GetOverlappedResult(u, C.byref(o), C.byref(n), False) or n.value != БЛОК:
                    raise SystemExit(f"блок неполный: {n.value}, ошибка {C.get_last_error()}")
                yield bytes(б)
                поставить(б, o)
    finally:
        w.WinUsb_AbortPipe(u, 0x82)
        for б, o in очередь:
            k.WaitForSingleObject(o.hEvent, 500)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("файл")
    p.add_argument("--мгц", type=float, default=2)
    p.add_argument("--секунд", type=float, default=40)
    p.add_argument("--ждать", type=lambda s: int(s, 0), default=0)
    p.add_argument("--терпеть", type=float, default=900)
    a = p.parse_args()
    h, u = открыть()
    в_сек = a.мгц * 1e6 / БЛОК
    до, надо = collections.deque(maxlen=round(2 * в_сек)), round(a.секунд * в_сек)
    низкие = bytes(x for x in range(256) if not x & a.ждать)
    начало, всего, записано, время_пуска, тихо = time.perf_counter(), 0, 0, None, 0
    print("пишу" if not a.ждать else f"жду уровень на битах {a.ждать:#04x}", flush=True)
    with open(a.файл, "xb") as f:
        for б in поток(u, a.мгц):
            всего += 1
            if время_пуска is None:
                низко = a.ждать and len(б.translate(None, низкие)) < БЛОК // 2
                if низко or a.ждать and тихо < в_сек:                      # сначала секунда тишины подряд, потом подъём
                    if низко and тихо < в_сек <= тихо + 1:
                        print("питания нет, жду подъёма", flush=True)
                    тихо = тихо + 1 if низко else 0
                    до.append(б)
                    if time.perf_counter() - начало > a.терпеть:
                        print("не дождался")
                        break
                    continue
                время_пуска = time.perf_counter() - начало
                f.write(b"".join(до))
                print(f"пуск на {время_пуска:.1f} с, до него в файле {len(до) * БЛОК / a.мгц / 1e6:.3f} с", flush=True)
            f.write(б)
            записано += 1
            if записано >= надо:
                break
        t = time.perf_counter() - начало
    w.WinUsb_Free(u)
    k.CloseHandle(h)
    print(f"готово: после пуска {записано * БЛОК / a.мгц / 1e6:.2f} с; отсчётов по часам {всего * БЛОК / t / 1e6:.3f} млн/с при заданных {a.мгц:g}")


if __name__ == "__main__":
    main()
