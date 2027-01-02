<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Viberepair

**🇬🇧 English** · [🇷🇺 Русский](#ru)

**A repairer fixes laptops while an AI agent sits next to them: it reads the schematic, says where to put the probe, and writes down how it all ended.**

The agent solders nothing and cannot look through the microscope. It gets schematics, board files, firmware dumps, photos and whatever readings the repairer sends. The repairer has hands, a microscope, a soldering iron, a stock of donor boards and a habit of not taking anyone's word for it. Together they do better than either one alone, although the agent is wrong quite regularly, and that is described here too.

> 🔧 **These are working notes, not a product.** Behind every page there are real boards: flooded, with connectors torn off, scratched with a screwdriver down to bare copper
>
> 📖 **Where to start → [all twenty-one repairs »](docs/REPAIRS.md#en)** or [one of them hour by hour »](docs/THINKBOOK.md#en)
>
> 🧪 **Tested on:** twenty-one repairs. Fifteen solved, four in progress, two closed without a solution
>
> 🪚 **Yours may turn out differently.** This project grew around one repairer, their bench and the laptops that come to them, and we do not promise you the same result. You will have to fit it to yourself in any case. How well it goes depends on your experience, on your agent and, honestly, on luck. [How to set up the same »](docs/SETUP.md#en)
>
> ⚠️ **This is not a manual for your laptop.** A board carries 19–20 volts, a lithium battery and a chip that is easy to ruin. See [what you should know](#note-en)

![ThinkBook board: the broken Wi-Fi connector is removed, screwdriver scratches next to it](docs/images/thinkbook_screwdriver.webp)

*They come in like this too, and not rarely. The Wi-Fi connector is broken, small parts are missing next to it, and the screwdriver left its marks. Later the Wi-Fi saw networks again.*

---

## What it changed

> Repairs like these used to be simply out of my reach. Now they are on my desk, and most of them end with a working laptop.
>
> Remember *Limitless*, where the hero swallows a pill and his mind suddenly runs at full power? That is exactly how it feels. Only instead of a pill there are neural networks, and the hands, the soldering iron and the decisions are still mine.
>
> For me this project is an incredible success.
>
> *The repairer*

We have not put it into hours: there is nothing to compare with, because before this such repairs did not happen at all.

## What it looks like

Not "describe the symptom, get the answer", but a conversation, one measurement at a time.

1. The repairer says what is wrong with the laptop.
2. The agent checks whether we have seen this before, then opens the schematic and the board file.
3. The agent names **one** point: the instrument, the mode, where the red probe goes, where the black one goes, what should be there and what each result would mean.
4. The repairer measures and types the number. Sometimes a single word.
5. The number decides what comes next.

The agent shows the point in two places at once: highlighted in the boardview program and marked right on a photo of the board. The repairer looks at both and goes by both. The boardview shows the part, the pin and where the net goes; the photo shows what it looks like on the real board. Of everything we tried, this pair turned out to be the most convenient.

![A measuring point marked on a photo of the board](docs/images/xps13_point_on_photo_en.webp)

*Dell XPS 13. There were 2.8 volts here instead of 5: the charger chip could not make its own supply.*

The details, with the rules and the reasons: **[How a repair goes](docs/HOW_WE_WORK.md#en)**.

## Try these repairs yourself

**Not in the mood to risk a live 19-volt board?** Some of these repairs can be played at the Repair Bench of [IronOS](https://rom1ko315.github.io/zhelezo-os/en/#fix=chet), a retro operating system in the browser, by the same author. Server-tan names one point at a time, you hold the probe. The readings, the false trails and the agent's mistakes come from these notes; only the clients and the brands are made up. Nothing to install, nothing to burn.

The repairs that are in the game carry a ▶ link straight to them in [the list](docs/REPAIRS.md#en). Do not confuse it with [the board simulator](https://github.com/Rom1ko315/interactive-laptop-board-simulator#en): there you get one board to break any way you like, here a real repair from beginning to end.

## What is here

| | |
|---|---|
| **[Repairs](docs/REPAIRS.md#en)** | all twenty-one, with what worked and with what we never found out |
| **[Four hours with a ThinkBook](docs/THINKBOOK.md#en)** | one repair hour by hour, with the repairer's decisive guesses and the agent's mistakes |
| **[The agent's mistakes](docs/MISTAKES.md#en)** | what each one cost and which rule grew out of it |
| **[How a repair goes](docs/HOW_WE_WORK.md#en)** | the order of work, showing a point, helpers, memory between chats |
| **[Complaint and first point](docs/FIRST_POINT.md#en)** | where to begin with common faults |
| **[The workshop](docs/WORKSHOP.md#en)** | what we work with, what comes in, shop talk |
| **[Tools](tools/README.md#en)** | comparing dumps, a point on a photo, circuit calculation, logic analyser recording |
| **[AGENTS.md](AGENTS.md#en)** | rules for your own agent, if you want to work like this |
| **[Repair record template](kit/templates/en/repairs/_TEMPLATE.md)** | a blank form |
| **[Set up the same workshop](docs/SETUP.md#en)** | your agent installs everything: rules, search, skills, hooks, backup |
| **[Equipment and software](docs/GEAR.md#en)** | what you need at the desk and what the agent needs |
| **[Field notes](docs/FIELD_NOTES.md#en)** | what real boards taught us, with a table of measurements |
| **[What to research and how](docs/RESEARCH.md#en)** | subjects, questions and ready tasks to build your own knowledge |

## What it rests on

- **One point, two probes, one number.** Three points in one message do not work: the repairer's hands are both busy.
- **"Solved" means the laptop itself works.** Not "it should work now".
- **What we did not check is written down as not checked.** Almost every record has such a section.
- **Someone else's case tells you where to measure, not what to replace.**
- **Three theories about one spot have failed: stop.** Something at the very beginning is wrong: the board revision, the schematic or the complaint itself.
- **Before a dangerous step a fresh agent takes a look** (a rule since 31 December), one that has not heard our reasoning. It gets the facts and is not told what we decided.
- **A prediction is written down before the measurement.** After the measurement everyone is clever.

## What we are proud of

- **Dell XPS 13** that was already listed as a donor: flooded, the SSD connector torn off together with its traces. It works.
- **ThinkBook 14**: a 50-ball BGA on a 0.4 mm pitch, reballed by hand with a soldering iron, without a stencil or paste. It was the repairer's first time.
- **ASUS X415EA**: came in without sound, has sound now. Along the way the firmware of its embedded controller ran in an emulator, and on the real board the first 15 predicted exchanges matched, 15 of 15.

Two separate projects grew out of that ASUS, simply because it was interesting:
- **[an emulator of the controller and the game PROGAR](https://github.com/Rom1ko315/ite-ec-emulator#en)**, a shooter running on the chip that scans the keyboard;
- **[a simulator of a laptop board](https://github.com/Rom1ko315/interactive-laptop-board-simulator#en)** that you can break and measure [right in the browser](https://rom1ko315.github.io/interactive-laptop-board-simulator/).

## What we do not know

- **How much of the theory the boards will confirm.** The repairer picked the subjects with a purpose, and some have already come in handy. The rest will be tested when such a laptop comes in. Until then there are no theory pages here, only [what to research and how](docs/RESEARCH.md#en).
- **How it would go for someone else.** All of this grew out of one workshop and one temperament.

## Who does this

One repairer and several neural networks. The repairer has been fixing all sorts of things all their life, electronic and not only, but never as the main job. Laptops became that only in the last year. Nearly all of that knowledge comes from practice. **Claude Code** leads the work; **Claude Fable**, **GPT Astra** through Codex and two **Gemini** models through Antigravity check it and argue. What the checkers caught is in [the agent's mistakes](docs/MISTAKES.md#en).

## Doing this yourself, with your own AI agent

There is no server and no program. It is a folder of text files and an agent that can read them and run scripts.

**Your agent can set up the whole thing for you.** Download the repository, open it with your agent and send:

> Read docs/SETUP.md, the part "For the agent", and set up a workshop for me. Ask me one question at a time. Before you install anything, change settings or switch on the hooks, say what it is and wait for my yes.

What it does and what is not included: **[Set up the same workshop](docs/SETUP.md#en)**. Then change the rules to suit you: ours grew out of our mistakes, you will have your own.

The scripts speak English and Russian: [the list](tools/README.md#en) explains each one.

<a id="note-en"></a>

## ⚠️ What you should know

- **These are stories and notes, not a manual.** Part numbers and voltages belong to one board of one revision.
- **Under power** the adapter gives up to 20 volts, and some circuits on the board run higher. A slipped probe kills a processor faster than you can blink.
- **A battery** catches fire if you short it or charge it wrongly.
- **Before writing to a chip,** read it twice and keep the file. Someone else's file from a similar model is a common way to get a brick; we have such a case too.
- **There are no schematics, board files or firmware here:** they belong to others.
- **Laptops locked by a company** are not something we unlock or write about.

Licence: MIT, for our texts, photos and scripts. Model and brand names belong to their owners.

---

<a id="ru"></a>

# 🇷🇺 Русский

[🇬🇧 English](#en) · **🇷🇺 Русский**

**Мастер чинит ноутбуки, а ИИ-агент сидит рядом: листает схему, говорит, куда ткнуть щупом, и записывает, чем всё кончилось.**

Агент ничего не паяет и в микроскоп не смотрит. У него есть схема, чертёж платы, дамп, фотографии и числа, которые ему диктуют. У мастера — руки, микроскоп, паяльник, доноры и привычка не верить на слово. Вместе выходит лучше, чем по отдельности, хотя агент регулярно ошибается, и это тоже здесь описано.

> 🔧 **Это живые записи, а не продукт.** За всем стоят настоящие платы: залитые, с вырванными разъёмами, с царапинами от отвёртки до голой меди
>
> 📖 **С чего начать → [все двадцать один ремонт »](docs/REPAIRS.md#ru)** или [один из них по часам »](docs/THINKBOOK.md#ru)
>
> 🧪 **Проверено на:** двадцати одном ремонте. Пятнадцать решены, четыре в работе, два закрыты без решения
>
> 🪚 **У вас может выйти иначе.** Проект вырос вокруг одного мастера, его стола и тех ноутбуков, которые к нему приходят, и такого же результата мы не обещаем. Допиливать напильником под себя придётся в любом случае. Насколько хорошо получится, зависит от вашего опыта, от вашего агента и, честно говоря, от случая. [Как поднять такую же мастерскую »](docs/SETUP.md#ru)
>
> ⚠️ **Это не инструкция к вашему ноутбуку.** На плате бывает 19–20 вольт, литиевая батарея и чип, который легко испортить. См. [что важно знать](#note-ru)

![Плата ThinkBook: снят сломанный разъём Wi-Fi, рядом царапины от отвёртки](docs/images/thinkbook_screwdriver.webp)

*Так тоже приходит, и нередко. Разъём Wi-Fi сломан, рядом пустые места, где стояла мелочь, и следы отвёртки. Потом Wi-Fi снова увидел сети.*

---

## Что это изменило

> Раньше такие ремонты были мне попросту недоступны. Теперь они у меня на столе, и большинство заканчивается рабочим ноутбуком.
>
> Помните «Области тьмы», где герой глотает таблетку и мозг вдруг включается на полную? Ощущение ровно такое. Только вместо таблетки нейросети, а руки, паяльник и решения по-прежнему мои.
>
> Для меня этот проект — невероятный успех.
>
> *Мастер*

В часы мы это не переводили: сравнивать не с чем, раньше таких ремонтов просто не было.

## Как это выглядит

Не «напиши симптом и получи ответ», а разговор по одному замеру.

1. Мастер говорит, что с ноутбуком.
2. Агент ищет, было ли такое, открывает схему и чертёж.
3. Агент называет **одну** точку: прибор, режим, куда красный щуп, куда чёрный, что там должно быть и что значит каждый исход.
4. Мастер мерит и пишет число. Иногда одно слово.
5. Число решает, что дальше.

Точку агент показывает сразу в двух местах: подсвечивает на борде, в программе с чертежом платы, и отмечает прямо на фото. Мастер смотрит на оба и ориентируется по обоим. На борде видно деталь, вывод и куда идёт цепь, на фото — как это выглядит на настоящей плате. Такая пара оказалась удобнее всего остального.

![Точка замера, отмеченная на фото платы](docs/images/xps13_point_on_photo.webp)

*Dell XPS 13. Здесь вместо 5 вольт было 2,8: микросхема зарядника сама себе не делала питание.*

Подробно, с правилами и причинами: **[Как идёт ремонт](docs/HOW_WE_WORK.md#ru)**.

## Пройти эти ремонты самому

**Не хочется рисковать живой платой под 19 вольтами?** Часть этих ремонтов можно пройти на Верстаке [ЖелезоOS](https://rom1ko315.github.io/zhelezo-os/#fix=chet), ретро-системы в браузере того же автора. Сервер-тян называет по одной точке, щуп держите вы. Замеры, ложные следы и ошибки агента взяты из этих записей, выдуманы только клиенты и марки. Ставить ничего не нужно, сжечь ничего не выйдет.

У ремонтов, которые есть в игре, в [списке](docs/REPAIRS.md#ru) стоит ссылка ▶ прямо на них. Не путайте с [симулятором платы](https://github.com/Rom1ko315/interactive-laptop-board-simulator): там одна плата, которую можно ломать как угодно, а здесь настоящий ремонт от начала до конца.

## Что здесь лежит

| | |
|---|---|
| **[Ремонты](docs/REPAIRS.md#ru)** | все двадцать один, с тем, что сработало, и с тем, чего мы так и не узнали |
| **[Четыре часа с ThinkBook](docs/THINKBOOK.md#ru)** | один ремонт по часам, с решающими догадками мастера и ошибками агента |
| **[Ошибки агента](docs/MISTAKES.md#ru)** | сколько стоила каждая и какое правило из неё выросло |
| **[Как идёт ремонт](docs/HOW_WE_WORK.md#ru)** | порядок работы, показ точек, помощники, память между чатами |
| **[Жалоба и первая точка](docs/FIRST_POINT.md#ru)** | с чего начинать при частых поломках |
| **[Мастерская](docs/WORKSHOP.md#ru)** | чем работаем, что приходит, рабочий лексикон |
| **[Инструменты](tools/README.md#ru)** | сверка дампов, точка на фото, расчёт узла, запись с анализатора |
| **[AGENTS.md](AGENTS.md#ru)** | правила для вашего агента, если захотите так же |
| **[Шаблон записи](kit/templates/ru/ремонты/_ШАБЛОН.md)** | чистый бланк ремонта |
| **[Поднять такую же мастерскую](docs/SETUP.md#ru)** | ваш агент поставит всё сам: правила, поиск, скилы, хуки, копию |
| **[Оборудование и софт](docs/GEAR.md#ru)** | что нужно у стола и что нужно агенту |
| **[Заметки с ремонтов](docs/FIELD_NOTES.md#ru)** | чему научили живые платы, с таблицей замеров |
| **[Что исследовать и как](docs/RESEARCH.md#ru)** | темы, вопросы и готовые задания, чтобы собрать свои знания |

## На чём всё держится

- **Одна точка, два щупа, одно число.** Три точки в одном сообщении не работают: у мастера заняты обе руки.
- **«Решено» — только когда заработал сам ноутбук.** Не когда «должно работать».
- **Чего не проверили, то так и записано.** Такой раздел есть почти в каждой записи.
- **Чужой случай подсказывает, куда мерить, а не что менять.**
- **Три версии про одно место не подтвердились — стоп.** Значит, неверно что-то в самом начале: ревизия платы, схема или жалоба.
- **Перед опасным шагом смотрит свежий агент** (правило с 31 декабря), который не слышал наших рассуждений. Ему дают факты и не говорят, что мы решили.
- **Предсказание записывается до замера.** После замера все умные.

## Чем гордимся

- **Dell XPS 13**, который уже числился донором: залит, разъём SSD вырван с дорожками. Работает.
- **ThinkBook 14**: микросхема с пятьюдесятью шариками снизу, шаг 0,4 мм. Шарики накатаны паяльником, без трафарета и пасты. Первый такой опыт у мастера.
- **ASUS X415EA**: пришёл без звука, теперь со звуком. А по дороге прошивка его мультиконтроллера заработала в эмуляторе, и на живой плате совпали первые 15 предсказанных обращений, 15 из 15.

Из этого ASUS выросли два отдельных проекта, просто потому что было интересно:
- **[эмулятор мультиконтроллера и игра PROGAR](https://github.com/Rom1ko315/ite-ec-emulator)** — шутер, который считает микросхема, обслуживающая клавиатуру;
- **[симулятор платы ноутбука](https://github.com/Rom1ko315/interactive-laptop-board-simulator)** — можно ломать и мерить [прямо в браузере](https://rom1ko315.github.io/interactive-laptop-board-simulator/?lang=ru).

## Чего мы не знаем

- **Сколько из теории подтвердят платы.** Темы мастер выбирал с целью, и часть уже пригодилась. Остальное проверится, когда придёт такой ноутбук. До тех пор карточек с теорией здесь нет, есть [что исследовать и как](docs/RESEARCH.md#ru).
- **Как это пойдёт у другого мастера.** Всё выросло из одной мастерской и одного характера.

## Кто это делает

Один мастер и несколько нейросетей. Мастер всю жизнь чинил всякое разное, электронное и не только, но не как основную работу. Ею стали ноутбуки, и только в последний год. Почти все знания из практики. Ведёт работу **Claude Code**; проверяют и спорят **Claude Fable**, **GPT Astra** через Codex и две модели **Gemini** через Antigravity. Что поймали проверяющие, написано в [ошибках агента](docs/MISTAKES.md#ru).

## Как повторить и доработать под себя с помощью ИИ-агента

Сервера и программы нет. Это папка с текстовыми файлами и агент, который умеет их читать и запускать скрипты.

**Ваш агент может поднять всё это сам.** Скачайте репозиторий, откройте его агентом и отправьте:

> Прочитай docs/SETUP.md, часть «Для агента», и подними мне мастерскую. Спрашивай по одному вопросу. Прежде чем что-то ставить, менять настройки или включать хуки, скажи, что это, и дождись моего «да».

Что он сделает и чего в наборе нет: **[Поднять такую же мастерскую](docs/SETUP.md#ru)**. Потом поправьте правила под себя: наши выросли из наших ошибок, у вас будут свои.

<a id="note-ru"></a>

## ⚠️ Что важно знать

- **Это рассказы и заметки, а не руководство.** Номера деталей и напряжения относятся к одной плате и одной ревизии.
- **Под питанием** блок даёт до 20 вольт, а кое-где на плате бывает и больше. Соскочивший щуп убивает процессор быстрее, чем вы моргнёте.
- **Батарея** загорается, если её замкнуть или неправильно зарядить.
- **Перед записью в чип** прочитайте его дважды и сохраните. Чужой файл от похожей модели — частый способ получить кирпич, у нас есть и такой случай.
- **Схем, чертежей плат и прошивок здесь нет:** они чужие.
- **Ноутбуки под корпоративной блокировкой** мы не разблокируем и об этом не пишем.

Лицензия — MIT, на наши тексты, фото и скрипты. Названия моделей и марок принадлежат их владельцам.
