<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Tools

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

Small Python scripts that grew out of repairs. They were born in Russian and now speak both languages: the variable `VIBEREPAIR_LANG` (`en` or `ru`) chooses, without it the language of the workshop or of Windows does. The text at the top of each file lists its commands. Run them from the root of the repository: `python -I -X utf8 tools/<name>.py`.

**You need:** Python 3.10+; for some scripts `pip install numpy pillow` and [Poppler](https://poppler.freedesktop.org/) for schematics in PDF. Checked on Windows 11.

| Script | What it does | Checked on |
|---|---|---|
| `compare_dumps.py` | describes a dump; checks whether two reads match; checks that only the planned part has changed. Does not print the contents: dumps hold serial numbers | real ASUS and Acer dumps |
| `dump_structure.py` | regions, volumes, versions. Catches crude damage, **will not tell a working file from a dead one** | three Acer dumps |
| `circuit_faults.py` | a circuit in a few lines from the schematic plus multimeter readings → which single fault gives them and where to measure next | its self-test and one circuit of an Acer board; has not led a new repair yet |
| `point_on_photo.py` | puts a measuring point on a photo of the board from the coordinates in the board file. Refuses if the fit is off by more than a millimetre | a scan and a phone photo |
| `board_file.py` | coordinates, pins and nets from `.cad`, `.brd`, `.gr`, `.bdv`, `.asc`, `.nbv` | one or two files of each kind |
| `board.py` | queries the board open in [NexusBV](https://nexusbv.net) about a part or a net, highlights a pin | at the desk, with the repairer |
| `cutout.py` | a piece of a schematic sheet around a part, or a piece of a photo with a mark | in repairs |
| `record.py` | adds a measurement to a repair record; never overwrites the old number | the checks below |
| `analyser.py` | records from a cheap 8-channel analyser (USB `0925:3881`, WinUSB driver), waits for power to appear | a live ASUS X415EA board |

`poppler.py` and `lang.py` are not run on their own, the others need them.

For `board.py`, say where `nexusbv_mcp.exe` is: the `NEXUSBV_MCP` environment variable.

## Checks

```
python -I -X utf8 tools/test_all.py
```

The last line must say `failed 0`. The same checks run on GitHub after every change, on Windows and on Linux. The checks catch a broken script. They do not prove that the answer is right for your board.

---

<a id="ru"></a>

# 🇷🇺 Инструменты

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Небольшие скрипты на Python, выросшие из ремонтов. Родились на русском, теперь говорят на двух языках: выбирает переменная `VIBEREPAIR_LANG` (`en` или `ru`), без неё — язык мастерской или Windows. Команды английские, прежние русские тоже принимаются. Список команд — вверху каждого файла. Запускать из корня репозитория: `python -I -X utf8 tools/<имя>.py`.

**Нужно:** Python 3.10+, для части скриптов `pip install numpy pillow` и программа [Poppler](https://poppler.freedesktop.org/) для схем в PDF. Проверялось на Windows 11.

| Скрипт | Что делает | Где проверен |
|---|---|---|
| `compare_dumps.py` | паспорт дампа; совпадают ли два чтения; изменилось ли только то, что задумано. Содержимое не печатает: в дампах серийники | настоящие дампы ASUS и Acer |
| `dump_structure.py` | области, тома, версии. Ловит грубые поломки, **рабочий файл от нерабочего не отличит** | три дампа Acer |
| `circuit_faults.py` | узел строчками по схеме и числа мультиметра → какая одна поломка их даёт и где мерить дальше | самопроверка и один узел платы Acer; новый ремонт ещё не вёл |
| `point_on_photo.py` | ставит точку замера на фото платы по координатам из чертежа. Ошибка больше миллиметра — отказывается | скан и фото с телефона |
| `board_file.py` | координаты, выводы и цепи из файлов `.cad`, `.brd`, `.gr`, `.bdv`, `.asc`, `.nbv` | по одному-два файла каждого вида |
| `board.py` | спрашивает у открытой в [NexusBV](https://nexusbv.net) платы про деталь и цепь, подсвечивает вывод | с мастером за столом |
| `cutout.py` | кусок листа схемы вокруг детали или кусок фото с меткой | на ремонтах |
| `record.py` | дописать замер в запись ремонта; старое число не затирает | проверки ниже |
| `analyser.py` | запись с дешёвого анализатора на 8 каналов (USB `0925:3881`, драйвер WinUSB) с ожиданием питания | живая плата ASUS X415EA |

`poppler.py` и `lang.py` сами не запускаются, они нужны другим.

Для `board.py` укажите, где лежит `nexusbv_mcp.exe`: переменная `NEXUSBV_MCP`.

## Проверки

```
python -I -X utf8 tools/test_all.py
```

Последняя строка должна быть `failed 0`. Те же проверки после каждой правки идут на самом GitHub, на Windows и на Linux. Проверки ловят поломку скрипта. Что вывод верен для вашей платы, они не доказывают.
