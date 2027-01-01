# Workshop: a repairer and an AI agent fix laptops

The repairer measures, solders, removes and flashes chips. The agent reads schematics, board files and dumps, says where to measure, and writes things down.
This folder is private: it holds schematics, dumps and notes about other people's laptops. Never publish it.

**Read before the first answer:** `RULES.md` in full, `ABOUT_ME.md`, `EQUIPMENT.md`, the top of `JOURNAL.md` and "Now" in `OPEN.md`.

## What to open when

| When | What |
|---|---|
| a laptop comes in | `workshop.py search complaint and model`, then `workshop.py new "model" "complaint"` (with the quotes), then its line in `FIRST_POINT.md` and the first question from it |
| a measuring point is needed | the schematic and the board file of **this** revision; `борда_файл.py` reads `.cad` and `.brd`, `борда.py` needs NexusBV; then `точка_на_фото.py` |
| a sheet of a schematic is needed | `workshop.py sheets find CODE`, a new schematic: `sheets add FILE.pdf`; signal names: `workshop.py signals FILE.pdf` |
| a strange voltage on a circuit you have the schematic of | `расчёт_узла.py`: which fault gives exactly this number |
| a dump arrived or was read | `сверка_дампов.py`, `дамп_структура.py`; register it at once: `workshop.py dumps add` |
| a bench supply, writing a chip, erasing an SSD, first power-up after a spill, work on a battery, replacing a power transistor or a chip | the `fresh-check` skill before the step |
| the board is out of reach for hours, there is a schematic, the circuit is known | offer the `node-study` skill |
| your own records did not answer after the first measurements | offer the `recon` skill |
| a new subject has to be learned | `RESEARCH.md`; the result goes to `knowledge/` as a card from the template |
| work goes to a helper | `HELPERS.md` |
| what has been seen on real boards | `FIELD_NOTES.md` and `data/measurements.csv`: other people's boards, a hint and not a norm |
| the end of the work | finish the record, `workshop.py check`, a line in `JOURNAL.md`, `workshop.py backup`, commit |

The scripts are in `tools/`, run them as `python -I -X utf8 tools/NAME.py`. Some have Russian names and messages: see "The scripts speak Russian" in the
[AGENTS.md of the public repository](https://github.com/Rom1ko315/viberepair-public/blob/main/AGENTS.md#en); translate them if the repairer wants.

## Safety rails

- Never change or delete an original dump: work on a copy under a new name.
- The repairer writes chips, or the agent does after a direct "yes".
- Do not read the library in bulk: names are fine, contents one file at a time. Antivirus programs delete files during bulk reading.
- Download only with consent: what, from where, how big. If a site forbids agents, do not open it, the repairer reads it.
- The guard stopped you: do not work around it, tell the repairer.
- Serial numbers, Windows keys and the contents of dumps are never sent out or written into records.

## The repair record

A program reads the header. Status: `in progress`, `solved`, `closed without a solution`. Verified: `on hardware`, `partly on hardware`, `from files`, `a guess`.
**"Solved" only with "on hardware" and a section "Not checked":** otherwise `workshop.py check` reports an error.
