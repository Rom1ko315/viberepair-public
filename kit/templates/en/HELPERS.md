# Helpers

A helper is a separate agent with a clean memory and one narrow task. It keeps the repair chat from filling up with reading, and it lets someone other than the author do the checking.

| For a helper | Only for the lead |
|---|---|
| a summary of the board, a question that takes three sheets or more | the measuring point: part, pin, net, expected value |
| describing and comparing dumps, read-only | showing the point to the repairer |
| researching a subject, a small portion each | the conclusion from a number and the next step |
| a fresh check before a dangerous step | the repair record and the journal |

1. Only what the lead has checked on the sheet and in the board file reaches the probe. If one thing does not match, do not believe the rest of the report until it is checked.
2. The repairer does not wait for a helper: the first point is given at once.
3. Every report has a section "Not done / not checked".
4. Do not tell the checker what you decided: it will agree.
5. Split a big pile into portions of about ten, a new helper for each.

## Tasks

The first paragraph of any task:

> You help a laptop repairer. This folder is the workplace. Start no other agents, commit nothing, leave the screen and the mouse alone. The library is read-only, one file at a time.
> Bring back places, not verdicts: file, sheet, part, net, the exact label. Mark a guess with the word "guess". If you did not find something, say so: an empty answer is better than an invented one.

**A. Board summary.** > Board {{CODE, REVISION}}, model {{MODEL}}, complaint {{IN THE REPAIRER'S WORDS}}, measured {{NUMBERS}}. Find the schematic, the board file and dumps: path, revision from the title block, is it our board or a related one and how can you tell. Which sheets: input and Type-C, charger, standby supplies, power-on sequence, EC, BIOS flash, CPU supply, backlight. A table "circuit, part, pin, net, label, sheet". Give an expected value only if it is printed on the sheet. Mark parts that are not fitted.

**B. A question about the schematic.** > Schematic {{PATH}}. Question: {{ONE}}. Follow the net across the sheets. Up to 20 lines: step, part, pin, net, sheet, label; what the sheets do not show or where they disagree.

**C. Dump.** > Files {{PATHS}}, chip {{MARKING, SIZE}}. Read-only. Do the two reads match, size, region map, versions, what does not add up, which command showed it. Do not write "working" or "can be flashed". Do not copy serial numbers or keys.

**D. Fresh check.** The `fresh-check` skill.
