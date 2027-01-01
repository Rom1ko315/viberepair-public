"""Where the Poppler programs (pdftotext, pdfinfo, pdftoppm) are. Used by the scripts that read schematics in PDF, not run on its own.

Nothing has to be set up. Looked through in this order:
  1. Poppler installed on Windows with winget: the newest version, so an update needs no change here;
  2. folders in PATH with "poppler" in their name;
  3. every other folder in PATH (this is how it is found on Linux), if the program itself says it is Poppler.
It must be Poppler and not xpdf: xpdf has programs of the same names, but its pdftotext does not give the coordinates of words."""
import functools
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # with -I the folder of the script is not in the path by itself
from lang import t  # noqa: E402


def version(path):
    m = re.search(r"poppler-(\d+(?:\.\d+)*)", str(path), re.I)
    return tuple(map(int, m[1].split("."))) if m else ()


def is_poppler(path):
    """Does the program call itself Poppler. xpdf names only its own authors, Poppler names both."""
    try:
        r = subprocess.run([str(path), "-v"], capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False
    return b"poppler" in (r.stdout + r.stderr).lower()


@functools.lru_cache(None)
def program(name):
    """The full path of the program."""
    file = name + (".exe" if os.name == "nt" else "")
    installed = Path(os.environ.get("LOCALAPPDATA", "C:/")).glob("Microsoft/WinGet/Packages/*Poppler*/*/Library/bin/" + file)
    folders = [d for d in os.environ.get("PATH", "").split(os.pathsep) if d]
    paths = sorted(installed, key=version, reverse=True)
    paths += [Path(d) / file for d in folders if "poppler" in d.lower()]
    for p in paths:
        if p.exists():
            return str(p)
    for d in folders:
        p = Path(d) / file
        if p.is_absolute() and p.is_file() and is_poppler(p):
            return str(p)
    raise SystemExit(t(f"{name} from Poppler not found. Get Poppler at https://poppler.freedesktop.org/ (on Linux it is usually the package poppler-utils) "
                       "and add its folder with the programs to PATH. The program of the same name from xpdf will not do",
                       f"не нашёл {name} из Poppler. Взять его: https://poppler.freedesktop.org/ (в Linux это обычно пакет poppler-utils), "
                       "папку с программами добавить в PATH. Одноимённая программа из xpdf не подойдёт"))
