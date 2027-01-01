<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Field notes from real boards

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

[Measurement table](measurements.csv)

## 1. What this file is and how far to trust it

Only what we learned from real boards is here: the repairer measured, soldered and powered things up, the agent took notes and checked them against the schematic. Nothing comes from books or from other people's tables. It covers 14 October 2026 to 1 January 2027.

- **One board and one reading do not make a norm.** Almost every number was taken once. Use it as something to compare with, not as a pass/fail limit.
- **The strongest data comes in pairs:** a sick board and a working one of the same kind, or two identical lines of the same port.
- **Records before 25 December** (HP 15-ay, ThinkPad L14, Vostro 3568, Dragonfly, B1400, the ACPI edit) were restored from short summaries of old chats. Their part numbers were not checked against a boardview.
- **The ASUS X415EA R2.0** is marked healthy in the table because it booted and ran. But while we were capturing, it carried firmware from a different model, the X515EAU, and a non-original input MOSFET. So it had no sound and the keys were mixed up.
- **"It works"** means the repairer said so after checking the laptop. There are often no numbers after a repair.

**How to read `measurements.csv`.** One row is one reading. `expected_from` says where the expected value came from: `schematic` is a schematic or a boardview, `datasheet` is a datasheet, `calculation` is worked out from component values, `healthy board` is a working board or the good twin line, `unknown` means we had no reference or did not record where it came from. If the reference was somebody else's table, its numbers are left out and the cell says `outside source, not included`. `board_condition` describes the board at the moment of the reading: `faulty` means it was under repair, even if that particular line was fine; `donor` means a board used for comparison, good at that point but not necessarily a working one.

**Safety.** Resistance, diode and continuity readings are taken with no adapter and no battery. Inject voltage from a bench supply only into a line whose working voltage you know, and with neither adapter nor battery connected. First make sure that no high-side MOSFET is shorted: otherwise the voltage passes straight through it into a CPU or memory rail. Start at 1 V or less with a small current limit, raise it slowly and stay below the working voltage. Never inject into the CC lines or into any rail of the CPU, chipset or memory. The rule is repeated wherever the trick is mentioned.

## 2. By circuit

### 2.1. Power input

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| does not switch on, 3.2 V on the main rail instead of 19 | rail to ground in the megaohms; ACDET 2.6 V; charger supply 19.5 V; REGN about 6 V; gates of the input MOSFETs 3.2 V, against 25 V on a working board | one of the two input MOSFETs was bad; which one and between which pins it was shorted is not recorded | the charger is alive and sees the adapter, but the gate sits at rail voltage: check the MOSFETs before you swap the charger. About 3 V with megaohms to ground is a trickle from the protection circuit, not a sagging 19 V | ASUS X409JA rev 2.0, 26 Dec. Readings on two boards, MOSFET replaced, it booted |
| 20 V present on Type-C, no current drawn, the same on every port | about 20 V at the charger input, `B+` jumping from 6 to 2–3 V, the charger's own 5 V supply only 2.8 V; exactly 5 V at the same point on a second identical board | the ISL88738 charger, its solder joints or one of two capacitors next to it; we did not separate them | if every port behaves the same, look past the ports for what they share. Measure the charger's own supply before its MOSFETs | Dell XPS 13 7390, LA-H931P Rev 1.0, 28 Dec. After resoldering 5.1 V, and `B+` at about 8 V |
| four boards "do not switch on" | — | three of the four were healthy: without a battery the original 330 W adapter would not start them, an ordinary one for this laptop did | try the adapter meant for this model (same voltage, plug and polarity, enough watts) before you treat the board. According to the summary, the EC rejects the adapter by its ID line | HP 15-ay, LA-D707P, November. Another adapter |
| symptom not recorded | no numbers | bad DC jack; a similar one was fitted and the board filed to match | after filing, clean off the dust and check plus to ground before soldering: a file can short the inner layers | Acer on a Quanta Z8E board, DAZ8EMB18A0 rev A, 28 Dec. Repairer's words |
| an input MOSFET had been taken off | after the replacement, board running: 19.66 V at the adapter, 19.35 after the MOSFETs | a PK616BA went in instead of the original and the board boots | on a working input the drop from adapter to rail was 0.31 V. The current was not measured, nor was the MOSFET's temperature under load | ASUS X415EA R2.0, 30–31 Dec. Repairer's readings |

### 2.2. Standby rails and power-on

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| fan twitches, no 3.3 V and 5 V standby rails | 19 V on the rail; enable of the regulator's internal LDOs at about 4.5 V | a cold joint on EC pin 20, its reset: the EC never gave the command | no standby rails: first find out whether anyone is asking for them. With the pin pressed down the board started, with a picture | HP 15-ay, LA-D707P, November. Pressing the pin; how it was fixed for good is not recorded |
| standby rails present, button does nothing | 3.3 and 5 V, 1.8 V, the chipset's 1 V, `RSMRST#` at 3.3 V and the 32 kHz clock are there; `SLP_S4#` at 0 V | cause never found, board written off | everything that was fine on this dead board is in the table. The repairer suspects the CPU, there is no proof | Dell XPS 13 7390, LA-H931P Rev 1.0, 28 Dec |
| LED on, no picture, restarting in a loop | bare pads on the board; the new resistors measured 47 and 100 kΩ | two resistors had rotted away. By the schematic such a pair enables `VCCIO` | after a spill look for missing parts as well as corrosion. The board was washed and reflowed at the same time, so the resistors cannot take all the credit | Dell XPS 13 7390, the second LA-H931P board, 28–29 Dec. The laptop works |
| on Type-C it starts and dies after 3–15 s, no picture | seven rails to ground: 8, 18, 48 kΩ, 41, 137, 18, 29 Ω, no short | on battery the laptop booted and showed a picture: the Type-C input was sick, not the board | with a broken input, try the battery first. Only if the board was not flooded and the main rail is not shorted: a battery does not limit its current | Lenovo ThinkBook 14 G4, LA-L931P Rev 1A, 29 Dec. Booted from battery |

### 2.3. Type-C

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| lower port: 5 V, works with the plug one way up only | CC1 to ground 74 Ω, CC2 in the megaohms | U16 shorted, the CC protection chip (TPD6S300). Megaohms after replacement | compare CC1 with CC2 on the same port and you need no table | LA-L931P Rev 1A, 29 Dec. Replacement |
| the same port | the port's supply line to ground 9 Ω | U24 shorted, the shared Type-C controller (TPS65994). After replacement 150 kΩ and rising | one port can have two faults at once. Heat gave the culprit away: 3 V from a bench supply, 0.3 A, and U24 warmed up. It went only into the port's supply line, which normally carries 5–20 V, with no adapter and no battery. The current limit we used is not recorded, but always set one; never do this on CC or on a CPU rail | same board |
| 20 V in three plug positions out of four, in the fourth the meter blinks about three times a second | CC1 and CC2 at the controller equal, 0.6 V in diode mode | the new U24 was badly soldered or damaged. Another one went in, and all four positions gave 20 V | if some plug positions do not work after a BGA swap, suspect your own soldering first. Equal diode readings do not clear it | same board. Another chip soldered in; whether the chip or the joints were bad we did not separate |
| steady 5 V in every position with the battery connected | 5.02–5.03 V, 0.02 A | U24 again | a steady 5 V and no blinking do not clear the controller | same board |
| Type-C firmware update hangs at 1 % | no numbers; the BIOS was rewritten with a known good file and it did not help | the ANX7447 itself was bad, a replacement cured it | according to the summary its firmware lives inside the chip, so a BIOS flash cannot fix it | ASUS B1400CEPEY rev 2.1, December. Replacement |
| both connectors broken, one burnt | no numbers | a trace had burnt away under the burnt one; the stepped connectors from a ThinkBook 14 fitted, those from ThinkPads did not | burnt connector: check the traces around it. The donor model is known only roughly, ITL or ARE | HP Elite Dragonfly 13.5 Chromebook, DA00GRMBAI0, December |

