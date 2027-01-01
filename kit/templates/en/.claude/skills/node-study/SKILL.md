---
name: node-study
description: Studying one circuit of a board from the schematic, the board file and datasheets while it cannot be measured. Offer it when the board is out of reach for hours (washing, drying, waiting for a part), there is a schematic and the circuit is known, or when three theories about a circuit were disproved. Run after the repairer's "yes".
---

# Studying a circuit from the schematic

The result is an order of measurements prepared in advance. It is a plan, not a norm: a number from the board matters more.

**Do not run it:** the board is on the desk and being measured; an ordinary fault goes by `FIRST_POINT.md`; there is no schematic or it is a scan; the circuit is not named.

1. **Is it the right schematic?** Code and revision in the title block against the label on the board and the parts in the photo. If it is a related board, say so plainly.
2. **The circuit in order:** what has to appear first, what it depends on, what can hold it back.
3. **Measurements without power:** both probes, the mode, how much there should be and where that comes from (sheet, datasheet, calculation). No source: "no number, write down what you get".
4. **Parts that are not fitted** according to the schematic: an empty pad there is not a fault.
5. **Where a high voltage can get into a low one:** high-side MOSFETs of the converters, diodes and arrays between rails. Check them before any power, in both directions.

Read a circuit on one or two sheets yourself. For more, one helper per chip (task "B" in `HELPERS.md`). Check every part, pin and expected value the repairer will see yourself.

**Hand over:** the theories in a sentence or two and **one first point**. In the record: a queue of 6–8 points and a separate list "must be done before power". Any step with power goes through `fresh-check`.

After the repair write down how many points were useful, how many were wrong, and whether the cause was among the theories. Three studies in a row that missed: stop offering it.
