<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Complaint and first point

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

Which question to begin with and where to put the probe first. A point is named by its purpose: take the part and the pin from the board file of **your own** board every time.

**How far to trust this.** Lines marked ✔ worked on at least one of our boards. The rest is an order put together from documents and experience, not yet confirmed by a live repair.

| Complaint | Ask first | First point |
|---|---|---|
| ✔ does not switch on, round socket (Type-C: the line "Type-C" below) | what has been measured already | no adapter, no battery: the main power line to ground, is there a short? If there is, do not connect the adapter. If not, 19 V before and after the input transistors |
| ✔ 3 V and a bit instead of 19 on the line | — | the control pin of the input transistors, compared with a working board: on boards with N-channel transistors it is well above 19 when they are on |
| 19 V is there, does not start | what changes when the button is pressed: current, lights, fan | `SLP_S3#` five seconds after the button. Still low: go up, towards `RSMRST#`. High: go down, towards `PLTRST#`. Take the levels from your schematic |
| ✔ Type-C: no 20 V, or works on one side only | does turning the plug over change anything; **does it start from the battery** (only if it was not flooded, and after the main line has been checked for a short) | look into the socket; without adapter and battery: VBUS to ground, CC1 and CC2 to ground, the two should be alike |
| a voltage is missing at an inductor | are the neighbouring supplies there | without power: input ↔ inductor. A dead short here makes the high-side MOSFET the suspect, do not apply power. Then the output to ground; on a processor supply a few ohms can be normal |
| no picture, backlight is on | what an external monitor shows | the external one is silent too: look at whether the board starts at all, not at the screen |
| ✔ no backlight | can you see the picture with a flashlight | is the chip that feeds it in place; the backlight fuse, end to end, in ohms, without adapter and battery. If it is good, check the panel too: it may have a fuse of its own |
| goes out at some angle of the lid | the same on an external monitor? | no probe needed: a flashlight at the moment it goes out |
| ✔ the keyboard types the wrong things | has the keyboard, the chassis or the BIOS been changed | no probe needed: which model the firmware is for, and which one the keyboard is from |
| ✔ no sound after flashing | whose file was flashed | the same |
| ✔ SATA is seen, NVMe is not | has the connector been replaced | the clock contacts 53 and 55, then 50, 52 and 69. A working SATA disk means that power, ground and lane 0 are fine. "Has continuity" does not mean "intact" |
| ✔ a disk on wires is not seen | are the pairs twisted | — |
| does not charge the battery | does the system see it, is the adapter the right one | the voltage next to the battery connector |
| the battery lay at zero for a year | is it swollen | do not charge it and do not try to revive it, swollen or not: take it out and hand it in for recycling. Check the laptop from the adapter without the battery, then with a good one |
| switches itself off | after seconds or minutes, was it flooded | seconds: first look for a short on the lines that come up at start; minutes: first look at the heat |
| **flooded** | with what, where, was it switched on afterwards | **do not switch on.** Remove the adapter, the battery and the coin cell. Inspect, wash, dry, check for shorts |
| ✔ does not accept the adapter | is it the right one, how many watts | an adapter meant for this model: same voltage, plug and polarity, enough watts. Of our four "dead" boards three turned out to be alive |

Two things are cheaper than any measurement, and we kept forgetting them: **start it from the battery** and **try another adapter**. The first one only if the board was not flooded and the main power line is not shorted: a battery does not limit its current.

---

<a id="ru"></a>

# 🇷🇺 Жалоба и первая точка

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

С какого вопроса начинать и куда ставить щуп первым. Точка названа по назначению: деталь и вывод каждый раз берутся из чертежа **своей** платы.

**Насколько верить.** Отмеченное ✔ сработало хотя бы на одной нашей плате. Остальное — порядок, собранный из документов и опыта, живым ремонтом ещё не подтверждённый.

| Жалоба | Сначала спросить | Первая точка |
|---|---|---|
| ✔ не включается, круглый разъём (Type-C — строка «Type-C» ниже) | что уже мерили | без блока и батареи: силовая шина на землю, нет ли замыкания. Есть — блок не подключать. Нет — 19 В до входных ключей и после них |
| ✔ 3 В с мелочью вместо 19 на шине | — | управляющий вывод входных ключей, сравнить с исправной платой: у плат с N-канальными ключами при открытых ключах там заметно больше 19 |
| 19 В есть, не стартует | что меняется от кнопки: ток, огоньки, вентилятор | `SLP_S3#` через пять секунд после кнопки. Остался низким — идти вверх, к `RSMRST#`. Поднялся — вниз, к `PLTRST#`. Уровни взять из своей схемы |
| ✔ Type-C: нет 20 В или работает одной стороной | меняется ли от переворота вилки; **стартует ли от батареи** (только если не залита и силовая шина проверена на замыкание) | осмотр гнезда; без блока и батареи: VBUS на землю, CC1 и CC2 на землю, они должны быть похожи |
| нет напряжения на дросселе | есть ли соседние питания | без питания: вход ↔ дроссель. Накоротко — подозревать верхний ключ, питание не подавать. Потом выход на землю; у питаний процессора единицы ом бывают нормой |
| нет картинки, подсветка есть | что на внешнем мониторе | внешний тоже молчит — смотреть, стартует ли плата вообще, а не экран |
| ✔ нет подсветки | видна ли картинка с фонариком | на месте ли микросхема, которая её питает; предохранитель подсветки, с конца на конец, в омах, без блока и батареи. Если он целый, проверить и матрицу: на ней бывает свой предохранитель |
| гаснет от угла крышки | то же ли на внешнем мониторе | щуп не нужен: фонарик в момент, когда погасло |
| ✔ клавиатура печатает не то | меняли ли клавиатуру, корпус, BIOS | щуп не нужен: для какой модели прошивка и от какой клавиатура |
| ✔ нет звука после прошивки | чей файл шили | то же самое |
| ✔ SATA видно, NVMe нет | меняли ли разъём | контакты частоты 53 и 55, потом 50, 52 и 69. Раз SATA работает, питание, земля и линия 0 в порядке. «Звонится» ещё не значит «цело» |
| ✔ диск на проводах не виден | скручены ли пары | — |
| не заряжает батарею | видит ли её система, родной ли блок | напряжение рядом с разъёмом батареи |
| батарея год лежала на нуле | не вздута ли | не заряжать и не оживлять, вздута она или нет: вынуть и сдать на утилизацию. Ноутбук проверить от блока без батареи, потом с исправной |
| выключается сам | через секунды или минуты, не залит ли | секунды — сначала искать замыкание на линиях, которые включаются при старте; минуты — сначала смотреть нагрев |
| **залит** | чем, куда, включали ли после | **не включать.** Снять блок, батарею и батарейку. Осмотр, мойка, сушка, прозвонка |
| ✔ не принимает блок | тот ли блок, сколько ватт | блок, который положен этой модели: то же напряжение, разъём и полярность, мощности хватает. Из четырёх «мёртвых» плат три оказались живыми |

Две вещи, которые дешевле любого замера и которые мы забывали: **запустить от батареи** и **взять другой блок**. Первое — только если плату не заливали и на силовой шине нет замыкания: батарея ток не ограничивает.
