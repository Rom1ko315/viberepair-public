<!-- Language: English first, Русский ниже -->
<a id="en"></a>

<a id="case-typec-en"></a><!-- typec: this repair is in IronOS. Changed the facts here? Check js/wow/fix-typec.js there -->

# Four hours with a ThinkBook

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

**Lenovo ThinkBook 14 G4, board LA-L931P. 29 December 2026, from 18:26 to 22:31.** The most tangled of our Type-C repairs: two faults on one connector, a chip with a twin, a measuring board that lied, and an agent that waved away the right answer twice.

The times come from the log of the conversation, the numbers from the repair record.

▶ *[Do this repair yourself](https://rom1ko315.github.io/zhelezo-os/en/#fix=typec) on the Repair Bench of IronOS, in the browser. The readings are ours, the client is made up.*

## What came in

It starts, runs for a few seconds and goes out, no picture. The meter in the Type-C socket restarts over and over. One of the two sockets was broken, and the repairer had already replaced it. The BIOS chip is off the board, there are two reads of it.

## How it went

### 18:26. The agent does what it is good at

It compared the reads and unpacked the BIOS: the two reads match and the code unpacks without errors. Useful, but beside the point. A port had been broken, the meter was behaving oddly, and the agent dived into the firmware.

### 18:35. Seven measurements in eleven minutes

All the main supplies to ground, without power. No obvious short, the processor's supplies included. Also useful. And again it does not answer the main question: is it the input or the board itself?

### 18:46. "Just in case"

The repairer decided to flash the BIOS from an identical board. The agent advised against it but put the file together: someone else's BIOS with this laptop's own data. Flashed. Nothing changed. At least the firmware was now a much less convincing suspect.

### 19:00. The turn

**The repairer connected the battery, and a picture appeared.**

That was it. The processor, the memory, the BIOS and the supplies are alive, look at the Type-C input. The most useful test of the evening. The agent should have suggested it, at the very beginning.

### 19:11. Two faults on one connector

Type-C has two lines called CC, over which the laptop agrees on a voltage with the adapter. They should look the same.

| Line | To ground |
|---|---|
| CC1 | **74 ohms** |
| CC2 | megohms |
| port supply | **9 ohms** |

We removed a protection diode: no change. Removed the protection chip, as we thought, U16: no change. Removed the connector itself: no change. The agent wrote: "the board itself is to blame".

### 19:38. It gets hot, so now it is a suspect

On the supply line there were still six capacitors, a switch and a chip on fifty balls. Taking them off one by one is slow and scary. We fed 3 volts into the port supply line from a bench supply with a current limit, with no adapter and no battery. U24 got warm, the Type-C controller.

Why 3 volts: into nine ohms that is about a watt, enough to feel the heat, and less than the line's own five. The current limit mattered all the same.

U24 was replaced together with its flash chip. The port supply became clean: 150 kilohms and rising. CC1 was still at 80 ohms.

![The Type-C corner of a donor board in its laptop: a coin cell and power plugs next to it, U24, U16 and U18 framed](images/thinkbook_u24_scale.webp)

*Where it is and how small it is. That laptop has gone back since, so this is a donor board, an LA-K051P, with the same circuit. For scale: the round black thing at the bottom left is a CR2032 coin cell, 20 mm across, and the opening of each USB-C socket on the left edge is a little over 8 mm wide.*

![U24 close up, with the fuses of the two ports above it](images/thinkbook_u24.webp)

*What is in the red frame. U24 has fifty balls underneath. At the left edge, on the same level, is U20: 3.0 by 3.0 mm according to its datasheet, and U24 is almost the same size.*

### 20:02. The wrong chip

**The repairer found out that the chip removed earlier was not U16 but U18.** The same package, three by three millimetres, on the same side, placed almost like a mirror image. The difference: twenty pins against sixteen.

![U16 and U18 side by side: five pins on each side against four](images/thinkbook_u16_u18.webp)

*The twins, again on the donor board. Count the pins on one side: five on U16, four on U18.*

By then the agent had already declared U16 innocent and was looking for a short inside the board. One continuity check would have been enough: does the point connect to the pad the part was taken from?

The real U16 came off. Megohms on CC1.

### 20:06. The green board lies

![A green measuring board plugged into the laptop's connector](images/thinkbook_green_board.webp)

To avoid poking a probe into a live socket, the repairer has a small pass-through board with labelled holes. New, never checked before. According to its labels, CC1 did not reach the connector. The agent advised resoldering, and the repairer resoldered both connectors completely. Then, according to the same labels, CC1 "connected" to the supply, and the agent solemnly announced the cause.

**At 20:43 the repairer showed the same thing on a healthy laptop.**

![The green board in a healthy laptop, with the repairer's hand and two probes next to it](images/thinkbook_green_board_hand.webp)

*The same kind of check on the healthy one. The hand and the probes show how small that green board is.*

The labels on the little board are shifted by one hole. Later we traced it along the copper. The connectors had been resoldered for nothing.

Somewhere around here the repairer wrote that it was no longer clear what to measure and where. The agent had been sending three points at once. After that we went back to one.

### 21:03. The same question again

The agent asked once more how the port behaved. The right way was to write it down once, as a table: two ports, two sides of the plug, volts.

### 21:44. An answer we had already heard

The port worked in three positions of the plug out of four. The repairer asked how to check the soldering of U24, having suspected it before anyone else. The agent had already pushed this theory aside twice: first because both lines gave the same 0.6 volts in diode mode, so the soldering seemed fine, then because with the battery there were five volts on every side. Both conclusions were hasty.

The repairer took a chip from a second donor, made the balls with a soldering iron and soldered it again.

**20 volts in all four positions.**

### 22:23. Closed

It charges, USB works. Eight more minutes went into the record.

## Who solved this repair

| Move | Whose |
|---|---|
| start it from the battery | the repairer |
| compare CC1 with CC2 | the agent |
| find the culprit by heat | the agent |
| notice that the wrong chip had been removed | the repairer |
| test the little board on a healthy laptop | the repairer |
| suspect the soldering and get it right | the repairer |

## If we started over

1. If nothing was flooded and the main line is not shorted, start it from the battery.
2. Write a table: two ports, two sides, volts.
3. Without power: on each port, the supply and both CC lines to ground.
4. If the **5-volt supply line of the port** is shorted: no adapter, no battery, feed in less than its working voltage with a current limit and look for what gets warm. Never do this to the CC lines or the processor's supplies.
5. Removed a part: check that it was the right one.
6. A port does not work on every side after a BGA was replaced: suspect your own soldering first.

## What we do not know

What killed the two chips. The broken connector suggests itself, but nothing proves it. Why the earlier donor chips did not work properly we cannot say for sure either. The repairer says they were burnt while being soldered; no measurement confirmed it. We only see that the last one works.

Gemini rated the difficulty 6 out of 10, Claude 7. For someone whose main job has been laptops for only about a year, both went higher: 8 and 9.

---

<a id="ru"></a>

<a id="case-typec"></a><!-- typec: this repair is in IronOS. Changed the facts here? Check js/wow/fix-typec.js there -->

# 🇷🇺 Четыре часа с ThinkBook

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

**Lenovo ThinkBook 14 G4, плата LA-L931P. 29 декабря 2026 года, с 18:26 до 22:31.** Самый запутанный из наших ремонтов по входу Type-C: две поломки на одном разъёме, микросхема-двойник, врущая плата для замеров и агент, который два раза отмахнулся от правильного ответа.

Время взято из записи разговора, числа — из записи ремонта.

▶ *[Пройти этот ремонт самому](https://rom1ko315.github.io/zhelezo-os/#fix=typec) на Верстаке ЖелезоOS, в браузере. Замеры наши, клиент выдуман.*

## С чем пришёл

Стартует, несколько секунд работает и гаснет, картинки нет. Измеритель в гнезде Type-C перезапускается по кругу. Один из двух разъёмов был сломан, мастер его уже заменил. Флешка BIOS снята, есть два чтения.

## Как шло

### 18:26. Агент берётся за то, что умеет

Сравнил чтения, распаковал BIOS: чтения одинаковы, код распаковался без ошибок. Полезно, но к делу не относилось. Порт был сломан, измеритель вёл себя странно, а агент полез в прошивку.

### 18:35. Семь замеров за одиннадцать минут

Все основные питания на землю, без напряжения. Явного замыкания нет, в том числе на питаниях процессора. Тоже полезно. И тоже не отвечает на главный вопрос: виноват вход или сама плата?

### 18:46. «На всякий»

Мастер решил прошить BIOS от такой же платы. Агент отговаривал, но собрал файл: чужой BIOS и свои данные этого ноутбука. Прошили. Ничего не изменилось. Зато прошивка теперь куда менее подозрительна.

### 19:00. Поворот

**Мастер подключил батарею, и появилась картинка.**

Всё. Процессор, память, BIOS и питания живы, искать надо вход Type-C. Самая полезная проба вечера. Предложить её должен был агент, в самом начале.

### 19:11. Две поломки на одном разъёме

У Type-C есть две линии CC, по ним ноутбук договаривается с блоком о напряжении. Они должны быть одинаковыми.

| Линия | На землю |
|---|---|
| CC1 | **74 Ом** |
| CC2 | мегаомы |
| питание порта | **9 Ом** |

Сняли защитный диод — без изменений. Сняли микросхему защиты, как думали, U16 — без изменений. Сняли сам разъём — без изменений. Агент написал: «виновата сама плата».

### 19:38. Греется — значит, подозреваемая

На линии питания оставались шесть конденсаторов, ключ и микросхема на пятидесяти шариках. Снимать по одному долго и страшно. Подали 3 вольта на линию питания порта с лабораторного блока, с ограничением тока, без адаптера и батареи. Нагрелась U24, контроллер Type-C.

Почему 3 вольта: на девяти омах это около ватта, хватает, чтобы почувствовать нагрев, и меньше родных пяти. Ограничение тока всё равно обязательно.

Заменили U24 вместе с её флешкой. Питание порта стало чистым: 150 кОм и растёт. CC1 по-прежнему 80 Ом.

![Угол с Type-C на донорской плате в её ноутбуке: рядом батарейка-таблетка и штекеры питания, U24, U16 и U18 в рамках](images/thinkbook_u24_scale.webp)

*Где она стоит и насколько мелкая. Того ноутбука уже нет, поэтому здесь донорская плата LA-K051P, узел на ней такой же. Для масштаба: чёрный кругляш слева внизу — батарейка CR2032, 20 мм в диаметре, а окошко каждого из двух гнёзд Type-C левее — чуть больше 8 мм.*

![U24 вблизи, над ней предохранители двух портов](images/thinkbook_u24.webp)

*То, что в красной рамке. Снизу у U24 пятьдесят шариков. На той же высоте у левого края — U20, по даташиту 3,0 на 3,0 мм, и U24 почти такая же.*

### 20:02. Не та микросхема

**Мастер обнаружил, что снимал не U16, а U18.** Такой же корпус три на три миллиметра, на той же стороне, стоит почти зеркально. Отличие — двадцать выводов против шестнадцати.

![U16 и U18 рядом: по пять выводов на сторону против четырёх](images/thinkbook_u16_u18.webp)

*Те самые двойники, тоже на донорской плате. Посчитайте выводы на одной стороне: у U16 пять, у U18 четыре.*

Агент к этому времени уже объявил U16 невиновной и искал замыкание внутри платы. Хватило бы одной прозвонки: звонится ли точка с площадкой, с которой сняли деталь?

Сняли настоящую U16. На CC1 мегаомы.

### 20:06. Зелёная плата врёт

![Зелёная плата для замеров, вставленная в разъём ноутбука](images/thinkbook_green_board.webp)

Чтобы не лазить щупом в гнездо под напряжением, у мастера есть проходная платка с подписанными дырками. Новая, ещё ни разу не проверенная. По её надписям выходило, что CC1 не доходит до разъёма. Агент посоветовал пропаять, мастер перепаял разъёмы целиком. Потом по тем же надписям CC1 «зазвонилась» на питание, и агент торжественно назвал причину.

**В 20:43 мастер показал то же самое на исправном ноутбуке.**

![Зелёная плата в исправном ноутбуке, рядом рука мастера и два щупа](images/thinkbook_green_board_hand.webp)

*Та же проверка на исправном. По руке и щупам видно, какая эта платка мелкая.*

Надписи на платке сдвинуты на одну дырку. Потом мы проследили это по дорожкам. Разъёмы перепаяны зря.

Где-то здесь же мастер написал, что уже не понимает, что и где мерить. Агент к тому времени присылал по три точки сразу. После этого вернулись к одной.

### 21:03. Опять тот же вопрос

Агент в очередной раз спросил, как ведёт себя порт. Правильно было один раз записать таблицей: два порта, две стороны вилки, вольты.

### 21:44. Ответ, который уже звучал

Порт работал тремя положениями вилки из четырёх. Мастер спросил, как проверить пайку U24. Он подозревал её раньше всех. Агент эту версию уже отодвигал дважды: сначала потому, что обе линии в режиме диода дали одинаковые 0,6 вольта и пайка казалась хорошей, потом потому, что с батареей на всех сторонах было пять вольт. Оба вывода были поспешными.

Мастер взял микросхему со второго донора, накатал шарики паяльником и перепаял.

**20 вольт во всех четырёх положениях.**

### 22:23. Закрыто

Заряд идёт, USB работает. Ещё восемь минут ушло на записи.

## Кто решил этот ремонт

| Ход | Чей |
|---|---|
| запустить от батареи | мастер |
| сравнить CC1 с CC2 | агент |
| найти виновника нагревом | агент |
| заметить, что снята не та микросхема | мастер |
| проверить платку на исправном ноутбуке | мастер |
| заподозрить пайку и довести её | мастер |

## Если бы начинать сначала

1. Если плату не заливали и на силовой шине нет замыкания, запустить от батареи.
2. Записать таблицей: два порта, две стороны, вольты.
3. Без питания: у каждого порта питание и обе CC на землю.
4. Замкнута **линия питания порта, те самые 5 вольт**: без адаптера и батареи подать меньше рабочего, с ограничением тока, и искать, что греется. В линии CC и в питания процессора так не подавать никогда.
5. Снял деталь — прозвонил, та ли.
6. Порт работает не всеми сторонами после замены BGA — сначала подозревать свою пайку.

## Чего мы не знаем

Отчего пробило обе микросхемы. Связь со сломанным разъёмом напрашивается, но не доказана. Почему не заработали как надо прежние донорские микросхемы, тоже точно не скажем. По словам мастера, они сгорели при пайке, замером это не подтверждали. Видно только, что с последней заработало.

Gemini оценил сложность в 6 из 10, Claude в 7. Для того, у кого ноутбуки основная работа всего около года, оба поставили больше: 8 и 9.
