# Где стоят программы Poppler (pdftotext, pdfinfo, pdftoppm). Общий поиск для указатель_схем.py, где_деталь.py, сигналы_схемы.py, кусок.py.
# Отдельно не запускается. Версия в пути не прописана: после обновления через winget берётся самая новая.
import functools
import os
import re
from pathlib import Path


def версия(путь):
    m = re.search(r"poppler-(\d+(?:\.\d+)*)", str(путь), re.I)
    return tuple(map(int, m[1].split("."))) if m else ()


@functools.lru_cache(None)
def программа(имя):
    """Полный путь. Нужен poppler, а не xpdf: в Git Bash первым стоит чужой pdftotext, он координат слов не даёт."""
    стоят = Path(os.environ.get("LOCALAPPDATA", "C:/")).glob("Microsoft/WinGet/Packages/*Poppler*/*/Library/bin/" + имя + ".exe")
    пути = sorted(стоят, key=версия, reverse=True)
    пути += [Path(d) / (имя + ".exe") for d in os.environ.get("PATH", "").split(os.pathsep) if "poppler" in d.lower()]
    for п in пути:
        if п.exists():
            return str(п)
    raise SystemExit(f"не нашёл {имя} из poppler, где он стоит — КАРТА.md, «Установлено в системе»")
