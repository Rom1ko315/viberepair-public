---
name: fresh-check
description: A fresh check before a dangerous repair step. Use before writing a chip, erasing an SSD, feeding voltage from a bench supply, the first power-up after a spill or after replacing a power transistor, any work on a battery, and before replacing a chip. Not for ordinary measurements.
---

# A fresh check before a dangerous step

An agent that has not seen your reasoning checks the conclusion. Until it answers, do not offer the step to the repairer; safe things may go on.

1. Reread "Removed or changed on the boards right now" in the record.
2. Start a fresh helper, preferably a strong model or one from another company. Give it facts only. **Do not give your explanation:** it will agree.

> Check this sceptically before anything is done to the hardware. Start no other agents, change no files. Board {{CODE, REVISION}}, complaint: {{IN THE REPAIRER'S WORDS}}. Measured: {{NUMBERS, WHERE, IN WHICH MODE}}. Already removed or changed: {{…}}. Files: {{SCHEMATIC, BOARD FILE, DUMPS}}. The step: {{EXACTLY WHAT: PART, VOLTAGE AND CURRENT, OR WHICH FILE INTO WHICH CHIP}}.
> Open the sheets yourself, do not take this text at its word. Up to 20 lines: (1) does the step follow from the numbers, and which other faults give the same numbers; (2) what it can burn or erase and how to avoid that; (3) which single safe measurement would confirm it first; (4) the verdict: "go", "first do …" or "no", with a sheet or a file; (5) what you did not check.

3. It disagrees or finds a hole: do not take the step. A measurement or a sheet settles the argument, not persuasion.
4. Its agreement does not replace the rest: checking the point in the board file, the voltage of the chip (1.8 or 3.3 V) and two identical reads before writing it, asking about the BitLocker key before writing a BIOS, and a direct "yes" from the repairer.
5. Put one line in the repair record: what was checked and how it ended.
