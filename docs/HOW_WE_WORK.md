<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# How a repair goes

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

This is how we work and why exactly this way. Behind almost every rule there is a case when we did it differently.

**On this page:** [why an agent](#why-a-repairer-needs-an-agent) · [who does what](#who-does-what) · [step by step](#step-by-step) · [showing a point](#showing-a-point) · [talking](#talking) · [dumps](#dumps-and-flashing) · [helpers](#helpers-and-arguers) · [memory](#memory) · [what the agent must not do](#what-the-agent-must-not-do)

## Why a repairer needs an agent

A laptop switches on like someone climbing a ladder. The adapter gives a voltage, two transistors let it onto the board, the standby supplies appear, the embedded controller wakes up, sees the button and asks the chipset, the chipset allows the next supplies, then the memory, then the processor. If one rung is broken, everything above it stays dark. From outside twenty different faults look the same: a black screen.

So the question is not "what burned out" but **"what is the board waiting for"**. To answer it you have to go through a schematic of a hundred sheets, find the right net, work out where a probe can reach it, and not mix it up with a similar board. It is boring, slow and needs attention. Exactly the thing an agent does not get tired of.

And the agent writes things down. Half a year later the same fault comes in, and nobody has to search from scratch.

## Who does what

| The repairer | The agent |
|---|---|
| sees the board in a microscope, notices a scratch or a burnt spot | sees the schematic, the board file and the photos |
| measures, solders, removes and flashes chips | says where and how to measure and what it would mean |
| decides what to fix, what to risk and when to stop | reminds the repairer what is still unchecked |
| remembers "I have met something like this" | looks up whether we have it written down |
| doubts the agent | has to check and answer with facts |

The last line is the most useful one. Nearly all the expensive mistakes were caught by the repairer, not by the agent.

## Step by step

1. **The complaint.** Model, board code, what happens, what has been measured, whether it was flooded, whether someone worked on it before us.
2. **The record is started at once,** with the status "in progress". Restoring it from memory later is hopeless, we tried.
3. **Have we seen this?** A search through our own records in plain words.
4. **The schematic and the board file.** Of this very board and this revision. A file with the right name can belong to another board: our ASUS folder contained a drawing with a graphics chip that the board does not have.
5. **One point.** From here the number decides.
6. **The culprit is confirmed without power,** and only then comes the soldering iron.
7. **After a part is removed, one continuity check** that it was the right part. Funny, until you remove its twin.
8. **It works, but that is not the end.** Voltages, heat, charging. What we did not look at goes to "Not checked".

**At a dead end.** Three theories about one spot have failed: we do not invent a fourth. We go back to the start: is it the right revision, is it the right schematic, did we understand the symptom?

**When a number is strange.** 3.2 V instead of 19 is not "a bit low". Such a number comes from somewhere, and often it can be calculated: which fault gives exactly this much? There is [a script](../tools/README.md#en) for that.

## Showing a point

This is where we made the most mistakes, so the order is detailed.

- First check the board file: does the part exist, and is that the right net on the pin?
- Highlight the pin in the program and look at a screenshot to see that the right thing is highlighted.
- Mark the point **on a photo of the real board**.
- Write: powered or not, the instrument, the mode, **both** probes, the neighbours, the expected value.

**Why both.** The repairer goes by the two together. The boardview gives the part, the pin, the neighbours and the whole path of the net, but it is rectangles with numbers. The board in your hands is turned around, covered in flux and half of its labels are missing, and the photo ties the drawing to it. If the two disagree, stop and find out why before you measure.

**Where the precision comes from.** The photo is matched to the drawing by holes and large chips. The repairer suggested checking the scale by small parts of known size next to the point as well: the error fell from 0.79 to 0.13 mm. For a part half a millimetre long that is the difference between "this one" and "the one beside it".

![A board drawing laid over a photo of a flooded board](images/t14s_corrosion.webp)

*ThinkPad T14s after a spill. The drawing is laid over the photo, so you can see which parts are under the corrosion.*

![The same corner of the board next to a laptop power plug, the spot above is in the red frame](images/t14s_scale.webp)

*The same spot at its real scale, next to an ordinary laptop power plug. Everything in the picture above fits into the red frame.*

**If there is no board file for this board,** we take a related one. Large chips usually sit in the same places, small parts are a matter of luck. On an XPS 13 the agent twice confidently named a place from another board's drawing, and twice something else was there. Now we do not describe a place in words from someone else's drawing.

## Talking

The repairer's rules for the agent:

- **One point,** not a table of outcomes half a screen long.
- **Do not ask again** what has already been said. Read the record first.
- **The repairer named the cause: write it down and close the subject.**
- **The repairer went to another window: leave them alone.** They are looking for a file or measuring. The agent reads the schematic meanwhile.
- **Check the repairer's guesses seriously,** even when the agent is sure of the opposite.

## Dumps and flashing

- Find out the voltage of the chip **before** connecting the programmer. It is usually 3.3 or 1.8 volts, and they do not forgive each other.
- Read it twice, the files must be the same.
- Leave the original alone, edit a copy.
- Write down the plan of the edit in advance, then compare: only what was planned has changed.
- Identify someone else's file first. Do not trust its name.
- The repairer writes the chip, or the agent does after a direct "yes".

A file that looks whole may still not work. A program catches only crude damage; the rest is known by whoever flashed it.

## Helpers and arguers

One chat about two XPS 13 boards grew to 734,000 tokens. A third of it was pictures, almost another third was what the agent itself wrote: messages, commands, scripts. Since then part of the reading goes to helpers.

**A helper brings back a place, not a verdict.** "Sheet 65, this resistor, this label." What is broken and where the probe goes is decided by the lead, who looks at that sheet first.

**Whoever did it does not check it.** Important things go to an agent that has not seen the reasoning, preferably a model from another company, with a request to find what is wrong. We do not tell it our opinion, or it will politely agree.

**Models agreeing with each other is not proof.** They may have learned the same mistake. Proof is a measurement.

## Memory

The agent does not remember yesterday's chat. At all. Hence the rule: **if it is not in the files, it did not happen.**

- **The journal:** one to three lines per event, newest on top. Old lines are not rewritten; if we were wrong, a new line says so.
- **The open list:** what is in progress, questions, and postponed ideas marked "do not remind".
- **History in git:** we can go back to any day.
- **Before changing how we work, a point of return.** Write down how it was, and only then try something new.

## What the agent must not do

- Touch the original dumps or delete the repairer's files.
- Apply power or flash "by default".
- Replace a part because of one case from somewhere else.
- Name a part number, a pin or a normal value from memory.
- Write "done" before the repairer says that the laptop works.

Some of these bans are not only in the rules but also in a script that stops the command. It is insurance against a slip, not a wall.

---

<a id="ru"></a>

# 🇷🇺 Как идёт ремонт

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Здесь рассказано, как мы работаем и почему именно так. Почти за каждым правилом стоит случай, когда мы сделали иначе.

**На странице:** [зачем агент](#зачем-мастеру-агент) · [кто что делает](#кто-что-делает) · [по шагам](#по-шагам) · [как показать точку](#как-показать-точку) · [как разговаривать](#как-разговаривать) · [дампы](#дампы-и-прошивка) · [помощники](#помощники-и-спорщики) · [память](#память) · [чего агенту нельзя](#чего-агенту-нельзя)

## Зачем мастеру агент

Ноутбук включается по лестнице. Блок даёт напряжение, два ключа пускают его на плату, появляются дежурные питания, просыпается мультиконтроллер, видит кнопку, просит чипсет, тот разрешает следующие питания, потом память, потом процессор. Сломалась одна ступень — темно всё, что выше. Снаружи двадцать разных поломок выглядят одинаково: чёрный экран.

Поэтому вопрос не «что сгорело», а **«чего ждёт плата»**. Чтобы на него ответить, надо пройти по схеме в сотню листов, найти нужную цепь, понять, где на ней встать щупом, и не перепутать с похожей платой. Это скучно, долго и требует внимания. Ровно то, что агенту не надоедает.

А ещё агент записывает. Через полгода та же поломка приходит снова, и искать заново уже не надо.

## Кто что делает

| Мастер | Агент |
|---|---|
| видит плату в микроскоп, замечает царапину и горелое место | видит схему, чертёж и фотографии |
| мерит, паяет, снимает и шьёт чипы | говорит, где и чем мерить и что это будет значить |
| решает, что чинить, чем рисковать и когда хватит | напоминает, что ещё не проверено |
| помнит «встречал я такое» | ищет, было ли это у нас записано |
| сомневается в агенте | обязан проверить и ответить фактами |

Последняя строка самая полезная. Почти все дорогие ошибки поймал мастер, а не агент.

## По шагам

1. **Жалоба.** Модель, код платы, что происходит, что уже мерили, заливали ли, лез ли кто-то до нас.
2. **Запись заводится сразу,** со статусом «в работе». Потом восстанавливать по памяти бесполезно, мы пробовали.
3. **Было ли такое.** Поиск по своим записям обычными словами.
4. **Схема и чертёж.** Именно от этой платы и этой ревизии. Файл с правильным именем бывает от другой платы: у нас в папке от ASUS лежал чертёж с видеочипом, которого на плате нет.
5. **Одна точка.** Дальше решает число.
6. **Виновник подтверждён без питания,** и только потом паяльник.
7. **После снятия детали — одна прозвонка,** та ли снята. Смешно, пока не снимешь двойника.
8. **Заработало — ещё не всё.** Напряжения, нагрев, заряд. Что не посмотрели, то идёт в «Не проверено».

**Когда тупик.** Три версии про одно место не подтвердились — четвёртую не придумываем. Возвращаемся в начало: та ли ревизия, та ли схема, правильно ли понят сам симптом.

**Когда число странное.** 3,2 В вместо 19 — это не «просело». Такое число откуда-то берётся, и часто его можно посчитать: какая поломка даёт именно столько. На это есть [скрипт](../tools/README.md#ru).

## Как показать точку

Здесь мы ошибались чаще всего, поэтому порядок подробный.

- Сначала сверить по чертежу: есть ли такая деталь и та ли цепь на выводе.
- Подсветить вывод в программе и проверить по снимку, что подсвечено то самое.
- Отметить точку **на фото настоящей платы**.
- Написать: плата под питанием или нет, прибор, режим, **оба** щупа, кто рядом, сколько должно быть.

**Зачем и борда, и фото.** Мастер ориентируется по обоим сразу. Борда, то есть чертёж платы, даёт деталь, вывод, соседей и весь путь цепи, но это прямоугольники с номерами. Плата в руках повёрнута, в флюсе и без половины надписей, и фото привязывает к ней чертёж. Не сошлись — остановиться и понять почему, до замера.

**Откуда точность.** Фото привязывают к чертежу по отверстиям и крупным микросхемам. Мастер подсказал сверять масштаб ещё и по мелочи известного размера рядом с точкой: ошибка упала с 0,79 до 0,13 мм. Для детали в полмиллиметра это разница между «она» и «соседняя».

![Чертёж, наложенный на фото залитой платы](images/t14s_corrosion.webp)

*ThinkPad T14s после залития. Чертёж наложен на фото, и видно, какие детали под налётом.*

![Тот же угол платы рядом со штекером питания, участок с верхнего снимка в красной рамке](images/t14s_scale.webp)

*То же место в реальном масштабе, рядом с обычным штекером питания ноутбука. Весь верхний снимок помещается в красную рамку.*

**Если чертежа этой платы нет,** берём родственную. Микросхемы обычно стоят так же, а мелочь — как повезёт. На XPS 13 агент дважды уверенно назвал место по чужому чертежу, и дважды там было другое. Теперь место словами по чужому чертежу не называем.

## Как разговаривать

Правила мастера для агента:

- **Одна точка,** а не таблица исходов на пол-экрана.
- **Не переспрашивать** то, что уже сказано. Сначала перечитать запись.
- **Причину поломки назвал сам — записать и закрыть тему.**
- **Ушёл в другое окно — не дёргать.** Он ищет файл или меряет. Агент тем временем читает схему.
- **Догадки мастера проверять всерьёз,** даже если агент уверен в обратном.

## Дампы и прошивка

- Узнать напряжение микросхемы **до** подключения программатора. Обычно это 3,3 или 1,8 вольта, и они друг друга не прощают.
- Прочитать дважды, файлы должны совпасть.
- Исходник не трогать, править копию.
- План правки записать заранее, потом сверить: изменилось только то, что задумано.
- Чужой файл сначала опознать. Имени не верить.
- Пишет мастер, или агент после прямого «да».

Целый на вид файл может быть нерабочим. Программа ловит только грубые поломки, остальное знает тот, кто его прошивал.

## Помощники и спорщики

Один чат про две платы XPS 13 разросся до 734 тысяч токенов. Треть — картинки, ещё почти треть — то, что написал сам агент: сообщения, команды, скрипты. С тех пор часть чтения отдаём помощникам.

**Помощник возвращает место, а не приговор.** «Лист 65, резистор такой-то, надпись такая-то». Что сломано и куда щуп, решает ведущий, и сначала сам смотрит на этот лист.

**Кто сделал, тот себя не проверяет.** Важное отдаём агенту, который не видел хода рассуждений, а лучше модели другой компании, с просьбой найти, что не так. Своё мнение ему не сообщаем, иначе он вежливо согласится.

**Согласие моделей — не доказательство.** Они могли выучить одну и ту же ошибку. Доказательство — замер.

## Память

Агент не помнит вчерашний чат. Совсем. Отсюда правило: **чего нет в файлах, того не было.**

- **Журнал:** одна-три строки на событие, новое сверху. Старое не переписываем, ошиблись — добавляем строку с поправкой.
- **Открытое:** что сейчас в работе, вопросы и отложенные идеи с пометкой «не напоминать».
- **История в git:** можно вернуться к любому дню.
- **Перед сменой порядка — точка возврата.** Записать, как было, и только потом пробовать новое.

## Чего агенту нельзя

- Трогать исходные дампы и удалять файлы мастера.
- Подавать питание и шить «по умолчанию».
- Менять деталь из-за одного чужого случая.
- Называть номер детали, вывод или норму по памяти.
- Писать «готово», пока мастер не сказал, что ноутбук работает.

Часть запретов стоит не только в правилах, но и в скрипте, который останавливает команду. Это страховка от промаха, а не стена.
