<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Repairs

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

Twenty-one records (the two XPS 13 boards count separately, the four HP boards share one). Fifteen solved, four in progress, two closed without a solution. "It works" always means that the repairer said so after checking the laptop itself. There are often no numbers after a repair: it came alive, thank goodness, and the hands are already on the next board. We write that down too.

Our six earliest cases happened before the shared folder existed. Most of them were restored from short summaries of old chats, so there are few details.

**On this page:** [power](#does-not-switch-on) · [Type-C](#type-c-input) · [flooded and broken](#flooded-and-broken) · [screens](#screens) · [firmware](#firmware-and-keyboards) · [improvised](#improvised-in-a-good-way) · [in progress](#not-finished-yet)

---

## Does not switch on

<a id="case-vhod-en"></a><!-- vhod: this repair is in IronOS. Changed the facts here? Check js/wow/fix-vhod.js there -->

### ASUS X409JA: 3.2 volts instead of nineteen

▶ *[Do this repair yourself](https://rom1ko315.github.io/zhelezo-os/en/#fix=vhod) on the Repair Bench of IronOS, in the browser. The readings are ours, the client is made up.*

**26 December.** 19 volts at the socket, 3.2 on the board. No short.

3.2 is not a random number: that is what a small protection circuit gives the line while the input MOSFETs are off. So they never switch on. The charger chip that turns them on has its supply and sees the adapter. Its control pin should be at about 25 volts, and it sits at the same 3.2 as the line.

A working board of a similar model lay on the desk. There it was 25. That pair, "25 there, 3.2 here", said more than any table.

One of the two input transistors was shorted. The replacement came from a donor. **It works.** Which of the two it was, we did not write down, and now we will never know.

<a id="case-chet-en"></a><!-- chet: this repair is in IronOS. Changed the facts here? Check js/wow/fix-chet.js there -->

### HP 15-ay: one sick out of four

▶ *[Do this repair yourself](https://rom1ko315.github.io/zhelezo-os/en/#fix=chet) on the Repair Bench of IronOS, in the browser. The readings are ours, the client is made up.*

**November.** Four boards, none of them "switches on". The fan twitches and stops.

On one of them we first blamed the standby supply, then the firmware of the embedded controller. In fact the controller was simply held in reset. The repairer pressed on pin 20 and the board started: a bad solder joint. How it was fixed for good, nobody wrote down. The other three turned out to be **healthy**. An original 330-watt HP adapter would not start them, and with a suitable one they all came on.

Before you treat the board, check the adapter.

### Acer Aspire A515-57: it looked fine to us

**26 December.** Did not switch on. The repairer flashed the BIOS and the laptop came alive. The agent had nothing to do with the fix. It compared the files afterwards.

The case is instructive all the same: the damaged dump passed every structural check we had. The regions are in place, the volumes are whole, the versions are readable. And the laptop does not start with it. Since then the agent is not allowed to say "the file is good" from its looks.

### Acer on a Quanta Z8E board: it was the socket

**26–28 December.** "It was the socket itself." There was no original one, so a similar socket went in, and the board was filed to fit.

There is a trap here that is easy to miss. According to the schematic, the original socket has a third contact, which must be at ground when the plug is in. A similar socket may not have it. Then the 19 volts are there, but the board will not let them in.

After filing and before soldering, with no power connected: clean off the dust and check the supply against ground. A file can short the copper layers of the board.

"Found it, all ok, this repair can be closed."

---

## Type-C input

### ThinkBook 14 G4

Two dead chips, a twin, a measuring board that lied, and a 50-ball BGA. It has its own story: **[Four hours with a ThinkBook](THINKBOOK.md#en)**.

### ASUS ExpertBook B1400: forever at one per cent

**December.** The Type-C firmware update stopped at 1 %. The BIOS was written with a programmer, from a file known to be good. The same thing.

The controller itself was to blame, an ANX7447. According to our notes its firmware lives inside the chip and not in the common flash, so rewriting the BIOS could not cure it. One from a donor went in. **It works.**

### HP Elite Dragonfly Chromebook: a stepped connector

**December.** Both Type-C connectors broken, one burnt together with a trace. The connectors are unusual, stepped, and we could not find them sold separately.

The repairer tried what was at hand. The ones from ThinkPads did not fit. The ones from some ThinkBook 14 did, an ITL or an ARE. We cannot be more precise: the donor had no bottom cover, so no label. **It works.**

---

## Flooded and broken

### Dell XPS 13 7390: the patient was written off, the donor came back to life

**28–29 December.** Two identical boards. The first came in for repair. The second was lying there as a donor: badly flooded, small parts already taken from it, the SSD connector torn off together with its traces.

**The first.** It took nothing from Type-C. 20 volts reach the charger chip, but for its own supply it makes 2.8 volts instead of five. On the donor board the same point has exactly five. The chip and two capacitors were resoldered and the standby supplies appeared. And that was all. The board went no further. We did not find the cause. The repairer thinks it is the processor, there is no proof. The board became a donor.

**The second.** The repairer washed it and went over the soldering. Then came the hunt for what was missing:

- **Two resistors had rotted away.** The pads are there, the parts are not, and there is no board file for this model either. The agent compared the schematic with a related board's drawing and got two candidates. The repairer had already fitted new ones and measured them: 47 and 100 kilohms. Only one candidate matched. This pair switches on a supply without which the start never gets as far as a picture. Perhaps that is why the board kept restarting; the washing and resoldering happened at the same time, so we cannot separate them.
- **No backlight,** because the chip that feeds it was missing. Most likely the repairer had taken it off at some point. One was moved over from the first board.
- **The SSD connector.** The agent labelled every contact on the photo: which are essential, which only add speed, which need not be done at all.

![M.2 connector contacts labelled right on the photo of the board](images/xps13_m2_contacts_en.webp)

*Red: essential. Green: power and ground. Orange: speed only. Grey: what we thought we could leave unrepaired on this particular board. Contact 69 is a note to ourselves too: it must not be shorted to ground, or the board takes the disk for a SATA one. For scale: the contacts are half a millimetre apart, and the card that goes in here is 22 mm wide.*

- **The last riddle.** The board sees a SATA disk but not an NVMe one. The contacts have continuity. A jumper wire to a clock contact helped. It looks as if the trace was cracked but not all the way: the multimeter "sees" it, the signal does not get through. Strictly speaking, all that is proven is that the jumper helped.

The former donor **works**, Type-C included. The repairer called the result fantastic. What helped most was the drawing of a different but related board, and points marked on photos.

<a id="case-otv-en"></a><!-- otv: this repair is in IronOS. Changed the facts here? Check js/wow/fix-otv.js there -->

### ThinkBook 15 G4: the screwdriver

▶ *[Do this repair yourself](https://rom1ko315.github.io/zhelezo-os/en/#fix=otv) on the Repair Bench of IronOS, in the browser. The readings are ours, the client is made up.*

**29 December.** (The model comes from a catalogue, by the board code.) Somebody had gone over the board with a screwdriver. Deep scratches down to copper, the SSD connector torn off together with its standoff, a power trace next to it cut. The Wi-Fi connector is broken, and around it there are empty places: the supply chip and capacitors were knocked off.

There is no single burnt part here. First you have to work out **what is missing at all**: only bare pads are left. The agent named the parts from the photo, the schematic and the board file. The repairer took the same ones from a donor and rebuilt a trace and a pad under the microscope.

"Soldered it up and restored the trace and the pad, measured the wifi and m2 connectors, cnvi works." Then the Wi-Fi saw networks. **It works.**

The torn-off SSD connector and the power trace were only mentioned the next day: fixed without a word, an ordinary thing. Broken M.2 connectors come in almost all the time.

---

## Screens

<a id="case-panel-en"></a><!-- panel: this repair is in IronOS. Changed the facts here? Check js/wow/fix-panel.js there -->

### BOE panel from a Dell: an inductor that looked perfect

▶ *[Do this repair yourself](https://rom1ko315.github.io/zhelezo-os/en/#fix=panel) on the Repair Bench of IronOS, in the browser. The readings are ours, the client is made up.*

**1 January.** A Dell on an LA-L246P board, no backlight. The repairer did a binary search in hardware.

First the backlight fuse on the motherboard. It is the likeliest thing to blow, and it can be checked without opening the display, where you risk killing the panel as you take it out. The agent found it in the schematic, the repairer measured it: good.

Then the system was cut in half. While the agent was still reading and searching, the repairer was already taking the display apart to try a test panel. The laptop turned out to be fine, the fault was in the panel. On the panel's own narrow circuit board a capacitor was cracked and shorted.

The capacitor came off, a new fuse went in. Still dark. An HP EliteBook 840 G3 stood in for a panel tester.

The repairer did not believe the agent would be of any use here: "I thought that fixing the panel would be close to impossible, because there are usually no schematics for panel boards anywhere, and there are billions of revisions with different boards." The confidence that it could help where there is neither a schematic nor a board file was, in the repairer's words, "very low".

And indeed we found no schematic, and no datasheet for the driver chip, a Raydium RM23011. What we had was the lettering on the board and the way such circuits are usually built: input, fuse, inductor, diode, output capacitors, LED strip.

![The backlight circuit on the panel's own board, with the parts labelled](images/panel_backlight_en.webp)

*The photo was taken after the cracked capacitor had been removed. Two places are empty, and we did not write down which one it came from. The fuse in the photo is already the new one.*

Then one reading at a time:

- **Output to ground:** no short there any more.
- **Output with the panel on:** 0 volts. Even with a dead driver the input voltage should get there by itself, through the inductor and the diode. So the chip is not the first suspect. Either something on the way is broken, or the input voltage never arrives.
- **Power off, from the fuse to the output:** open.
- **From the fuse to the diode:** megaohms, and the fuse is good.
- **Across the inductor:** megaohms. There it is.

Before the new inductor went in, one more check: the driver's switch pin to ground. A short there could have burnt the new part as well. No short.

The repairer about the inductor: "On my own I would hardly have fixed it. I found the capacitor and the fuse on the panel, but I would never have thought of the inductor: from the outside it looks perfectly intact."

The agent, by the way, had seen a crack: in the photo there is a slanting line across the inductor. The repairer has a good, working one with exactly the same line, and it looks more like a glint of light. The part is tiny, and the agent was looking at close-ups taken at 2x or 5x zoom, where a glint easily passes for a crack. So the inductor was found by the reading, and the "crack" was the agent's imagination.

An inductor from a donor, a panel of a different revision, and the backlight came on. Then two capacitors were soldered in with hot tweezers, right next to a ribbon that is glued to the glass. Now there are three.

![Hot tweezers soldering capacitors next to the ribbon of the panel, laptop keys behind them for scale](images/panel_hot_tweezers.webp)

*The same place at its real scale. The red frame is roughly what the close-up above shows: the whole backlight circuit is hardly bigger than one key.*

"The panel is ok, everything works." It was checked in the Dell too. **It works.**

What we do not know: the values of the inductor and the capacitors, and how warm the inductor gets in long use. That the short killed the inductor is our guess, nobody proved it.

---

## Firmware and keyboards

<a id="case-bukvy-en"></a><!-- bukvy: this repair is in IronOS. Changed the facts here? Check js/wow/fix-bukvy.js there -->

### ASUS X409JA in the wrong chassis: press R, get G

▶ *[Do this repair yourself](https://rom1ko315.github.io/zhelezo-os/en/#fix=bukvy) on the Repair Bench of IronOS, in the browser. The readings are ours, the client is made up.*

**26 December.** The same board that had just been revived. It sits in the chassis of a fifteen-inch model with that model's keyboard. The connector fits, the letters do not.

A keyboard does not know its letters: it reports "column six, row six", and the letter comes from a table in the firmware of the embedded controller. We found the table, 128 bytes. Before any flashing we wrote down what should come out: R gives G, five gives T, four gives Y, eight gives W, nine gives U. The repairer pressed the keys. Five out of five.

The table was replaced in a copy of the dump. **The keyboard works.** The whole story, including how we try to keep Windows from bringing the old BIOS back, is [in the neighbouring repository](https://github.com/Rom1ko315/ite-ec-emulator/blob/main/docs/REPAIR_STORY.md#en).

### ASUS X415EA: the ASUS without sound

**30–31 December.** No sound, and the keyboard types the wrong things. The chip turned out to hold firmware from a sister model, X515EAU. It has no table for this board's sound chip, and the keys are laid out differently.

The repairer was in no hurry to fix it. First this board became our first live test of a logic analyser: wires were soldered on and the talk between the embedded controller and the charger was recorded. By then the firmware was already running in an emulator, and the answer had been written down in advance. **The first 15 exchanges matched, 15 of 15.** Then [our own shooter](https://github.com/Rom1ko315/ite-ec-emulator/blob/main/progar/README.md#en) ran on that same controller. Only after that did the native firmware go back.

"Flashed it, there is sound. Keyboard ok." **It works.**

### ThinkPad L14 Gen 2: "failed to recover me region"

**October.** In the dump the region map is damaged, one region is stretched over half the chip, and the BIOS is cut short. Two images were put together, and what was flashed, as far as the repairer remembers, was a set of clean images prepared earlier. **It works.**

### ASUS X415EA in a 15-inch chassis

**26 December.** A similar story with keys and sound on another board. The causes were found in the files, but the repair was no longer needed. On this board nothing was confirmed, **closed without a solution**. A few days later the same cause was confirmed on another X415EA, the one above.

---

## Improvised, in a good way

### Dell XPS 15 9575: fans from an HP

**29–30 December.** The repairer's own laptop. Instead of the original fans, two from an office HP.

![The original Dell plug and the HP plug with their wires labelled](images/xps15_wires_en.webp)

*The HP colours were worked out from a related model's schematic and not measured separately.*

Dell has one connector for both fans, HP has one for each, and the wires come in a different order. The agent matched them by schematics and photos: which wires carry +5 V, ground, PWM and tach. The repairer spliced them into the original harness under heat-shrink.

![HP fans in the original place in a Dell XPS 15](images/xps15_hp_fans.webp)

Under load: "seems even better than it was from the factory". That is an impression, not a measurement, but it is the repairer's own laptop, and it is in use.

The agent distinguished itself here: it saw parts in the photo that are not in the schematic and announced that this was a different laptop. The parts belonged to the small board next door.

### Dell Vostro 3568: a disk on wires

**November.** There is no cable, so the disk is soldered on with wires. Everything is connected correctly, and there is no disk.

SATA signal wires work in pairs. The insulated wires were twisted in pairs, the transmit pair separately from the receive pair, and the disk appeared. **It works.**

---

## Not finished yet

<a id="case-mokro-en"></a><!-- mokro: this repair is in IronOS. Changed the facts here? Check js/wow/fix-mokro.js there -->

### ThinkPad T14s Gen 2: after a spill

▶ *[Do this repair yourself](https://rom1ko315.github.io/zhelezo-os/en/#fix=mokro) on the Repair Bench of IronOS, in the browser. The readings are ours, the client is made up.*

It does not switch on and does not get up to 20 volts over Type-C. White and green corrosion in five places. The board went into alcohol, and the order of measurements is ready: first everything without power, and only when the board is clean, dry and free of shorts, 5 volts through the Type-C port with a current limit.

### Acer Extensa EX215-53G: a smelly story

The case had been flooded with something sticky, thick and stinking. Water and alcohol did nothing; stove cleaner got through on the second try, and not completely. That was the plastic case; do not copy it on a board. The board does not seem to care: the muck does not conduct. It is waiting for a power socket on wires from an old Chromebook: "this connector is more reliable".

### Lenovo on an NM-C821 board: switching off soldered memory

Memory soldered to a board can sometimes be switched off in the firmware, leaving the plug-in module. It does not save you from a short inside the chips themselves: they still get power. The firmware turned out to contain a factory variant "module only", so that is what we put in. On 30 December it started "without artefacts". How much memory it sees and whether it passes a test, we have not looked yet.

### ASUS X515EA: the wrong file

**25 December.** A full image from a forum was written to the chip. The file turned out to be from an X409JA: another processor generation, another layout of the chip. The laptop stopped switching on. It seems to have been revived later: "I think we did fix it". The check was not written down, so the record is not closed.

---

<a id="ru"></a>

# 🇷🇺 Ремонты

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Двадцать одна запись: две платы XPS 13 посчитаны отдельно, четыре платы HP — одна запись. Пятнадцать решены, четыре в работе, две закрыты без решения. «Работает» везде означает, что так сказал мастер, проверив сам ноутбук. Чисел после ремонта часто нет: заработало — и слава богу, руки уже на следующей плате. Мы записываем и это.

Шесть самых ранних случаев были до того, как появилась общая папка. Большая часть из них восстановлена по кратким сводкам старых чатов, поэтому подробностей мало.

**На странице:** [питание](#не-включается) · [Type-C](#type-c) · [залитые и ломаные](#залитые-и-ломаные) · [экраны](#экраны) · [прошивки](#прошивки-и-клавиатуры) · [колхоз](#колхоз-в-хорошем-смысле) · [в работе](#ещё-не-закончено)

---

## Не включается

<a id="case-vhod"></a><!-- vhod: this repair is in IronOS. Changed the facts here? Check js/wow/fix-vhod.js there -->

### ASUS X409JA: 3,2 вольта вместо девятнадцати

▶ *[Пройти этот ремонт самому](https://rom1ko315.github.io/zhelezo-os/#fix=vhod) на Верстаке ЖелезоOS, в браузере. Замеры наши, клиент выдуман.*

**26 декабря.** На разъёме 19 вольт, на плате 3,2. Замыкания нет.

Число 3,2 не случайное: столько даёт линии маленькая схема защиты, пока входные ключи закрыты. Значит, ключи не открываются. Зарядник, который их открывает, запитан и блок видит. На его управляющем выводе должно быть около 25 вольт, а там те же 3,2, что и на шине.

На столе лежала живая плата похожей модели. Там 25. Эта пара чисел, «там 25, здесь 3,2», сказала больше любой таблицы.

Пробит один из двух входных транзисторов. Замена — с донора. **Работает.** Какой из двух, мы не записали, и теперь уже не узнаем.

<a id="case-chet"></a><!-- chet: this repair is in IronOS. Changed the facts here? Check js/wow/fix-chet.js there -->

### HP 15-ay: одна больная из четырёх

▶ *[Пройти этот ремонт самому](https://rom1ko315.github.io/zhelezo-os/#fix=chet) на Верстаке ЖелезоOS, в браузере. Замеры наши, клиент выдуман.*

**Ноябрь.** Четыре платы, все «не включаются». Вентилятор дёрнется и встанет.

На одной сначала грешили на дежурное питание, потом на прошивку мультиконтроллера. Оказалось, он просто сидел в сбросе. Мастер прижал вывод 20, и плата стартовала: непропай. Как его закрепили, никто не записал. Остальные три оказались **здоровыми**. Их не запускал родной блок HP на 330 ватт, а с подходящим включились все.

Прежде чем лечить плату, проверьте блок.

### Acer Aspire A515-57: целый на вид

**26 декабря.** Не включался. Мастер прошил BIOS, и ноутбук ожил. Агент тут ни при чём, он только потом сравнивал файлы.

Но случай поучительный: испорченный дамп проходил все наши проверки строения. Области на месте, тома целые, версии читаются. А ноутбук с ним не включается. С тех пор агенту запрещено говорить «файл хороший» по одному виду.

### Acer на плате Quanta Z8E: дело в разъёме

**26–28 декабря.** «Дело в разъёме самом было». Родного не нашлось, поставлен похожий, а плата под него подпилена.

Есть ловушка, которую легко не заметить. По схеме у родного разъёма третий контакт должен сидеть на земле, когда штекер вставлен. У похожего его может не быть. Тогда 19 вольт есть, а плата их не пустит.

После пилы, до пайки и без питания: убрать опилки и прозвонить плюс на землю. Пила может замкнуть слои платы.

«Нашёл, все ок, этот ремонт можно закрывать».

---

## Type-C

### ThinkBook 14 G4

Две пробитые микросхемы, двойник, врущая платка и пайка на пятидесяти шариках. Отдельный рассказ: **[Четыре часа с ThinkBook](THINKBOOK.md#ru)**.

### ASUS ExpertBook B1400: вечный один процент

**Декабрь.** Обновление прошивки Type-C останавливалось на 1 %. Прошили BIOS программатором, заведомо рабочим файлом. То же самое.

Виноват сам контроллер, ANX7447. Судя по нашим записям, его прошивка лежит внутри чипа, а не в общей флешке, поэтому перешивка BIOS тут и не лечит. Поставили с донора. **Работает.**

### HP Elite Dragonfly Chromebook: разъём ступенькой

**Декабрь.** Сломаны оба Type-C, один сгорел вместе с дорожкой. Разъёмы необычные, ступенчатые, отдельно мы их не нашли.

Мастер примерял с того, что есть. От ThinkPad не подошли. Подошли от какого-то ThinkBook 14, ITL или ARE. Точнее не скажешь: донор был без нижней крышки, наклейки нет. **Работает.**

---

## Залитые и ломаные

### Dell XPS 13 7390: плата, которую списали первой, ожила второй

**28–29 декабря.** Две одинаковые платы. Первая пришла в ремонт. Вторая лежала донором: сильно залита, мелочь с неё уже выпаивали, разъём SSD вырван вместе с дорожками.

**Первая.** От Type-C не брала ничего. 20 вольт до зарядника доходят, а себе на питание он делает 2,8 вольта вместо пяти. На донорской плате в той же точке ровно пять. Перепаяли микросхему и два конденсатора, дежурные питания появились. И всё. Дальше плата не пошла. Причину мы не нашли. Мастер думает на процессор, доказательства нет. Плата стала донором.

**Вторая.** Мастер её отмыл и пропаял. Дальше пошла охота за недостающим:

- **Два резистора сгнили.** Площадки есть, деталей нет, чертежа от этой модели тоже нет. Агент сравнил схему с чертежом родственной платы и получил два варианта. Мастер к тому времени уже поставил новые и измерил их: 47 и 100 кОм. Подошло только к одному. Эта пара включает питание, без которого запуск до картинки не доходит. Возможно, поэтому плата и перезапускалась по кругу. Отмывка и пропайка были тогда же, так что разделить их нельзя.
- **Подсветки нет,** потому что нет самой микросхемы, которая её питает. Скорее всего, мастер сам её когда-то и снял. Переставили с первой платы.
- **Разъём SSD.** Агент подписал на фото все контакты: какие обязательны, какие дают только скорость, какие можно не делать вообще.

![Контакты разъёма M.2, подписанные прямо на фото платы](images/xps13_m2_contacts.webp)

*Серым отмечено то, что решили не восстанавливать на этой плате. Контакт 69 на землю замыкать нельзя: плата примет диск за SATA. Для масштаба: между соседними контактами полмиллиметра, а сама карта, которая сюда вставляется, шириной 22 мм.*

- **Последняя загадка.** Диск SATA плата видит, NVMe нет. Контакты звонятся. Помогла перемычка на контакт тактовой частоты. Похоже, дорожка треснула не до конца: мультиметр её «видит», а сигнал не проходит. Строго говоря, доказано только, что помогла перемычка.

Бывший донор **работает**, включая Type-C. Мастер назвал результат фантастическим. Больше всего помогли чертёж чужой, но похожей платы и точки на фото.

<a id="case-otv"></a><!-- otv: this repair is in IronOS. Changed the facts here? Check js/wow/fix-otv.js there -->

### ThinkBook 15 G4: отвёртка

▶ *[Пройти этот ремонт самому](https://rom1ko315.github.io/zhelezo-os/#fix=otv) на Верстаке ЖелезоOS, в браузере. Замеры наши, клиент выдуман.*

**29 декабря.** (Модель взята из каталога по коду платы.) По плате прошлись отвёрткой. Глубокие царапины до меди, разъём SSD вырван вместе со стойкой, рядом перебита силовая дорожка. Разъём Wi-Fi сломан, возле него пустые места: микросхема питания и конденсаторы сбиты.

Здесь нет одной сгоревшей детали. Сначала надо понять, **чего вообще не хватает**: от деталей остались голые площадки. Агент назвал их по фото, схеме и чертежу. Мастер снял такие же с донора, восстановил дорожку и площадку под микроскопом.

«Запаялся и восстановил дорогу и площадку, разъёмы вайфай и м2 замерил, цнви работает». Потом Wi-Fi увидел сети. **Работает.**

Про вырванный разъём SSD и силовую дорожку мастер обмолвился на следующий день: починил молча, дело обычное. Выломанные M.2 приходят почти постоянно.

---

## Экраны

<a id="case-panel"></a><!-- panel: this repair is in IronOS. Changed the facts here? Check js/wow/fix-panel.js there -->

### Матрица BOE от Dell: дроссель, идеальный на вид

▶ *[Пройти этот ремонт самому](https://rom1ko315.github.io/zhelezo-os/#fix=panel) на Верстаке ЖелезоOS, в браузере. Замеры наши, клиент выдуман.*

**1 января.** Dell на плате LA-L246P, нет подсветки. Мастер устроил хардварный бинарный поиск.

Сначала предохранитель подсветки на материнской плате. Сгорает он чаще всего, а проверить его можно, не разбирая дисплей: при снятии матрицу недолго и убить. Агент нашёл его по схеме, мастер замерил: целый.

Потом система поделена пополам. Пока агент думал и искал, мастер уже разбирал дисплейный модуль, чтобы подкинуть тестовую матрицу. Ноутбук ни при чём, дело в матрице. На её собственной узкой плате треснул конденсатор, и он был в замыкании.

Конденсатор снят, предохранитель поставлен новый. Темно. Тестером матриц служил HP EliteBook 840 G3.

Мастер не верил, что агент тут чем-то поможет: «Я вообще думал, что починить матрицу будет около невозможным, потому что схем на платы матриц обычно нигде нет и там миллиарды ревизий, где разные платы». Уверенность, что он сможет помочь там, где нет ни схемы, ни чертежа платы, была, по словам мастера, «очень низкая».

Схему мы и правда не нашли. Даташита на драйвер, Raydium RM23011, тоже. Были только надписи на плате и то, как такие цепи обычно устроены: вход, предохранитель, дроссель, диод, выходные конденсаторы, линейка светодиодов.

![Цепь подсветки на плате самой матрицы, детали подписаны](images/panel_backlight.webp)

*Снято, когда треснутый конденсатор уже убрали. Пустых мест два, и на каком из них он стоял, мы не записали. Предохранитель на фото уже новый.*

Дальше по одному замеру:

- **Выход на землю:** замыкания там больше нет.
- **Выход при включённой матрице:** 0 вольт. Даже с мёртвым драйвером входное напряжение пришло бы туда само, через дроссель и диод. Значит, первым подозревать надо не микросхему. Либо что-то оборвано по дороге, либо входное напряжение вообще не приходит.
- **Без питания, от предохранителя до выхода:** обрыв.
- **От предохранителя до диода:** мегаомы, а сам предохранитель целый.
- **На самом дросселе:** мегаомы. Вот он.

Перед новым дросселем — ещё одна проверка: вывод ключа драйвера на землю. Замыкание там могло сжечь и новую деталь. Замыкания нет.

Мастер о дросселе: «Сам я бы её вряд ли починил: конденсатор нашёл и предохранитель на матрице нашёл, а на дроссель никогда бы не подумал: внешне он выглядит идеально целым».

Агент, кстати, разглядел на нём трещину: на фото через дроссель идёт косая линия. У мастера есть целый и рабочий, и на нём точно такая же линия, скорее отблеск света. Деталь крошечная, а агент смотрел на снимки вблизи, с зумом ×2 или ×5: там отблеск легко принять за трещину. Так что дроссель нашёл замер, а «трещину» агент придумал.

Дроссель с донора, матрицы другой ревизии, — и подсветка появилась. Потом термопинцетом запаяны два конденсатора, рядом со шлейфом, который приклеен к стеклу. Теперь их три.

![Термопинцет запаивает конденсаторы рядом со шлейфом матрицы, за ними клавиши ноутбука для масштаба](images/panel_hot_tweezers.webp)

*То же место в реальном масштабе. Красная рамка — примерно то, что на снимке вблизи выше: вся цепь подсветки чуть больше одной клавиши.*

«Матрица ок, все работает». Проверена и в самом Dell. **Работает.**

Чего мы не знаем: номиналов дросселя и конденсаторов, и как дроссель греется при долгой работе. Что дроссель сожгло именно замыкание — наша догадка, никто этого не доказал.

---

## Прошивки и клавиатуры

<a id="case-bukvy"></a><!-- bukvy: this repair is in IronOS. Changed the facts here? Check js/wow/fix-bukvy.js there -->

### ASUS X409JA в чужом корпусе: нажимаешь R, печатает G

▶ *[Пройти этот ремонт самому](https://rom1ko315.github.io/zhelezo-os/#fix=bukvy) на Верстаке ЖелезоOS, в браузере. Замеры наши, клиент выдуман.*

**26 декабря.** Та же плата, которую только что оживили. Стоит в корпусе от пятнадцатидюймовой модели, и клавиатура оттуда же. Разъём подошёл, буквы нет.

Сама клавиатура букв не знает: она сообщает «столбец шесть, строка шесть», а буква берётся из таблицы в прошивке мультиконтроллера. Нашли таблицу, 128 байт. До всякой прошивки записали, что должно получиться: R даст G, пять даст T, четыре даст Y, восемь даст W, девять даст U. Мастер нажал. Пять из пяти.

Заменили таблицу в копии дампа. **Клавиатура работает.** Вся история, вместе с тем, как мы стараемся не дать Windows вернуть старый BIOS, — [в соседнем репозитории](https://github.com/Rom1ko315/ite-ec-emulator/blob/main/docs/REPAIR_STORY.md#ru).

### ASUS X415EA: асус без звука

**30–31 декабря.** Звука нет, клавиатура печатает не то. В чипе оказалась прошивка от соседней модели, X515EAU. В ней нет таблицы для звуковой микросхемы этой платы, и клавиши расставлены иначе.

Мастер не торопился чинить. Сначала на этой плате впервые попробовали логический анализатор: припаяли провода и записали, как мультиконтроллер разговаривает с зарядником. Прошивка к тому времени уже работала в эмуляторе, и ответ был записан заранее. **Совпали первые 15 обращений из 15.** Потом на том же мультиконтроллере запустили [свой шутер](https://github.com/Rom1ko315/ite-ec-emulator/blob/main/progar/README.md#ru). И только потом вернули родную прошивку.

«Прошил, звук есть. Клава ок». **Работает.**

### ThinkPad L14 Gen 2: «failed to recover me region»

**Октябрь.** В дампе испорчена карта областей, одна растянута на полчипа, BIOS обрезан. Собирали два образа, а прошит, насколько помнит мастер, готовый чистый комплект. **Работает.**

### ASUS X415EA в корпусе 15 дюймов

**26 декабря.** Похожая история с клавишами и звуком на другой плате. Причины нашли по файлам, но ремонт не понадобился. На этой плате ничего не подтверждено, **закрыт без решения**. Через несколько дней та же причина подтвердилась на другой X415EA, о ней выше.

---

## Колхоз в хорошем смысле

### Dell XPS 15 9575: вентиляторы от HP

**29–30 декабря.** Личный ноутбук мастера. Вместо родных — два вентилятора от офисного HP.

![Родная фишка Dell и фишка HP с подписанными проводами](images/xps15_wires.webp)

*Цвета проводов HP выведены по схеме соседней модели, отдельно их не прозванивали.*

У Dell один разъём на оба вентилятора, у HP по разъёму на каждый, и порядок проводов другой. Агент сопоставил их по схемам и фотографиям: где плюс, где земля, где управление, где обороты. Мастер срастил с родным жгутом в термоусадке.

![Вентиляторы HP на родном месте в Dell XPS 15](images/xps15_hp_fans.webp)

Погонял под нагрузкой: «как будто даже лучше, чем с завода было». Это впечатление, а не замер, но ноутбук его собственный, и он им пользуется.

Агент здесь отличился: увидел на фото детали, которых нет в схеме, и заявил, что ноутбук не тот. Детали были с соседней маленькой платы.

### Dell Vostro 3568: диск на проводах

**Ноябрь.** Шлейфа нет, диск подпаян проводами. Всё соединено правильно, диска нет.

Сигнальные провода SATA работают парами. Изолированные провода свили попарно, приём отдельно, передачу отдельно, и диск появился. **Работает.**

---

## Ещё не закончено

<a id="case-mokro"></a><!-- mokro: this repair is in IronOS. Changed the facts here? Check js/wow/fix-mokro.js there -->

### ThinkPad T14s Gen 2: после залития

▶ *[Пройти этот ремонт самому](https://rom1ko315.github.io/zhelezo-os/#fix=mokro) на Верстаке ЖелезоOS, в браузере. Замеры наши, клиент выдуман.*

Не включается, 20 вольт по Type-C не поднимает. Белый и зелёный налёт в пяти местах. Плату замочили в спирте, порядок замеров подготовлен: сначала всё без питания, и только когда плата чистая, сухая и без замыканий — 5 вольт через Type-C с ограничением тока.

### Acer Extensa EX215-53G: вонючая история

Корпус был залит чем-то липким, густым и вонючим. Вода и спирт не взяли, химия для плит взяла со второго раза, и то не до конца. Это про пластик корпуса, на плате так не делать. Плате, кажется, всё равно: ток эта дрянь не проводит. Ждёт разъём питания на проводах от старого хромбука: «этот разъём надёжнее».

### Lenovo на плате NM-C821: отключить распаянную память

Распаянную память иногда можно выключить в прошивке и работать на планке. От замыкания в самих чипах это не спасает: питание на них остаётся. В прошивке нашёлся заводской вариант «только планка», его и подставили. 30 декабря стартовала «без артов». Сколько памяти видно и проходит ли тест, ещё не смотрели.

### ASUS X515EA: чужой файл

**25 декабря.** В чип записали полный образ с форума. Файл оказался от X409JA: другое поколение процессора, другая разбивка чипа. Ноутбук перестал включаться. Кажется, его потом оживили: «вроде починили же». Проверка не записана, поэтому запись не закрыта.