### 2.4. M.2, NVMe, SATA and Wi-Fi

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| after the connector was rebuilt, SATA is seen and NVMe is not | contacts 53 and 55 to ground: 0.28 V in diode mode, the same as on a good connector; 69 not shorted to ground; lane 0 matches the good one | the trace to contact 53 was partly cracked; a jumper wire brought NVMe back | if SATA is seen, then power, ground and lane 0 are at least alive; whether 3.3 V holds under the load of an NVMe disk this does not prove. That leaves 53 and 55 (reference clock), 50 (reset), 52 (clock request) and 69 (disk type). Diode mode and continuity say nothing about the quality of a trace | Dell XPS 13 7390, second board, 28 Dec. Jumper wire. The resistance of the trace was not measured |
| a disk on wires is not detected | the connections were checked against the boardview and were right | the wires of each pair ran apart; TX was twisted on its own, RX on its own, and the disk worked | a high-speed pair has to stay a pair. Wired correctly and still no disk: twist it | Dell Vostro 3568, November |
| Wi-Fi broken, somebody had gone over the board with a screwdriver | no numbers | the Wi-Fi load switch (G524B2T11U) and the capacitors next to it were knocked off, a trace and a pad damaged | do not start with the connector, start with "what is missing here": compare the bare pads with the schematic and the boardview | ThinkBook G4, LA-L931P Rev 1A, 29 Dec. The card sees networks |

### 2.5. Display

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| no backlight | no numbers, visual inspection | the AP22850 backlight load switch was missing; with one fitted the backlight works | on a board that has been stripped for parts, first check that everything is there | Dell XPS 13 7390, second board, 28 Dec |
| no backlight, the motherboard fuse is good | on the panel's own board: output to ground no short, 0 V when on; megaohms from the fuse to the diode and across the inductor | a cracked output capacitor was shorted, the panel fuse had blown, the inductor was open. Inductor from a donor, two capacitors: works | 0 V at the output without a short points to a break on the way or a missing input, before the driver chip: the input gets there by itself through the inductor and the diode. An open inductor can look perfect. Before fitting a new one, check the switch pin to ground | BOE NE156FHM-N4X panel, 1 Jan |
| no picture, but the board starts | — | the picture appeared on battery: the power input was to blame | "no picture" does not have to mean the screen or the graphics | LA-L931P Rev 1A, 29 Dec |

### 2.6. EC and keyboard

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| board in another model's chassis, wrong letters | `R 5 4 8 9` type `G T Y W U`, five out of five as predicted | the key map lives in the EC firmware and was made for a different keyboard | predict a few keys before flashing, then press them. If they match, the cause is proven without a soldering iron | ASUS X409JA, 26 Dec. 128 bytes of key map replaced, the keyboard works |
| keys mixed up and no sound | `G H T W O` type `r l 5 8 3`; on video 23 keys out of 23 | the chip held firmware from a sister model, the X515EAU | two odd symptoms at once: check whose firmware it is | ASUS X415EA R2.0, 30–31 Dec. The native firmware brought back both sound and keys |
| the battery is silent, the EC is busy | analyser: the EC calls the battery every 5 ms for 31 seconds in a row | an ordinary search for the battery, the laptop runs meanwhile | a storm of short requests on the bus is not a dead EC | X415EA R2.0, X515EAU firmware, 31 Dec. Analyser capture |
| charge current climbs in steps, 0.32 → 2.30 → 3.58 A | analyser | the 2.30 A step is a habit of the X515EAU firmware | charge steps depend on the firmware; not checked with the native one | same board |

### 2.7. Firmware

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| does not switch on | the dump passes every structural check: region map, 13 volumes with good checksums, readable versions | with another file flashed the laptop came alive | a dump can look whole and still not work. Never call a file good by its looks | Acer Aspire A515-57, LA-M211P, 26 Dec |
| "failed to recover me region" | in the dump the ME region is stretched to 16 MB, the BIOS is declared outside the chip, 4 volumes of 16 are left | the region map and the BIOS itself were damaged | look at the region map first, do not start by cleaning the ME | ThinkPad L14 Gen 2, NM-D271, October. A ready-made clean set was flashed, which one is from memory |
| does not switch on after a file from the internet was flashed | by the files: different microcode and a different region map | the image was from an X409JA, another CPU generation | before writing, check the model inside the file, the microcode and the region map. Here the whole chip was overwritten, so the built-in flasher cannot undo it and a programmer is needed | ASUS X515EA, 25 Dec. By the files only; no check after the repair is recorded |
| no sound after a BIOS change | by the files: the BIOS has no table for this board's audio codec | the native firmware brought the sound back, the codec was not touched | sound lost after flashing: the codec is the last thing to replace. On another X415EA it was replaced and did not help | ASUS X415EA R2.0, 31 Dec. On the hardware |
| another BIOS flashed just in case | no change in behaviour | the firmware was not the problem | the combined image does work: BIOS and EC from another board of the same type, the board's own ME, MAC address and laptop data | LA-L931P Rev 1A, 29 Dec. That BIOS is still in the laptop |
| one ACPI device had to be hidden from the system | — | in five DSDT tables the `_STA` method was changed to return zero, the checksums were recalculated, the section was compressed again to the same size | unpack the finished file once more and make sure only the intended bytes differ, and only then write it | AM4 board, model not recorded, 14 Oct. Repairer's words: it works |
| the fix lives in the BIOS and Windows keeps updating it | Device Manager shows firmware version `FFFFFFF` instead of `203` | the version number was raised in a copy of the BIOS | Windows does see the new number. Whether the updates really stop has not been checked yet; BIOS security updates will stop too | ASUS X409JA, 26 Dec |

### 2.8. Fans

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| no original fans | wire order matched by schematics and photos | two HP L03854-001 fans run in place of the originals: blue is PWM, brown +5 V, grey tach, black ground | on the board connector: 1 is +5 V, 2 PWM of the first fan, 3 its tach, 4 PWM of the second, 5 its tach, 6 ground | Dell XPS 15 9575, LA-F211P, 30 Dec. The only proof is that it works: colours were not traced with a meter, speeds and temperatures were not recorded |
| fan held with a finger | 2820 rpm right after release, 2580 after 15 s | fan control is fine: it overshoots and settles | the test shows whether the feedback loop is alive | ASUS X415EA R2.0, 31 Dec. Analyser, two pulses per turn assumed and not checked |

### 2.9. Soldered memory

| Symptom | What was measured | What it turned out to be | What to take from it | Board, date, proof |
|---|---|---|---|---|
| soldered memory has to be switched off | no readings | the BIOS turned out to contain a factory "module only" variant, so that one was put in; the laptop started without artefacts | a ready factory variant is a safer bet than zeroing the memory data | Lenovo NM-C821 rev 1, 30 Dec. Memory size and a memory test are still to be checked. It does not cure a short inside the chips: they stay powered |
| the same, a similar Intel laptop | — | switching it off worked, but BIOS updates from Windows kept bringing it back | memory switched off in the BIOS: think about updates at once | Intel ThinkBook, model and date not recorded. Repairer's words |
| the same, memory data zeroed | by the file: checksums are wrong in three blocks | we could not beat it, the board went for parts | the checksums may be the reason, but that is a guess from the file | ThinkBook 14 G2 ARE, date not recorded |

## 3. How a healthy X415EA starts: the analyser capture

**This caveat covers the whole section.** One board, an ASUS X415EA R2.0 (Tiger Lake), 31 December 2026. The chip held **X515EAU** firmware (EC build 204), not the native one. The input MOSFET was not the original. The board started **by itself when the adapter was plugged in**, and the moment of a button press was never captured. There are no captures with the native firmware yet, so its timings may differ.

The analyser is a cheap one with 8 channels; we recorded at 2 and 4 MHz, it can go faster. We saw `PM_RSMRST#`, `SUSB_EC#` and `PLT_RST#` only as "zero or one" and did not measure their voltage.

**Order after the adapter is plugged in, battery already connected**

| What happens | Time | How many captures |
|---|---|---|
| the EC wakes up and writes nine words in a row to the charger | start of the count | the same in every start we decoded |
| `PM_RSMRST#` goes high, on its own, before any button | 0.237 s after the ninth word | the time once, the order itself in three captures out of three |
| second group of words to the charger | 0.628 s after the ninth word | twice |
| `SUSB_EC#` goes high | 0.418 s after `PM_RSMRST#` | once |
| `+3VS` comes up, seen on the touchpad pull-up | 0.418 s after `PM_RSMRST#`; 0.367 in another capture | twice, in different conditions: the second time the EC was already running on battery |
| `PLT_RST#` is released and the CPU goes | 0.243 s after `SUSB_EC#` | once; the prediction was 0.247 |

`SUSB_EC#` and `+3VS` come from different captures, so do not put them on one time line to the millisecond.

Three starts in a row from the off state, adapter and battery connected, were captured separately: the EC first reads the temperature sensor 0.253, 0.254 and 0.255 s after `+3VS`. The count starts at `+3VS` and not at the button, which had no channel.

**What the three signals show in different states**

