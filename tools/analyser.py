"""Recording from a cheap logic analyser, 24 MHz / 8 channels (USB 0925:3881, "Saleae LLC, Logic"), without sigrok. Windows only.
sigrok-cli 0.7.2 does not work with this one: the device does not accept firmware from outside (LIBUSB_ERROR_PIPE). Here is the old Saleae Logic
protocol: command 01 <divider> to endpoint 0x01, then bytes one after another from endpoint 0x82, bit 0 is CH1. The driver is WinUSB
(installed with Zadig). Worked out on 2026-12-31.

  python -I -X utf8 tools/analyser.py FILE.bin [--mhz 2] [--seconds 40] [--wait BITS] [--patience 900]
  --wait 0x0C   start recording when any of these channels goes high (0x0C is CH3 and CH4), after at least a second of silence;
                the two seconds before that are kept too
  --patience    how many seconds to wait before giving up

Nothing is flashed into the device itself, it only gets one command that sets the speed. An existing file is not overwritten.
Next: sigrok-cli -i FILE.bin -I binary:numchannels=8:samplerate=2000000 -P i2c:scl=2:sda=3:address_format=unshifted -A i2c"""
import argparse
import collections
import ctypes as C
import functools
import os
import re
import subprocess
import sys
import time
from ctypes import wintypes as W

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # with -I the folder of the script is not in the path by itself
from lang import english, t  # noqa: E402

MANUAL = t(__doc__, """Запись дешёвого логического анализатора 24 МГц / 8 каналов (USB 0925:3881, «Saleae LLC, Logic»), без sigrok. Только Windows.
sigrok-cli 0.7.2 с ним не работает: чужую прошивку прибор не принимает (LIBUSB_ERROR_PIPE). Здесь старый протокол Saleae Logic:
команда 01 <делитель> в точку 0x01, дальше байты подряд из точки 0x82, бит 0 — CH1. Драйвер — WinUSB (ставится Zadig). Подобрано 31.12.2026.

  python -I -X utf8 tools/analyser.py ФАЙЛ.bin [--mhz 2] [--seconds 40] [--wait БИТЫ] [--patience 900]
  --wait 0x0C   писать начинать, когда на любом из этих каналов появится высокий уровень (0x0C — CH3 и CH4), после хотя бы секунды тишины;
                две секунды до этого тоже останутся
  --patience    сколько секунд ждать, потом выйти

В сам прибор ничего не прошивается, ему уходит одна команда скорости. Существующий файл не затирается.
Дальше: sigrok-cli -i ФАЙЛ.bin -I binary:numchannels=8:samplerate=2000000 -P i2c:scl=2:sda=3:address_format=unshifted -A i2c""")
OPTIONS = {"--мгц": "--mhz", "--секунд": "--seconds", "--ждать": "--wait", "--терпеть": "--patience"}
BLOCK, IN_QUEUE = 65536, 32


class OVERLAPPED(C.Structure):
    _fields_ = [("a", C.c_void_p), ("b", C.c_void_p), ("o", C.c_ulonglong), ("hEvent", W.HANDLE)]


@functools.lru_cache(None)
def windows():
    """The system libraries: (kernel32, winusb). Loaded only when the device is really needed."""
    if os.name != "nt":
        raise SystemExit(t("recording works only on Windows, through the WinUSB driver", "запись работает только в Windows, через драйвер WinUSB"))
    kernel, winusb = C.WinDLL("kernel32", use_last_error=True), C.WinDLL("winusb", use_last_error=True)
    kernel.CreateFileW.restype = W.HANDLE
    kernel.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
    kernel.CreateEventW.restype = W.HANDLE
    kernel.CreateEventW.argtypes = [C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
    kernel.ResetEvent.argtypes = [W.HANDLE]
    kernel.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
    kernel.CloseHandle.argtypes = [W.HANDLE]
    winusb.WinUsb_Initialize.argtypes = [W.HANDLE, C.POINTER(C.c_void_p)]
    winusb.WinUsb_WritePipe.argtypes = winusb.WinUsb_ReadPipe.argtypes = [C.c_void_p, C.c_ubyte, C.c_void_p, W.ULONG, C.c_void_p, C.c_void_p]
    winusb.WinUsb_GetOverlappedResult.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, W.BOOL]
    winusb.WinUsb_AbortPipe.argtypes = winusb.WinUsb_ResetPipe.argtypes = [C.c_void_p, C.c_ubyte]
    winusb.WinUsb_SetPipePolicy.argtypes = [C.c_void_p, C.c_ubyte, W.ULONG, W.ULONG, C.c_void_p]
    winusb.WinUsb_Free.argtypes = [C.c_void_p]
    return kernel, winusb


