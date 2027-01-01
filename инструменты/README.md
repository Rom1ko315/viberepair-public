<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Tools

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

Small Python scripts that grew out of repairs. **Their names, commands and messages are in Russian,** that is how they were born. The table says what each one does, and the comment at the top of each file lists its commands: your agent can read and translate them. Run them from the root of the repository: `python -I -X utf8 инструменты\<name>.py`.

**You need:** Python 3.10+; for some scripts `pip install numpy pillow` and [Poppler](https://poppler.freedesktop.org/) for schematics in PDF. Checked on Windows 11.

| Script | In English | What it does | Checked on |
|---|---|---|---|
| `сверка_дампов.py` | compare dumps | describes a dump; checks whether two reads match; checks that only the planned part has changed. Does not print the contents: dumps hold serial numbers | real ASUS and Acer dumps |
| `дамп_структура.py` | dump structure | regions, volumes, versions. Catches crude damage, **will not tell a working file from a dead one** | three Acer dumps |
| `расчёт_узла.py` | circuit calculation | a circuit in a few lines from the schematic plus multimeter readings → which single fault gives them and where to measure next | its self-test and one circuit of an Acer board; has not led a new repair yet |
| `точка_на_фото.py` | point on a photo | puts a measuring point on a photo of the board from the coordinates in the board file. Refuses if the fit is off by more than a millimetre | a scan and a phone photo |
| `борда_файл.py` | board file | coordinates, pins and nets from `.cad`, `.brd`, `.gr`, `.bdv`, `.asc`, `.nbv` | one or two files of each kind |
| `борда.py` | board | queries the board open in [NexusBV](https://nexusbv.net) about a part or a net, highlights a pin | at the desk, with the repairer |
| `кусок.py` | cut-out | a piece of a schematic sheet around a part, or a piece of a photo with a mark | in repairs |
| `запись.py` | record | adds a measurement to a repair record; never overwrites the old number | the checks below |
| `анализатор.py` | analyser | records from a cheap 8-channel analyser (USB `0925:3881`, WinUSB driver), waits for power to appear | a live ASUS X415EA board |

`poppler.py` is not run on its own, the others need it.

For `борда.py`, say where `nexusbv_mcp.exe` is: the `NEXUSBV_MCP` environment variable.

An English version of the analyser recorder is in the neighbouring repository: [record_analyser.py](https://github.com/Rom1ko315/ite-ec-emulator/blob/main/tools/record_analyser.py).

## Checks

```
python -I -X utf8 инструменты\расчёт_узла.py проверка
python -I -X utf8 инструменты\проверка_точки_на_фото.py
python -I -X utf8 инструменты\проверка_записи_и_куска.py
```

The last line of each must end in zero errors (`не так: 0`, `ошибок 0`). The checks catch a broken script. They do not prove that the answer is right for your board.

---

<a id="ru"></a>

# 🇷🇺 Инструменты

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Небольшие скрипты на Python, выросшие из ремонтов. Названия и подсказки на русском, так они и родились. Запускать из корня репозитория: `python -I -X utf8 инструменты\<имя>.py`.

**Нужно:** Python 3.10+, для части скриптов `pip install numpy pillow` и программа [Poppler](https://poppler.freedesktop.org/) для схем в PDF. Проверялось на Windows 11.

| Скрипт | Что делает | Где проверен |
|---|---|---|
| `сверка_дампов.py` | паспорт дампа; совпадают ли два чтения; изменилось ли только то, что задумано. Содержимое не печатает: в дампах серийники | настоящие дампы ASUS и Acer |
| `дамп_структура.py` | области, тома, версии. Ловит грубые поломки, **рабочий файл от нерабочего не отличит** | три дампа Acer |
| `расчёт_узла.py` | узел строчками по схеме и числа мультиметра → какая одна поломка их даёт и где мерить дальше | самопроверка и один узел платы Acer; новый ремонт ещё не вёл |
| `точка_на_фото.py` | ставит точку замера на фото платы по координатам из чертежа. Ошибка больше миллиметра — отказывается | скан и фото с телефона |
| `борда_файл.py` | координаты, выводы и цепи из файлов `.cad`, `.brd`, `.gr`, `.bdv`, `.asc`, `.nbv` | по одному-два файла каждого вида |
| `борда.py` | спрашивает у открытой в [NexusBV](https://nexusbv.net) платы про деталь и цепь, подсвечивает вывод | с мастером за столом |
| `кусок.py` | кусок листа схемы вокруг детали или кусок фото с меткой | на ремонтах |
| `запись.py` | дописать замер в запись ремонта; старое число не затирает | проверки ниже |
| `анализатор.py` | запись с дешёвого анализатора на 8 каналов (USB `0925:3881`, драйвер WinUSB) с ожиданием питания | живая плата ASUS X415EA |

`poppler.py` сам не запускается, он нужен другим.

Для `борда.py` укажите, где лежит `nexusbv_mcp.exe`: переменная `NEXUSBV_MCP`.

## Проверки

```
python -I -X utf8 инструменты\расчёт_узла.py проверка
python -I -X utf8 инструменты\проверка_точки_на_фото.py
python -I -X utf8 инструменты\проверка_записи_и_куска.py
```

Последняя строка каждой должна говорить, что ошибок нет. Проверки ловят поломку скрипта. Что вывод верен для вашей платы, они не доказывают.