| State | `PM_RSMRST#` | `SUSB_EC#` | `PLT_RST#` |
|---|---|---|---|
| battery only, button not pressed | 0 | 0 | 0 |
| off, adapter connected | 1; at one of the power-offs it dropped for 1.305 s | not captured | not captured |
| running | 1 | 1 | 1 |
| Windows sleep, 91 seconds | 1 | 1 | 1 |
| restart from Windows | 1 | 1 | 0 for 0.154 s |

**What to take from it**

- On this board `PM_RSMRST#` comes up from the adapter alone. Zero with the adapter plugged in is already a reason to look here.
- In Windows sleep all three signals stay high, so most of the rails are probably up too; we did not measure them one by one. This is modern standby. A laptop with the older S3 sleep does switch the main rails off. Either way a sleeping laptop is a powered one: shut it down and take off the adapter and the battery before you solder.
- On a restart only `PLT_RST#` drops. If `SUSB_EC#` drops too, it may still be a legitimate reset with a power cycle. If `PM_RSMRST#` drops, suspect the standby supply. That is a conclusion, not tested on a sick board.

**Voltages on the same board by multimeter** (adapter connected, no battery): ACDET 2.626 V with 19.43 V at the charger input, REGN 6.00 V, +5VSUS 5.16, +3VA_DSW 3.38, +1.8VSUS 1.81, +1.2V 1.24. Two numbers did not match the calculation, see section 8.

## 4. The repairer's tricks

### 4.1. Proven by hand

- **A working board next to the sick one.** "25 V there, 3.2 here" found the X409JA fault faster than any table. Measure both in the same state.
- **Cut the system in half.** First what fails most often and can be checked without taking things apart, then a known good part in place of the suspect. No backlight: the fuse on the motherboard, then a test panel, and it is clear which half to dig in (Dell LA-L246P).
- **Compare two identical lines.** CC1 at 74 Ω and CC2 in the megaohms: the second line is its own reference (LA-L931P).
- **You took a part off and the number did not move: one continuity check** between the test point and the pad of the removed part. No beep means you removed the wrong one. It would have caught our U18/U16 mix-up: the same 3×3 mm package, placed almost as a mirror image, and only the pin count differs, 16 against 20.
- **Let heat find it.** 3 V and 0.3 A into a port supply that read 9 Ω pointed at the bad chip. All the conditions apply together: you know the line's working voltage, you stay below it, the current is limited, there is no adapter and no battery; never into CC or a CPU rail.
- **Press on a pin.** The board came alive while an EC pin was held down: cold joint found (HP 15-ay). The board is powered, so press only with something that does not conduct, wood or plastic.
- **The command or the one who obeys.** A rail is missing: first find out whether it was told to come up. On the HP 15-ay the enable input was driven from outside with the resistor in its line lifted; the rails came up and stayed, so the regulator was good. What it was driven with and with what limits the summary does not say, so do not treat this as a recipe.
- **Reballing without a stencil.** The repairer formed the balls on a 50-ball BGA with 0.4 mm pitch with an iron from two sides, no paste. Several chips burnt, one of the later ones worked. It can be done, but have spares.
- **Hot tweezers** for inductors and for flash chips without a pad underneath, and for putting capacitors in next to something that must not get hot, such as a ribbon glued to the glass of a panel.
- **Finding the value of a missing part without a boardview.** List what your schematic has and the boardview of a related model does not. Among those parts look for a group near the spot. A reading settled it: the pair of 47 and 100 kΩ matched only one candidate (XPS 13 7390).
- **Mark the point on a photo of the board.** Check the scale against packages next to it: 0201, 0402, SOT23-5. On the LA-L931P the error went from 0.79 down to 0.13 mm.
- **Try new test gear on a healthy laptop first.** On our Type-C breakout board every label is off by one hole. Because of that two connectors were resoldered for nothing.
- **Write the prediction down before the test.** The X409JA keys and the talk between EC and charger on the X415EA were written down first and checked afterwards. Only then does a match prove something.
- **Read the chip twice** and compare the files. Keep your own read even if it does not work.
- **Wire colour means nothing.** On our analyser black is a channel and ground is green. Check the pinout with a meter before you connect it.

### 4.2. The repairer's experience, no numbers and no log

- **A Type-C port with crushed contacts or a short** started to smoke together with the plug a couple of times. Inspect an unknown port and check its supply to ground first, then power it through a pass-through meter. The meter does not limit the current and does not save the port.
- **Trust the volts of a pass-through meter, not the amps.** The way the digits run does show whether it is charging.
- **An ASUS starts by itself from the adapter** after a CMOS reset. Once it has started and the battery is in place, it waits for the button.
- **Chassis sensors** can be a button, optical or magnetic. On some Acers the bottom-cover switch cuts off the battery. We have seen a Lenovo that switched on but did not load the system. If a laptop "does not work" in pieces, ask whether it worked assembled.
- **One laptop would not switch on lying on its lid** and worked in the normal position. Nobody remembers the exact model.
- **CPU stuck at 0.4 GHz.** In one case a signal trace from the battery was partly cut and shorted, and it showed only with the battery connected. In another, small parts had been knocked off.
- **Latitude 5420:** one port gives 20 V, the other is stuck at 5. A common story.
- **Windows brings a newer BIOS** than the one on the manufacturer's site.
- **A dump from a working laptop is usually `Initialized`,** one prepared for flashing is `Configured`. This is only the state of the ME, not a sign that the file fits your board. Somebody else's dump without a clean ME gives a slow start and other oddities. The repairer does not clean a board's own dump for the same board.
- **Broken M.2 connectors** come in almost all the time. No disk: ask whether the connector was ever replaced and inspect the traces.
- **Sticky muck on a plastic chassis** gave way to stove cleaner, on the second try and not completely; water and alcohol did nothing. Do not do this to a board.

### 4.3. Guesses, not tested yet

- U24 and U16 died because of the broken connector next door. Likely, not proven.
- A cracked trace "beeps but does not carry the clock". All that is proven is that the jumper helped.
- The first XPS 13 does not start because of its CPU.
- Boards that will not take 20 V without a living battery are more often ASUS.
- Replay-protected flash chips (RPMC) became common with Intel's 11th generation. The repairer says this from memory.

## 5. Theories that were disproved

| What was suspected | What ruled it out | Board |
|---|---|---|
| short on the main rail | megaohms to ground at 3.2 V | X409JA |
| the panel's backlight driver chip | 0 V at the output without a short pointed to a break before it; a new inductor, and the same chip lit the backlight | BOE NE156FHM-N4X |
| dead charger chip | ACDET, supply and REGN in place; a new input MOSFET fixed everything | X409JA |
| the 1.8 V rail, it reads 700 Ω | the laptop came alive and nobody touched that rail | X409JA |
| dead standby regulator | enable driven from outside: the rails came up and stayed | HP 15-ay |
| corrupted EC code | byte-for-byte comparison with the copy in the BIOS dump | HP 15-ay |
| three more faulty boards | another adapter | HP 15-ay |
| disk wires swapped | checked against the boardview | Vostro 3568 |
| the BIOS is corrupted, so Type-C will not update | BIOS rewritten, still 1 % | B1400CEPEY |
| dead audio codec | a new one did not help; on another board of this type the native firmware did | X415EA |
| MOSFETs of one port stay off | the same on every port | XPS 13 7390, first |
| the shared 3.3 V that opens the ports is missing | about 20 V already after the MOSFETs | XPS 13 7390, first |
| a load is dragging down the charger's 5 V | 20 kΩ to ground, only 0.3 mA through the chip | XPS 13 7390, first |
| shorted low-side charger MOSFETs | 50 kΩ to ground, the same as on the second board | XPS 13 7390, first |
| dead power button | 3 V at rest, drops when pressed | XPS 13 7390, first |
| does not start because of the BIOS | another image changed nothing. Caveat: we do not know whether the verify after writing passed | XPS 13 7390, first |
| NVMe is missing because contact 69 is at ground | continuity check: not shorted | XPS 13 7390, second |
| **"trace 53 is intact"** | 0.28 V, as on a good one, and still cracked. Found by eye | XPS 13 7390, second |
| the board dies because a rail is shorted | seven readings, no short | LA-L931P |
| the board cannot get through power-on, the CPU is dead | there is a picture on battery | LA-L931P |
| corrupted BIOS code | every compressed section unpacked; the behaviour was the same with another one flashed | LA-L931P |
| the D32 protection part, then the connector, then DT9 | taken off one by one, the number did not change | LA-L931P |
| **"U16 is not guilty"** | a false acquittal: U18 had been removed, not U16 | LA-L931P |
| a short inside the board itself | once the real U16 was replaced, CC1 read megaohms | LA-L931P |
| CC shorted to the supply in the connector | a healthy laptop "beeped" the same way: the breakout labels were wrong | LA-L931P |
| **"the new U24 is soldered well"** | 0.6 V on both CC lines and a steady 5 V with the battery did not prove it; another chip, soldered anew, helped | LA-L931P |
| melted Wi-Fi connector | it was broken: the agent wrote "melted" from a photo | LA-L931P, the other laptop |
| this is a different laptop model | the parts in the photo belonged to the small board next door | XPS 15 9575 |