def open_device():
    kernel, winusb = windows()
    key = r"HKLM\SYSTEM\CurrentControlSet\Enum\USB\VID_0925&PID_3881"
    listing = subprocess.run(["reg", "query", key, "/s"], capture_output=True, text=True, errors="replace").stdout
    for guid in set(re.findall(r"DeviceInterfaceGUIDs?\s+REG_\w+\s+(\{[^}]+\})", listing)):
        for instance in set(re.findall(r"VID_0925&PID_3881\\([^\\\r\n]+)", listing)):
            handle = kernel.CreateFileW("\\\\?\\usb#vid_0925&pid_3881#" + instance.lower() + "#" + guid, 0xC0000000, 3, None, 3, 0x40000080, None)
            if handle not in (None, W.HANDLE(-1).value):
                usb = C.c_void_p()
                if winusb.WinUsb_Initialize(handle, C.byref(usb)):
                    return handle, usb
    raise SystemExit(t("the analyser did not open: is it plugged into USB, is the WinUSB driver installed, is another program using it",
                       "анализатор не открылся: вставлен ли в USB, стоит ли драйвер WinUSB, не занят ли другой программой"))


def close_device(handle, usb):
    kernel, winusb = windows()
    winusb.WinUsb_Free(usb)
    kernel.CloseHandle(handle)


def speed_divider(mhz):
    """The number that sets the speed: the device divides 48 MHz by it plus one."""
    divider = round(48 / mhz) - 1
    if not 1 <= divider <= 255 or abs(48 / (divider + 1) - mhz) > 1e-6:
        raise SystemExit(t("speed: 48 must divide by it evenly, from 0.1875 to 24", "частота: 48 делится на неё нацело, от 0,1875 до 24"))
    return divider


def stream(usb, mhz):
    """Blocks of 64 KB one after another: 32 requests are always in the queue, so pauses in Python do not break the recording."""
    divider = speed_divider(mhz)
    kernel, winusb = windows()
    yes = C.c_ubyte(1)
    winusb.WinUsb_ResetPipe(usb, 0x82)
    winusb.WinUsb_SetPipePolicy(usb, 0x82, 7, 1, C.byref(yes))        # RAW_IO
    queue = []
    for _ in range(IN_QUEUE):
        request = OVERLAPPED()
        request.hEvent = kernel.CreateEventW(None, True, False, None)
        queue.append(((C.c_ubyte * BLOCK)(), request))

    def submit(block, request):
        kernel.ResetEvent(request.hEvent)
        if not winusb.WinUsb_ReadPipe(usb, 0x82, block, BLOCK, None, C.byref(request)) and C.get_last_error() != 997:
            raise SystemExit(t(f"the read was not queued, error {C.get_last_error()}", f"чтение не встало, ошибка {C.get_last_error()}"))

    for block, request in queue:
        submit(block, request)
    command, count = (C.c_ubyte * 2)(1, divider), W.ULONG()
    if not winusb.WinUsb_WritePipe(usb, 1, command, 2, C.byref(count), None):
        raise SystemExit(t(f"the command was not accepted, error {C.get_last_error()}", f"команда не принята, ошибка {C.get_last_error()}"))
    try:
        while True:
            for block, request in queue:
                if kernel.WaitForSingleObject(request.hEvent, 3000):
                    raise SystemExit(t("the data stopped coming: the analyser was unplugged or could not keep up",
                                       "данные перестали идти: анализатор выдернули или он захлебнулся"))
                if not winusb.WinUsb_GetOverlappedResult(usb, C.byref(request), C.byref(count), False) or count.value != BLOCK:
                    raise SystemExit(t(f"incomplete block: {count.value}, error {C.get_last_error()}",
                                       f"блок неполный: {count.value}, ошибка {C.get_last_error()}"))
                yield bytes(block)
                submit(block, request)
    finally:
        winusb.WinUsb_AbortPipe(usb, 0x82)
        for block, request in queue:
            kernel.WaitForSingleObject(request.hEvent, 500)


def make_parser():
    p = argparse.ArgumentParser(description=MANUAL, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help=t("where to write, a new file", "куда писать, новый файл"))
    p.add_argument("--mhz", type=float, default=2, help=t("speed, millions of samples per second", "частота, миллионов отсчётов в секунду"))
    p.add_argument("--seconds", type=float, default=40, help=t("how long to record", "сколько писать"))
    p.add_argument("--wait", type=lambda s: int(s, 0), default=0, help=t("bits of the channels to wait for", "биты каналов, которых ждать"))
    p.add_argument("--patience", type=float, default=900, help=t("how many seconds to wait", "сколько секунд ждать"))
    return p


def main(argv):
    parser = make_parser()
    if not argv:
        parser.print_help()
        return 2
    a = parser.parse_args(english(argv, OPTIONS))
    speed_divider(a.mhz)                                       # a wrong speed is refused before the file is created
    if os.path.exists(a.file):
        raise SystemExit(t(f"{a.file} already exists, give another name", f"{a.file} уже есть, дать другое имя"))
    handle, usb = open_device()
    per_second = a.mhz * 1e6 / BLOCK
    before, needed = collections.deque(maxlen=round(2 * per_second)), round(a.seconds * per_second)
    low_bytes = bytes(x for x in range(256) if not x & a.wait)
    began, total, written, started_at, quiet = time.perf_counter(), 0, 0, None, 0
    print(t("recording", "пишу") if not a.wait else t(f"waiting for a high level on bits {a.wait:#04x}", f"жду уровень на битах {a.wait:#04x}"), flush=True)
    with open(a.file, "xb") as f:
        for block in stream(usb, a.mhz):
            total += 1
            if started_at is None:
                low = a.wait and len(block.translate(None, low_bytes)) < BLOCK // 2
                if low or a.wait and quiet < per_second:                  # first a second of silence without a break, then the rise
                    if low and quiet < per_second <= quiet + 1:
                        print(t("no power, waiting for it to come up", "питания нет, жду подъёма"), flush=True)
                    quiet = quiet + 1 if low else 0
                    before.append(block)
                    if time.perf_counter() - began > a.patience:
                        print(t("nothing came, giving up", "не дождался"))
                        break
                    continue
                started_at = time.perf_counter() - began
                f.write(b"".join(before))
                kept = len(before) * BLOCK / a.mhz / 1e6
                print(t(f"started at {started_at:.1f} s, the file has {kept:.3f} s from before that",
                        f"пуск на {started_at:.1f} с, до него в файле {kept:.3f} с"), flush=True)
            f.write(block)
            written += 1
            if written >= needed:
                break
        elapsed = time.perf_counter() - began
    close_device(handle, usb)
    if started_at is None:                                      # nothing was recorded: no empty file, no "done"
        os.remove(a.file)
        return 1
    after, rate = written * BLOCK / a.mhz / 1e6, total * BLOCK / elapsed / 1e6
    print(t(f"done: {after:.2f} s after the start; samples by the clock {rate:.3f} million/s, {a.mhz:g} was set",
            f"готово: после пуска {after:.2f} с; отсчётов по часам {rate:.3f} млн/с при заданных {a.mhz:g}"))


if __name__ == "__main__":
    for output in (sys.stdout, sys.stderr):
        output.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