The three rows in bold are about the opposite mistake: **declaring a part innocent too early**. It cost more than all the others.

## 6. Looks like a fault, but it is normal

- **8 V on the main rail instead of 20.** The XPS 13 7390 has a 2S battery, and the charger keeps the rail near its voltage. We measured 8 V with no battery connected.
- **`VCCIO` at 0 V before power-on** on the same board: by the schematic it comes up later.
- **Tens of ohms on CPU and memory rails.** The LA-L931P with 18 Ω on the core, 29 on the graphics and 41 on the memory rail booted later. That is not a norm for other boards, just a reason not to shout "short".
- **Resistance creeping up,** 150 kΩ and rising: the meter is charging the capacitors.
- **The laptop switched on by itself from the adapter** (X415EA, plus the repairer's experience with ASUS).
- **Signals stay high in sleep** (X415EA, modern standby).
- **Charge current wandering between 2.0 and 3.5 A** while the laptop runs: the adapter is shared between work and charging (X415EA).
- **Battery voltage jumped from 7.43 to 8.06 V within six seconds** of charging. That is the charger at work, not stored charge (X415EA).
- **The board's temperature sensor did not notice a stopped fan:** it sits far from the heatsink (X415EA).
- **The file you read is 272 bytes larger than the chip.** The programmer added a tail. We saw it on the Acer A515-57, the X409JA and the X415EA; before writing, make sure that the extra bytes really are at the end, cut them off in a copy and check that the rest equals the capacity of the chip.
- **The chip name in the programmer does not match the board.** Somebody may have picked that line at random; trust the marking on the package.
- **Two reads of one chip on different days differ** in the settings and in the ME's working data (X415EA). Two reads in a row must not differ.

## 7. Where our own records disagree

| About | One record | Another | What to make of it |
|---|---|---|---|
| native X415EA firmware | BIOS 307 | BIOS 305, and 307 is the EC build | trust the second: it was examined later and in more detail |
| foreign BIOS in the X415EA | version 302 in one file name | 303 in another name and in the description | the image contains both strings, 302 and 303, hence the mix-up. Nobody worked out which one is the BIOS version; here we just say "X515EAU firmware" |
| where `SUSB_EC#` was picked up | the jumper suggested by the boardview | the repairer chose another, handier point | the point is not recorded; it does not change the timing |
| A5 and the supply on the breakout board | beeps | does not beep, repeated with a photo | trust the repeat |
| where the charger chip in the first XPS 13 came from | from the second board, "as planned" | the second one carries a third chip, found separately | the origin of the first is not directly confirmed |
| small parts above the JUART1 connector on the XPS 13 | the question was about three parts | two were restored | the third was never identified |
| model of the ThinkBook with the broken Wi-Fi | 15 G4 by a catalogue | just G4 elsewhere | the repairer did not confirm the model; the LA-L931P board code is right |
| battery current of the X415EA without the adapter | about 0.78 A | 3.0 A | different captures, the load was not recorded |
| fan speed of the X415EA | "no channel for fan speed" | the speed was captured | the first note is out of date; the moment of a button press, though, really was never captured |

## 8. What we still do not know

- **X409JA:** which of the two input MOSFETs was shorted, and why.
- **HP 15-ay:** how the EC pin was fixed for good.
- **XPS 13 7390, first:** why it does not start. Never measured: `+3V_PCH_DSW`, the supply of the deepest standby part of the chipset, the lines between EC and chipset, and the button pulse in peak-hold mode.
- **XPS 13 7390, second:** what ended the restart loop, the resistors, the washing or the reflow.
- **LA-L931P:** what killed U24 and U16; the marking on the U24 that works; whether the original firmware memory U15 was good, since it was replaced together with U24; how hot the controller gets under load.
- **X415EA:** why ACOK reads 4.65 V instead of the calculated 6.0; why ILIM reads 1.38 V instead of 1.17, and 54 kΩ to ground instead of 64. The board works like this, but we do not call these numbers a norm.
- **X415EA with native firmware:** start timings, charge steps, microphone, sleep.
- **X515EA:** which file fixed it and whether it was checked afterwards.
- **ThinkPad T14s Gen 2 (NM-D361 Rev 2.0):** flooded, will not take 20 V. No readings yet, cause unknown.
- **Acer EX215-53G (Quanta ZAUI board):** a different type of power connector is still only planned.
- **NM-C821:** memory size, whether the system loads, a memory test.
- **BOE NE156FHM-N4X panel:** the values of the inductor and the capacitors; what the inductor died of; whether the last check was done in the laptop or on the test one.
- **On no board at all** did we properly record the current before and after the button. It is the biggest hole in the table.

## 9. How to keep a table like this yourself

1. **Write the number down at once,** before the next measurement. By the evening you will not remember which board it was or whether the adapter was in.
2. **One row, one number.** The state of the board is a must: adapter, battery, button, what has been removed. Without it the number is useless.
3. **Write down what you expect before you measure** and where that came from. No reference: say `unknown`.
4. **Measure working boards.** A healthy laptop is open for new thermal paste: take five points, the main rail, the 3.3 and 5 V standby rails, memory and core, all to ground with no power. The current the board draws before and after the button is useful too.
5. **Measure the same point again after the repair.** A before-and-after pair from one board is worth more than two different boards.
6. **The number looks odd: keep it.** Do not adjust it or delete it, add "cause unknown".
7. **Record a disproved theory together with the reading that killed it.** Next time it will save you an evening.
8. **Do not call anything a norm before three healthy boards of the same revision.** This is a suggestion, not a standard: we have not got to three anywhere yet.
9. **Keep other people's numbers apart,** with a link. Mix them in, and in a month you will not know yours from theirs.
10. **Before publishing** remove serial numbers, labels, customer data and the contents of dumps.

Table header to copy:

```
date;device;board;point;net;state;mode;expected;expected_from;reading;board_condition;what_it_meant;confidence
```

---

<a id="ru"></a>

# 🇷🇺 Чему научили живые платы

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

[Таблица замеров](measurements.csv)

## 1. Что это за файл и насколько ему верить

Здесь только то, что узнали от живых плат: мастер мерил, паял, включал, а агент записывал и сверял со схемой. Книг и чужих таблиц здесь нет. Период — с 14 октября 2026 по 1 января 2027 года.

- **Одна плата и один замер — это не норма.** Почти каждое число снято один раз. Это пример, с чем сравнить, а не граница «годен — не годен».
- **Самые крепкие сведения — пары:** больная плата и такая же живая, или две одинаковые линии одного порта.
- **Записи до 25 декабря** (HP 15-ay, ThinkPad L14, Vostro 3568, Dragonfly, B1400, правка ACPI) восстановлены по кратким сводкам старых чатов. Номера деталей в них с чертежом платы не сверяли.
- **ASUS X415EA R2.0** в таблице отмечена как исправная: она включалась и работала. Но во время съёмки в ней была чужая прошивка от X515EAU и неродной входной транзистор, поэтому звука не было и клавиши путались.
- **«Работает»** значит, что так сказал мастер, проверив ноутбук. Чисел после ремонта часто нет.

**Как читать `measurements.csv`.** Одна строка — одно показание. Столбец `expected_from` говорит, откуда ждали число: `schematic` — схема или борда, `datasheet` — даташит, `calculation` — расчёт по номиналам, `healthy board` — живая плата или исправная соседняя линия, `unknown` — ориентира не было или не записано, откуда он. Если ориентиром была чужая таблица, числа из неё нет, стоит `outside source, not included`. Столбец `board_condition` описывает плату в момент замера: `faulty` — в ремонте, даже если сама эта линия в порядке; `donor` — плата для сравнения: в этой точке исправна, но сама не обязательно рабочая.

**Про безопасность.** Сопротивление, диод и прозвонка — без блока и без батареи. Подавать напряжение от лабораторного блока можно только на линию, рабочее напряжение которой известно, без адаптера и без батареи. Сначала убедиться, что не пробит ни один верхний ключ: через него напряжение уйдёт прямо в питание процессора или памяти. Начинать с 1 В или меньше и малого предела тока, поднимать понемногу и оставаться ниже рабочего. Никогда не подавать его в линии CC и ни в одно питание процессора, чипсета и памяти. Дальше это правило повторяется там, где такой приём упомянут.

## 2. По узлам

### 2.1. Вход питания

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| не включается, на силовой шине 3,2 В вместо 19 | шина на землю — мегаомы; ACDET 2,6 В; питание зарядника 19,5 В; REGN около 6 В; затворы входных ключей 3,2 В, на живой плате 25 В | неисправен один из двух входных транзисторов; какой и между какими выводами пробит, не записано | зарядник жив и видит блок, а затвор стоит на напряжении шины: сначала прозвонить ключи, а не менять зарядник. Около 3 В при мегаомах — это подпитка схемы защиты, а не «просевшие 19» | ASUS X409JA rev 2.0, 26.12. Замеры на двух платах, транзистор заменён, включился |
| по Type-C 20 В есть, потребление ноль, на всех портах одинаково | на входе зарядника около 20 В, `B+` прыгает 6 → 2–3 В, собственные 5 В зарядника всего 2,8 В; на второй такой же плате в той же точке ровно 5 В | зарядник ISL88738, его пайка или один из двух конденсаторов рядом; что именно, не разделили | одинаково на всех портах — искать общее после портов. Собственное питание зарядника мерить раньше, чем его ключи | Dell XPS 13 7390, LA-H931P Rev 1.0, 28.12. После перепайки 5,1 В и `B+` около 8 В |
| четыре платы «не включаются» | — | три из четырёх исправны: без батареи их не запускал оригинальный блок HP на 330 Вт, с обычным для этого ноутбука заработали | прежде чем лечить плату, взять блок, который положен этой модели: то же напряжение, разъём и полярность, мощности хватает. По сводке, блок отвергает EC по линии опознания | HP 15-ay, LA-D707P, ноябрь. Проверка другим блоком |
| симптом не записан | чисел нет | плохой разъём питания; поставлен похожий, плата подпилена | после пилы убрать опилки и до пайки прозвонить плюс на землю: пила может замкнуть слои | Acer на плате Quanta Z8E, DAZ8EMB18A0 rev A, 28.12. Слова мастера |
| снят входной транзистор | после замены, плата работает: 19,66 В у блока, 19,35 после ключей | вместо родного встал PK616BA, плата включается | на исправном входе потеря от блока до шины была 0,31 В. Ток при этом не мерили, нагрев ключа под нагрузкой тоже | ASUS X415EA R2.0, 30–31.12. Замеры мастера |

### 2.2. Дежурные питания и запуск

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| вентилятор дёргается, нет дежурных 3,3 и 5 В | 19 В на шине есть; разрешение внутренних стабилизаторов около 4,5 В | непропай вывода 20 EC, это его сброс: EC не давал команду | нет дежурных — сначала узнать, есть ли команда. Мастер прижал вывод, и плата стартовала с картинкой | HP 15-ay, LA-D707P, ноябрь. Прижатие вывода; как закрепили потом, не записано |
| дежурные есть, на кнопку не реагирует | 3,3 и 5 В, 1,8 В, 1 В чипсета, `RSMRST#` 3,3 В, 32 кГц есть; `SLP_S4#` 0 В | причина не найдена, плата списана | список того, что было в норме у неживой платы, — в таблице. Мастер думает на процессор, доказательства нет | Dell XPS 13 7390, LA-H931P Rev 1.0, 28.12 |
| светодиод горит, картинки нет, крутится по кругу | на плате пустые места; новые резисторы измерены: 47 и 100 кОм | сгнили два резистора. По схеме такая пара включает питание `VCCIO` | после залития искать не только коррозию, но и пустые места. Плату тогда же отмыли и пропаяли, поэтому доказать вклад одних резисторов нельзя | Dell XPS 13 7390, вторая плата LA-H931P, 28–29.12. Ноутбук работает |
| от Type-C стартует и гаснет через 3–15 с, картинки нет | семь питаний на землю: 8, 18, 48 кОм, 41, 137, 18, 29 Ом — КЗ нет | от батареи ноутбук запустился и показал картинку: неисправен вход Type-C, а не плата | сломан вход — первая проба от батареи. Только если плату не заливали и на силовой шине нет КЗ: батарея ток не ограничивает | Lenovo ThinkBook 14 G4, LA-L931P Rev 1A, 29.12. Включение от батареи |

### 2.3. Type-C

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| нижний порт: 5 В, работает одной стороной | CC1 на землю 74 Ом, CC2 — мегаомы | пробита U16, защита линий CC (TPD6S300). После замены мегаомы | CC1 и CC2 одного порта сравнивать между собой: норма из таблицы не нужна | LA-L931P Rev 1A, 29.12. Замена |
| тот же порт | питание порта на землю 9 Ом | пробита U24, общий контроллер Type-C (TPS65994). После замены 150 кОм и растёт | на одном порту бывают две поломки сразу. Виновную показал нагрев: 3 В от лабораторного блока, 0,3 А, грелась U24. Подавали только в линию питания порта, где обычно 5–20 В, без адаптера и без батареи. Предел тока на блоке не записан, а ставить его нужно всегда; в CC и в питания процессора так нельзя | там же |
| 20 В в трёх положениях вилки из четырёх, в четвёртом измеритель мигает около трёх раз в секунду | CC1 и CC2 у контроллера одинаковые, 0,6 В в режиме диода | плохо запаяна или повреждена новая U24. Поставили другую, и 20 В появились во всех четырёх положениях | после замены BGA часть положений не работает — сначала подозревать свою пайку. Одинаковые числа в режиме диода её не оправдывают | там же. Впаяна другая микросхема; чип был плох или пайка, не разделили |
| с батареей на всех сторонах ровно 5 В | 5,02–5,03 В, 0,02 А | та же U24 | ровные 5 В и отсутствие мигания не снимают подозрений с контроллера | там же |
| обновление прошивки Type-C висит на 1 % | чисел нет; BIOS перешили рабочим файлом, не помогло | неисправен сам ANX7447, помогла замена | по сводке, его прошивка лежит внутри чипа, поэтому BIOS её не лечит | ASUS B1400CEPEY rev 2.1, декабрь. Замена |
| сломаны оба разъёма, один сгорел | чисел нет | под сгоревшим выгорела и дорожка; ступенчатые разъёмы подошли от ThinkBook 14, от ThinkPad не подошли | разъём сгорел — проверить дорожки рядом. Модель донора известна примерно, ITL или ARE | HP Elite Dragonfly 13.5 Chromebook, DA00GRMBAI0, декабрь |

### 2.4. M.2, NVMe, SATA и Wi-Fi

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| после восстановления разъёма SATA виден, NVMe нет | контакты 53 и 55 на землю: 0,28 В в режиме диода, на целом разъёме столько же; 69 на землю не замкнут; линия 0 совпала с целой | на дорожке контакта 53 частичная трещина; после перемычки NVMe появился | виден SATA — значит, питание, земля и линия 0 хотя бы живы; держатся ли 3,3 В под нагрузкой NVMe, это не доказывает. Остаются 53 и 55 (частота), 50 (сброс), 52 (запрос частоты), 69 (тип диска). Диод и прозвонка качество дорожки не показывают | Dell XPS 13 7390, вторая плата, 28.12. Перемычка. Сопротивление самой дорожки не мерили |
| диск на проводах не определяется | соединения сверены по борде, верные | провода пар шли врозь; скрутили TX отдельно, RX отдельно, диск заработал | высокоскоростная пара — это пара. Соединено верно, а диска нет — скрутить | Dell Vostro 3568, ноябрь |
| Wi-Fi сломан, по плате прошлись отвёрткой | чисел нет | сбит ключ питания Wi-Fi (G524B2T11U) и конденсаторы рядом, повреждены дорожка и площадка | начинать не с разъёма, а с вопроса «чего здесь не хватает»: сравнить пустые площадки со схемой и бордой | ThinkBook G4, LA-L931P Rev 1A, 29.12. Карта видит сети |

### 2.5. Изображение

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| нет подсветки | чисел нет, осмотр | на плате не было ключа питания подсветки AP22850; поставили — подсветка есть | у платы, с которой снимали детали, сначала проверить, всё ли на месте | Dell XPS 13 7390, вторая плата, 28.12 |
| нет подсветки, предохранитель на материнской плате целый | на плате самой матрицы: выход на землю без замыкания, при включении 0 В; мегаомы от предохранителя до диода и на самом дросселе | треснутый выходной конденсатор был в замыкании, предохранитель матрицы сгорел, дроссель в обрыве. Дроссель с донора, два конденсатора: работает | 0 В на выходе без замыкания — сначала искать обрыв по дороге или пропавший вход, а уже потом думать на драйвер: вход попадает туда сам, через дроссель и диод. Оборванный дроссель бывает идеальным на вид. Перед новым прозвонить вывод ключа на землю | матрица BOE NE156FHM-N4X, 01.01 |
| картинки нет, но плата стартует | — | картинка появилась при работе от батареи: дело было во входе питания | «нет картинки» ещё не значит «экран» или «видеоядро» | LA-L931P Rev 1A, 29.12 |

### 2.6. Мультиконтроллер и клавиатура

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| плата в чужом корпусе, клавиши не те | `R 5 4 8 9` печатают `G T Y W U`, пять из пяти по предсказанию | раскладка лежит в прошивке EC и рассчитана на другую клавиатуру | предсказать несколько клавиш до прошивки и нажать. Совпало — причина доказана без паяльника | ASUS X409JA, 26.12. Заменены 128 байт раскладки, клавиатура работает |
| клавиши путаются и нет звука | `G H T W O` печатают `r l 5 8 3`; по видео 23 клавиши из 23 | в чипе прошивка родственной модели X515EAU | два странных симптома сразу — смотреть, чья прошивка | ASUS X415EA R2.0, 30–31.12. Родная прошивка вернула и звук, и клавиши |
| батарея молчит, EC занят | анализатор: EC зовёт батарею каждые 5 мс, 31 секунду подряд | обычный поиск батареи, ноутбук при этом работает | шквал коротких запросов на шине — не поломка EC | X415EA R2.0, прошивка X515EAU, 31.12. Запись анализатора |
| ток заряда растёт ступенями 0,32 → 2,30 → 3,58 А | анализатор | ступень 2,30 А — особенность прошивки X515EAU | ступени заряда зависят от прошивки; с родной это не проверено | там же |

### 2.7. Прошивки

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| не включается | дамп проходит все проверки строения: карта областей, 13 томов с верными суммами, версии читаются | после прошивки другого файла ноутбук ожил | целый по виду дамп может быть нерабочим. Говорить «файл хороший» по одному виду нельзя | Acer Aspire A515-57, LA-M211P, 26.12 |
| «failed to recover me region» | в дампе область ME растянута до 16 МБ, BIOS объявлен за пределами чипа, из 16 томов осталось 4 | испорчены карта областей и сам BIOS | сначала смотреть карту областей, а не чистить ME | ThinkPad L14 Gen 2, NM-D271, октябрь. Прошит готовый чистый комплект, какой именно — по памяти |
| не включается после прошивки файла из интернета | по файлам: другой микрокод и другая карта областей | залит образ от X409JA, другое поколение процессора | до записи сверить модель внутри файла, микрокод и карту областей. Здесь переписан весь чип, встроенная утилита это не вернёт, нужен программатор | ASUS X515EA, 25.12. Только по файлам; проверка после починки не записана |
| после смены BIOS нет звука | по файлам: в BIOS нет таблицы для звуковой микросхемы платы | родная прошивка вернула звук, кодек не меняли | пропал звук после прошивки — кодек менять последним. На другой X415EA его заменили, не помогло | ASUS X415EA R2.0, 31.12. На железе |
| на всякий случай прошили другой BIOS | поведение не изменилось | дело было не в прошивке | собранный образ оказался рабочим: BIOS и EC с другой такой же платы, ME, MAC-адрес и данные ноутбука свои | LA-L931P Rev 1A, 29.12. Этот BIOS в ноутбуке и остался |
| нужно было скрыть от системы одно устройство ACPI | — | в пяти таблицах DSDT метод `_STA` исправлен на ноль, суммы пересчитаны, секция сжата заново, размер прежний | готовый файл распаковать ещё раз и убедиться, что отличается только задуманное, и лишь потом писать | плата AM4, модель не записана, 14.10. Слова мастера: работает |
| ремонт живёт в BIOS, а Windows его обновляет | диспетчер устройств показывает номер версии `FFFFFFF` вместо `203` | в копии BIOS завышен номер версии | Windows новый номер видит. Действительно ли обновления больше не придут, ещё не проверено; обновлений безопасности BIOS тоже не будет | ASUS X409JA, 26.12 |

### 2.8. Вентиляторы

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| родных вентиляторов нет | порядок проводов сопоставлен по схемам и фото | два HP L03854-001 работают вместо родных: синий — PWM, коричневый — +5 В, серый — тахо, чёрный — земля | на разъёме платы: 1 — +5 В, 2 — PWM первого, 3 — тахо первого, 4 — PWM второго, 5 — тахо второго, 6 — земля | Dell XPS 15 9575, LA-F211P, 30.12. Подтверждено только тем, что работает: цвета не прозванивали, обороты и температуры не записаны |
| вентилятор придержали пальцем | 2820 об/мин сразу после отпускания, через 15 с 2580 | управление исправно: разгон и плавный возврат | проба показывает, жива ли обратная связь. | ASUS X415EA R2.0, 31.12. Анализатор, два импульса на оборот приняты без проверки |

### 2.9. Распаянная память

| Признак | Что намерили | Что оказалось | Что из этого взять | Плата, дата, чем подтверждено |
|---|---|---|---|---|
| нужно отключить распаянную память | замеров нет | в BIOS нашёлся заводской вариант «только планка», его и поставили; ноутбук стартовал без артефактов | искать готовый заводской вариант надёжнее, чем обнулять данные памяти | Lenovo NM-C821 rev 1, 30.12. Объём памяти и тест не проверены. КЗ в самих чипах это не лечит: питание у них остаётся |
| то же, похожий ноутбук на Intel | — | отключение работало, но обновления BIOS из Windows всё возвращали | отключили память в BIOS — сразу думать об обновлениях | ThinkBook на Intel, модель и дата не записаны. Слова мастера |
| то же, обнулили данные памяти | по файлу: в трёх блоках не сошлись контрольные суммы | победить не удалось, плата ушла на запчасти | возможно, виноваты суммы, но это догадка по файлу | ThinkBook 14 G2 ARE, дата не записана |

## 3. Как запускается исправная X415EA: запись анализатора

**Оговорка ко всему разделу.** Одна плата, ASUS X415EA R2.0 (Tiger Lake), 31.12.2026. В чипе стояла прошивка **X515EAU** (EC версии 204), а не родная. Входной транзистор неродной. Плата включалась **сама, от вставленного блока**, момент нажатия кнопки не снят. С родной прошивкой записей пока нет: времена могут быть другими.

Анализатор дешёвый, 8 каналов; писали на 2 и 4 МГц, он умеет и быстрее. Сигналы `PM_RSMRST#`, `SUSB_EC#` и `PLT_RST#` видели как «ноль или единица», вольты на них не мерили.

**Порядок после подключения блока, батарея уже стоит**

| Что происходит | Время | Сколько раз снято |
|---|---|---|
| EC просыпается и пишет заряднику девять слов подряд | начало отсчёта | одинаково во всех стартах, которые разобрали |
| `PM_RSMRST#` поднялся, сам, до кнопки | через 0,237 с после девятого слова | время один раз, сам порядок — три записи из трёх |
| вторая группа слов заряднику | через 0,628 с после девятого слова | два раза |
| `SUSB_EC#` поднялся | через 0,418 с после `PM_RSMRST#` | один раз |
| появилось `+3VS`, видно по подтяжке тачпада | через 0,418 с после `PM_RSMRST#`; в другой записи через 0,367 | два раза, условия разные: во втором случае EC уже работал от батареи |
| `PLT_RST#` снят, процессор пошёл | через 0,243 с после `SUSB_EC#` | один раз; заранее ждали 0,247 |

`SUSB_EC#` и `+3VS` сняты в разных записях, поэтому складывать их в одну шкалу с точностью до миллисекунд нельзя.

Отдельно сняты три включения подряд из выключенного состояния, с блоком и батареей: первый раз EC читает датчик температуры через 0,253, 0,254 и 0,255 с после `+3VS`. Отсчёт здесь от `+3VS`, а не от кнопки: её канала не было.

**Что показывают эти три сигнала в разных состояниях**

| Состояние | `PM_RSMRST#` | `SUSB_EC#` | `PLT_RST#` |
|---|---|---|---|
| только батарея, кнопку не нажимали | 0 | 0 | 0 |
| выключен, блок подключён | 1; при одном из выключений упал на 1,305 с | не снимали | не снимали |
| работает | 1 | 1 | 1 |
| сон Windows, 91 секунда | 1 | 1 | 1 |
| перезагрузка из Windows | 1 | 1 | 0 на 0,154 с |

**Что из этого взять**

- На этой плате `PM_RSMRST#` встаёт от одного блока. Ноль при вставленном блоке здесь уже повод искать.
- Во сне Windows все три сигнала остаются, значит, и питания, скорее всего, на месте; каждое отдельно мы не мерили. Это современный сон (Modern Standby). Ноутбук с прежним сном S3 основные питания гасит. В обоих случаях спящий ноутбук под напряжением: перед пайкой выключить, снять блок и батарею.
- При перезагрузке падает только `PLT_RST#`. Если падает и `SUSB_EC#`, это ещё может быть законный сброс с выключением питаний. Падает `PM_RSMRST#` — подозревать дежурное питание. Это вывод, на больной плате не проверен.

**Напряжения той же платы мультиметром** (блок подключён, батареи нет): ACDET 2,626 В при 19,43 В на входе зарядника, REGN 6,00 В, +5VSUS 5,16, +3VA_DSW 3,38, +1.8VSUS 1,81, +1.2V 1,24. Два числа с расчётом не сошлись, о них в разделе 8.

## 4. Приёмы мастера

### 4.1. Проверено руками

- **Живая плата рядом.** «Там 25 В, здесь 3,2» нашло поломку X409JA быстрее любой таблицы. Мерить обе в одном состоянии.
- **Поделить систему пополам.** Сначала то, что ломается чаще и проверяется без разборки, потом заведомо рабочий узел вместо подозреваемого. Нет подсветки: предохранитель на материнской плате, потом тестовая матрица, и ясно, в какой половине копать (Dell LA-L246P).
- **Сравнить две одинаковые линии.** CC1 74 Ом и CC2 мегаомы: вторая линия сама служит нормой (LA-L931P).
- **Сняли деталь, а число не изменилось — одна прозвонка:** точка замера и площадка снятой детали. Не звонится — сняли не ту. Так нашлась бы ошибка с U18 и U16: корпуса одинаковые, 3×3 мм, стоят почти зеркально, отличаются числом выводов, 16 и 20.
- **Искать нагревом.** 3 В и 0,3 А в питание порта с 9 Ом показали виновную микросхему. Условия все сразу: рабочее напряжение линии известно, подаём ниже него, ток ограничен, адаптера и батареи нет; в CC и в питания процессора — никогда.
- **Прижать вывод микросхемы.** Плата ожила, пока прижимали вывод EC, — непропай найден (HP 15-ay). Плата под напряжением, поэтому прижимать только тем, что не проводит ток: деревом или пластиком.
- **Команда или исполнитель.** Нет питания — сначала узнать, пришла ли команда на включение. На HP 15-ay входу разрешения дали команду снаружи, подняв резистор в его цепи: питания появились и держались, значит, преобразователь исправен. Чем и с какими ограничениями подавали, в сводке не сказано, поэтому рецептом это не считать.
- **Накатать шарики без трафарета.** BGA на 50 шариков с шагом 0,4 мм мастер накатал паяльником с двух сторон, без пасты. Часть микросхем сгорела, рабочей стала одна из следующих. Получается, но запас деталей нужен.
- **Термопинцет** для дросселей и флешек без площадки на брюхе, а ещё чтобы поставить конденсаторы рядом с тем, что греть нельзя, например со шлейфом, приклеенным к стеклу матрицы.
- **Найти номинал пропавшей детали без борды.** Выписать, что есть в схеме своей платы и чего нет на борде родственной. Среди этих деталей искать группу рядом с нужным местом. Решил замер: пара 47 и 100 кОм подошла только к одному варианту (XPS 13 7390).
- **Точку показывать на фото платы.** Масштаб проверять по корпусам рядом: 0201, 0402, SOT23-5. На LA-L931P ошибка уменьшилась с 0,79 до 0,13 мм.
- **Новую оснастку сначала на исправном ноутбуке.** У переходной платы Type-C все надписи сдвинуты на одну дырку. Из-за них зря перепаяли два разъёма.
- **Предсказание записать до проверки.** Клавиши X409JA и обмен EC с зарядником X415EA сначала записали, потом проверили. Совпадение после этого что-то доказывает.
- **Читать чип дважды** и сравнивать файлы. Своё чтение хранить, даже если оно нерабочее.
- **Цвет провода ничего не значит.** У нашего анализатора чёрный — это канал, а земля зелёная. Распиновку прозвонить до подключения.

### 4.2. Опыт мастера, чисел и протокола нет

- **Type-C со смятыми контактами или КЗ** пару раз начинал дымить вместе со штекером. Незнакомый порт сначала осмотреть и прозвонить питание на землю, потом включать через проходной измеритель. Он ток не ограничивает и порт не спасает.
- **Вольтам проходного измерителя верить, амперам нет.** По тому, как бегут цифры, видно, идёт ли заряд.
- **ASUS сам включается от блока** после сброса CMOS. Запустился один раз и батарея на месте — дальше ждёт кнопку.
- **Датчики корпуса** бывают кнопкой, оптические и магнитные. У части Acer концевик нижней крышки отключает батарею. У Lenovo встречалось, что ноутбук включается, а система не грузится. Разобранный ноутбук «не работает» — спросить, работал ли он собранным.
- **Один ноутбук не включался, лёжа на крышке,** в обычном положении работал. Модель точно не вспомнили.
- **Процессор застрял на 0,4 ГГц.** В одном случае сигнальная дорожка от батареи была частично перебита и замкнута, и это проявлялось только с батареей. В другом были сбиты мелкие детали.
- **Latitude 5420:** один порт даёт 20 В, другой застрял на 5 — частая история.
- **Windows приносит BIOS новее,** чем лежит на сайте производителя.
- **Дамп с рабочего ноутбука обычно в состоянии `Initialized`,** подготовленный к заливке — `Configured`. Это только состояние ME, а не признак, что файл подходит вашей плате. Чужой дамп без очистки ME даёт долгий старт и другие странности. Свой на свою плату мастер не чистит.
- **Выломанные M.2** приходят почти постоянно. Не виден диск — спросить, меняли ли разъём, и осмотреть дорожки.
- **Липкую грязь с пластикового корпуса** взяло средство для плит, со второго раза и не до конца; вода и спирт не взяли. На плату так не делать.

### 4.3. Догадки, пока без проверки

- U24 и U16 пробило из-за сломанного соседнего разъёма. Вероятно, не доказано.
- Треснувшая дорожка «звонится, но не проводит частоту». Доказано только, что помогла перемычка.
- Первая XPS 13 не стартует из-за процессора.
- Платы, которые не берут 20 В без живой батареи, чаще ASUS.
- Флешки с защитой от подмены старым содержимым (RPMC, счётчик внутри чипа) массово пошла с 11-го поколения Intel. Мастер говорит по памяти.

## 5. Опровергнутые версии

| Что подозревали | Чем отсекли | Плата |
|---|---|---|
| КЗ на силовой шине | мегаомы на землю при 3,2 В | X409JA |
| драйвер подсветки на матрице | 0 В на выходе без замыкания указали на обрыв до него; с новым дросселем та же микросхема зажгла подсветку | BOE NE156FHM-N4X |
| неисправен зарядник | ACDET, питание и REGN на месте; замена входного ключа всё вернула | X409JA |
| виновата линия 1,8 В, на ней 700 Ом | ноутбук заработал, её не трогали | X409JA |
| неисправен преобразователь дежурных | внешняя команда на включение: питания появились и держатся | HP 15-ay |
| испорчен код EC | побайтное сравнение с копией в дампе BIOS | HP 15-ay |
| ещё три платы неисправны | другой блок питания | HP 15-ay |
| перепутаны провода диска | сверка по борде | Vostro 3568 |
| испорчен BIOS, поэтому Type-C не обновляется | BIOS перешит, всё равно 1 % | B1400CEPEY |
| умер звуковой кодек | замена не помогла; на другой такой же плате помогла родная прошивка | X415EA |
| закрыты ключи одного порта | на всех портах одинаково | XPS 13 7390, первая |
| нет общих 3,3 В, которые открывают порты | около 20 В уже после ключей | XPS 13 7390, первая |
| 5 В зарядника сажает нагрузка | 20 кОм на землю, через чип всего 0,3 мА | XPS 13 7390, первая |
| пробиты нижние ключи зарядника | 50 кОм на землю, как на второй плате | XPS 13 7390, первая |
| не работает кнопка | 3 В в покое, при нажатии падает | XPS 13 7390, первая |
| не стартует из-за BIOS | другой образ ничего не изменил. Оговорка: прошла ли сверка после записи, не известно | XPS 13 7390, первая |
| NVMe не видно, потому что контакт 69 сидит на земле | прозвонка: не замкнут | XPS 13 7390, вторая |
| **«дорожка 53 цела»** | 0,28 В, как на целой, — и всё-таки трещина. Нашли глазами | XPS 13 7390, вторая |
| плата гаснет из-за КЗ на питаниях | семь замеров, КЗ нет | LA-L931P |
| плата не проходит запуск, мёртв процессор | от батареи есть картинка | LA-L931P |
| испорчен код BIOS | все сжатые секции распаковались; после прошивки другого поведение то же | LA-L931P |
| виновата защита D32, потом разъём, потом DT9 | сняли по очереди, число не изменилось | LA-L931P |
| **«U16 не виновата»** | ложное оправдание: сняли U18, а не U16 | LA-L931P |
| КЗ внутри самой платы | после замены настоящей U16 на CC1 мегаомы | LA-L931P |
| в разъёме CC замкнута на питание | на исправном ноутбуке та же «прозвонка»: врали надписи переходной платы | LA-L931P |
| **«новая U24 запаяна хорошо»** | 0,6 В на обеих CC и ровные 5 В с батареей этого не доказали; помогла другая микросхема, впаянная заново | LA-L931P |
| разъём Wi-Fi оплавлен | он сломан: «оплавлен» агент написал по фото | LA-L931P, другой ноутбук |
| это не та модель ноутбука | детали на фото были с соседней маленькой платы | XPS 15 9575 |

Три строки жирным — про обратную ошибку: **невиновность признали рано**. Она стоила дороже остальных.

## 6. Похоже на поломку, а это норма

- **На силовой шине 8 В, а не 20.** У XPS 13 7390 батарея из двух групп, и зарядник держит шину около её напряжения. Намерено 8 В без батареи.
- **`VCCIO` 0 В до старта** на той же плате: по схеме питание включается позже.
- **Десятки ом на питаниях процессора и памяти.** LA-L931P с 18 Ом на ядре, 29 на графике и 41 на памяти потом запустилась. Это не норма для других плат, а довод не кричать «КЗ».
- **Сопротивление ползёт вверх,** 150 кОм и растёт: прибор заряжает конденсаторы.
- **Ноутбук включился сам от блока** (X415EA, плюс опыт мастера по ASUS).
- **Во сне сигналы питания остаются на месте** (X415EA, современный сон).
- **Ток заряда гуляет от 2,0 до 3,5 А** при работающем ноутбуке: блок делится между работой и зарядом (X415EA).
- **Напряжение батареи прыгнуло с 7,43 до 8,06 В за шесть секунд** после начала заряда. Это работа зарядника, а не набранная ёмкость (X415EA).
- **Датчик температуры платы не заметил остановленного вентилятора:** он стоит далеко от радиатора (X415EA).
- **Файл чтения больше чипа на 272 байта.** Программатор дописал хвост. Встретилось на Acer A515-57, X409JA и X415EA; перед записью убедиться, что лишнее действительно в конце, отрезать его в копии и проверить, что остаток равен ёмкости чипа.
- **Имя чипа в программаторе не совпадает с платой.** Строку в списке программатора могли выбрать наугад; верить надписи на корпусе.
- **Два чтения одного чипа в разные дни отличаются** в настройках и рабочих данных ME (X415EA). Отличаться не должны два чтения подряд.

## 7. Где наши записи расходятся

| О чём | Одна запись | Другая | Что думать |
|---|---|---|---|
| родная прошивка X415EA | BIOS 307 | BIOS 305, а 307 — номер EC | верить второй: её разбирали позже и подробнее |
| чужой BIOS в X415EA | версия 302 в имени одного файла | 303 в имени другого и в описании | внутри образа есть обе строки, 302 и 303, отсюда и путаница. Какая из них версия BIOS, отдельно не разбирали; в тексте пишем только «прошивка X515EAU» |
| где снимали `SUSB_EC#` | указанная по борде перемычка | мастер выбрал другую, более удобную точку | точка не записана, время от этого не меняется |
| A5 и питание на переходной плате | звонится | не звонится, повтор по фото | верить повтору |
| откуда зарядник в первой XPS 13 | со второй платы, «по плану» | на второй стоит третий, найденный отдельно | происхождение первого прямо не подтверждено |
| мелочь над разъёмом JUART1 у XPS 13 | спрашивали о трёх деталях | восстановлены две | третья не опознана |
| модель ThinkBook с повреждённым Wi-Fi | 15 G4 по каталогу | в общих записях просто G4 | модель мастер не подтверждал, плата LA-L931P верна |
| ток батареи X415EA без блока | около 0,78 А | 3,0 А | разные записи, нагрузка не записана |
| обороты вентилятора X415EA | «канала для оборотов нет» | обороты сняты | первая запись устарела; а вот момента нажатия кнопки действительно нет |

## 8. Что осталось неизвестным

- **X409JA:** какой из двух входных ключей был пробит и почему.
- **HP 15-ay:** как закрепили вывод EC.
- **XPS 13 7390, первая:** почему не стартует. Не померили `+3V_PCH_DSW`, питание самой глубокой дежурной части чипсета, линии связи EC с чипсетом и импульс кнопки в режиме захвата пика.
- **XPS 13 7390, вторая:** что убрало перезапуск по кругу — резисторы, отмывка или пропайка.
- **LA-L931P:** отчего пробило U24 и U16; какая маркировка у рабочей U24; цела ли была родная память прошивки U15, её меняли вместе с U24; как греется контроллер под нагрузкой.
- **X415EA:** почему ACOK 4,65 В вместо расчётных 6,0; почему ILIM 1,38 В вместо 1,17, а на землю 54 кОм вместо 64. Плата с этим работает, но нормой эти числа не называем.
- **X415EA с родной прошивкой:** времена запуска, ступени заряда, микрофон, сон.
- **X515EA:** каким файлом починили и проверяли ли после.
- **ThinkPad T14s Gen 2 (NM-D361 Rev 2.0):** залита, не берёт 20 В. Замеров ещё нет, причина не известна.
- **Acer EX215-53G (плата Quanta ZAUI):** разъём питания другого типа только собираются ставить.
- **NM-C821:** объём памяти, загрузка системы и тест памяти.
- **Матрица BOE NE156FHM-N4X:** номиналы дросселя и конденсаторов; отчего умер дроссель; где была последняя проверка, в самом ноутбуке или на том, что вместо тестера.
- **Ни на одной плате** толком не записан ток до и после кнопки. Это самая заметная дыра в таблице.

## 9. Как вести такую таблицу у себя

1. **Число записывать сразу,** до следующего замера. К вечеру забудется, какая была плата и стоял ли блок.
2. **Одна строка — одно число.** Состояние платы обязательно: блок, батарея, кнопка, что снято. Без него число бесполезно.
3. **Ожидание записать до замера** и указать, откуда оно. Нет ориентира — честно `unknown`.
4. **Мерить живые платы.** Исправный ноутбук разобран ради термопасты — снять пять точек: главную шину, дежурные 3,3 и 5 В, питание памяти, ядро, всё на землю без питания. Ещё полезен ток, который плата берёт до кнопки и после неё.
5. **После ремонта повторить ту же точку.** Пара «до и после» на одной плате ценнее двух разных плат.
6. **Число вышло странным — оставить.** Не подгонять и не стирать, дописать «причина не известна».
7. **Опровергнутую версию записывать с тем замером, который её снял.** В следующий раз он сэкономит вечер.
8. **Нормой называть не раньше трёх исправных плат одной ревизии.** Это предложение, а не стандарт: сами мы до трёх плат ещё нигде не дошли.
9. **Чужие числа держать отдельно** и со ссылкой. Смешаете — через месяц не отличите своё от чужого.
10. **Перед публикацией** убрать серийные номера, наклейки, данные клиентов и содержимое дампов.

Шапка таблицы для копирования:

```
date;device;board;point;net;state;mode;expected;expected_from;reading;board_condition;what_it_meant;confidence
```
