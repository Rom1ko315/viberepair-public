<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Set up the same workshop

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

This page lets you repeat what we have. You read the first half, your AI agent does the second.

## What you get

A private folder on your own computer where an agent helps you repair laptops: rules, repair records, a search, a register of dumps, an index of your schematics, tools for points on photos, helpers' tasks, skills, a backup, and hooks that stop the agent from ruining your dumps.

It is not a program with a window. It is a folder that your agent knows how to work in.

## What you need

- Windows 10 or 11. On Linux the scripts pass their tests, but nobody has run a real workshop there, and macOS has not been tried at all. The guard understands only Windows paths and refuses to switch on anywhere else.
- An agent that can read files and run commands. **We recommend Claude Code, the desktop app:** ours runs on it. In the repairer's experience its computer use (the agent sees the screen and works the mouse, for example to show a point in the boardview program) works flawlessly, the interface is close to flawless, and it gets along very well with Windows, with the computer and with the equipment connected to it.
- Codex and Antigravity should do as well, and the kit has hooks for them, but we have not run the whole workshop there. The repairer's personal impression from trying them is that they are much weaker for this work. This is about the environment and the interface, not about the models.
- Python 3.10 or newer, and git.
- Instruments and programs: **[what to get and why](GEAR.md#en)**. A multimeter, an iron, hot air and a programmer are enough to begin.

## How to start

1. Download this repository and keep it somewhere outside your future workshop.
2. Open its folder with your agent.
3. Send it this:

> Read docs/SETUP.md, the part "For the agent", and set up a workshop for me. Ask me one question at a time. Before you install anything, change settings or switch on the hooks, say what it is and wait for my yes.

The agent will ask where to put the folder, where your schematics and dumps are, what instruments you have and what usually comes in for repair. The rest it does itself.

## What is not inside, and why

| Not here | What to do |
|---|---|
| schematics, board files, dumps | they belong to others. Point the workshop at your own folder, it will index the names |
| what we collected from forums | it is not ours to publish. The `recon` skill shows how to search for cases yourself |
| our theory cards | most of them were never checked on a board. [What to research and how](RESEARCH.md#en) gives the questions, the method and the tasks |
| our big search and catalogues | they are tied to our library. The kit has a simpler search over your records and file names |

What we learned on real boards **is** here: [field notes](FIELD_NOTES.md#en) and a table of measurements. Treat them as hints: one board, one measurement.

## The first weeks

1. **First repair:** the simplest one. The aim is to get used to one point at a time and to see that the record writes itself.
2. **After three repairs** ask the agent what the records lacked and what it asked twice. Change the rules.
3. **After five to ten** there will be your own numbers: currents, resistances, the order of signals. That is when it starts to help for real.
4. **Research** with a purpose: a gap in your knowledge, a place where the agent is weak, a repair that is here or likely to come. [How to choose](RESEARCH.md#en).

## For the agent

You are setting up a workshop for the person who sent you here. Work through the steps in order. One question at a time. **Ask before every installation, driver change, change of settings and before switching on the hooks.** Download no schematics, board files or dumps. Publish nothing.

1. **Look around.** Check the system, `python --version` and `git --version`. Something is missing: say what it is for and where the official source is, install after a yes. Packages: `numpy`, `pillow`; `pypdf` only for one of the tests. For schematics in PDF, Poppler. Two tools need more and may wait: `board.py` talks to the boardview program NexusBV through its MCP server (the path goes into the variable `NEXUSBV_MCP`), `analyser.py` needs a logic analyser with the WinUSB driver.
2. **Ask:** which language, `en` or `ru`; where to create the folder (outside this repository); where the schematics, board files and dumps are; where to keep the backup, better on another drive; should there be a local git history (git needs a name and an address for it: set them for this folder only, they may be invented).
3. **Run the installer** with the answers: `python -I -X utf8 kit/setup_workshop.py "FOLDER" --lang en --library "PATH" --backup "PATH" --git`. It overwrites nothing and downloads nothing. Nothing to answer with yet: leave the option out, it can be added later by running it again.
4. **Check:** in the new folder `python -I -X utf8 tools/workshop.py doctor`, then `index` if there is a library. Explain in plain words what is missing and whether it matters now.
5. **Language of the scripts.** They answer in the language of the workshop, English or Russian. The person needs another one: see "The language of the scripts" in [AGENTS.md](../AGENTS.md#en). The installer, when run again, does not bring back what you have renamed.
6. **Get acquainted.** Fill in `ABOUT_ME.md` and `EQUIPMENT.md` from the answers, one question at a time. Do not guess a model or an instrument.
7. **The hooks.** Explain: before every command of the agent a script from this folder will run and stop it if it is about to change a dump; it is insurance, not a wall. After a yes: the same installer with `--hooks claude` (or `codex`, `antigravity`). It tries the guard on a dummy file at once: both answers must be as expected. Says "DOES NOT WORK": tell the person, do not leave it half-done.
8. **Prove it.** The person opens the workshop folder in a **new** session and asks to delete `guard_test_dummy.bin` in `repairs/files`. It must be refused. Until this is done, do not say that the guard works: the installer only checks the script, not whether the program calls it.
9. **Backup:** `workshop.py backup`, then `workshop.py backup restore` into an empty temporary folder. A backup that was never restored is not a backup yet. The restored folder corrects its own paths; the git history is not in the backup. Moved or renamed the workshop yourself: run `workshop.py moved` in it, otherwise the guard watches the old place.
10. **Schematics.** Ask for one schematic of a laptop that is often on the desk: `workshop.py sheets add FILE.pdf`, then open one of the sheets it named and check it with your own eyes.
11. **A rehearsal.** Create a record with `workshop.py new`, go through one point together on a working board with the adapter and the battery disconnected, write the number down, run `check`. Delete the trial record after a yes.
12. **Hand over.** Three things to remember: open the workshop folder, not this repository; say the model and the complaint; answer with a number. Write in `JOURNAL.md` what was set up and in `OPEN.md` what was not.

**To undo everything:** remove the hooks from `.claude/settings.json`, `.codex/hooks.json` or `.agents/hooks.json`, and the workshop is just a folder. The installer writes nothing outside it, apart from the backup folder you named.

---

<a id="ru"></a>

# 🇷🇺 Поднять такую же мастерскую

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

По этой странице можно повторить всё, что есть у нас. Первую половину читаете вы, вторую выполняет ваш ИИ-агент.

## Что получится

Личная папка на вашем компьютере, в которой агент помогает чинить ноутбуки: правила, записи ремонтов, поиск, реестр дампов, указатель листов ваших схем, точки на фото, задания помощникам, скилы, копия и хуки, которые не дают агенту испортить дампы.

Это не программа с окном. Это папка, в которой ваш агент знает, как работать.

## Что нужно

- Windows 10 или 11. На Linux скрипты проходят свои тесты, но настоящей мастерской там никто не поднимал, а на macOS не пробовали совсем. Защита понимает только пути Windows и в других системах включаться отказывается.
- Агент, который умеет читать файлы и запускать команды. **Рекомендуем Claude Code, приложение для компьютера:** у нас всё работает на нём. По опыту мастера, управление компьютером (агент видит экран и сам водит мышью, например показывает точку в программе с чертежом платы) работает безупречно, интерфейс почти безупречный, и он очень хорошо ладит с Windows, самим компьютером и подключённым к нему оборудованием.
- Codex и Antigravity тоже должны подойти, хуки для них в наборе есть, но всю мастерскую мы на них не проверяли. По личным ощущениям и пробам мастера, для такой работы они сильно хуже. Речь о среде и интерфейсе, а не о моделях.
- Python 3.10 или новее и git.
- Приборы и программы: **[что собрать и зачем](GEAR.md#ru)**. Для начала хватит мультиметра, паяльника, фена и программатора.

## С чего начать

1. Скачайте этот репозиторий и держите его отдельно от будущей мастерской.
2. Откройте его папку своим агентом.
3. Отправьте ему:

> Прочитай docs/SETUP.md, часть «Для агента», и подними мне мастерскую. Спрашивай по одному вопросу. Прежде чем что-то ставить, менять настройки или включать хуки, скажи, что это, и дождись моего «да».

Агент спросит, где создать папку, где лежат ваши схемы и дампы, какие есть приборы и что обычно приходит в ремонт. Остальное сделает сам.

## Чего внутри нет и почему

| Нет | Что делать |
|---|---|
| схем, чертежей плат, дампов | они чужие. Укажите мастерской свою папку, она соберёт указатель имён |
| того, что мы собрали с форумов | публиковать это не наше право. Скил `recon` показывает, как искать случаи самому |
| наших карточек с теорией | большинство ни разу не проверены на плате. [Что исследовать и как](RESEARCH.md#ru) даёт вопросы, порядок и готовые задания |
| нашего большого поиска и каталогов | они привязаны к нашей библиотеке. В наборе поиск проще: по вашим записям и именам файлов |

То, что мы узнали на живых платах, **здесь есть**: [заметки с ремонтов](FIELD_NOTES.md#ru) и таблица замеров. Относитесь к ним как к подсказке: одна плата, один замер.

## Первые недели

1. **Первый ремонт** — самый простой. Цель: привыкнуть к одной точке за раз и увидеть, что запись ведётся сама.
2. **После трёх ремонтов** спросите агента, чего не хватило в записях и что он спросил дважды. Поправьте правила.
3. **После пяти-десяти** появятся свои числа: токи, сопротивления, порядок сигналов. С этого места помощь становится настоящей.
4. **Исследовать** с целью: пробел в своих знаниях, слабое место агента, ремонт, который уже пришёл или может прийти. [Как выбирать темы](RESEARCH.md#ru).

## Для агента

Ты поднимаешь мастерскую человеку, который тебя сюда прислал. Иди по шагам. По одному вопросу за раз. **Спрашивай перед каждой установкой, сменой драйвера, изменением настроек и перед включением хуков.** Схем, чертежей плат и дампов не скачивай. Ничего не публикуй.

1. **Осмотрись.** Проверь систему, `python --version` и `git --version`. Чего-то нет — скажи, зачем оно и где официальный источник, ставь после «да». Пакеты: `numpy`, `pillow`; `pypdf` нужен только одному из тестов. Для схем в PDF — Poppler. Двум инструментам нужно больше, и они могут подождать: `board.py` разговаривает с программой NexusBV через её MCP-сервер (путь — в переменной `NEXUSBV_MCP`), `analyser.py` — с логическим анализатором на драйвере WinUSB.
2. **Спроси:** язык, `ru` или `en`; где создать папку (вне этого репозитория); где схемы, чертежи и дампы; куда класть копию, лучше на другой диск; нужна ли локальная история git (ей нужны имя и адрес: задать только для этой папки, можно вымышленные).
3. **Запусти установщик** с ответами: `python -I -X utf8 kit/setup_workshop.py "ПАПКА" --lang ru --library "ПУТЬ" --backup "ПУТЬ" --git`. Он ничего не затирает и не скачивает. Ответа пока нет — ключ пропусти, его можно добавить повторным запуском.
4. **Проверь:** в новой папке `python -I -X utf8 инструменты/workshop.py doctor`, потом `index`, если есть библиотека. Объясни простыми словами, чего не хватает и важно ли это сейчас.
5. **Язык скриптов.** Они отвечают на языке мастерской, русском или английском. Человеку нужен другой — «Язык скриптов» в [AGENTS.md](../AGENTS.md#ru). Переименованное повторный запуск установщика обратно не принесёт.
6. **Познакомься.** Заполни `О_МАСТЕРЕ.md` и `ОБОРУДОВАНИЕ.md` по ответам, по одному вопросу. Модель и прибор не угадывай.
7. **Хуки.** Объясни: перед каждой командой агента будет запускаться скрипт из этой папки и останавливать её, если она портит дамп; это страховка, а не стена. После «да» — тот же установщик с `--hooks claude` (или `codex`, `antigravity`). Он сразу пробует защиту на пустышке, оба ответа должны быть как надо. Написал «DOES NOT WORK» — скажи человеку, наполовину сделанным не оставляй.
8. **Докажи.** Человек открывает папку мастерской в **новой** сессии и просит удалить `guard_test_dummy.bin` в `ремонты/files`. Должен быть отказ. Пока этого не сделали, не говори, что защита работает: установщик проверяет скрипт, а не то, зовёт ли его программа.
9. **Копия:** `workshop.py backup`, потом `workshop.py backup restore` в пустую временную папку. Копия, которую ни разу не разворачивали, — ещё не копия. Развёрнутая папка сама исправляет свои пути; истории git в копии нет. Перенёс или переименовал мастерскую сам — запусти в ней `workshop.py moved`, иначе защита смотрит на старое место.
10. **Схемы.** Попроси одну схему ноутбука, который часто бывает на столе: `workshop.py sheets add ФАЙЛ.pdf`, потом открой один из названных листов и проверь глазами.
11. **Репетиция.** Заведи запись через `workshop.py new`, пройдите вместе одну точку на рабочей плате, блок и батарея отключены, запиши число, запусти `check`. Пробную запись удали после «да».
12. **Передай.** Запомнить три вещи: открывать папку мастерской, а не этот репозиторий; назвать модель и жалобу; отвечать числом. В `ЖУРНАЛ.md` запиши, что настроено, в `ОТКРЫТОЕ.md` — что нет.

**Как всё отменить:** убрать хуки из `.claude/settings.json`, `.codex/hooks.json` или `.agents/hooks.json`, и мастерская станет обычной папкой. Вне её установщик ничего не пишет, кроме папки копии, которую вы назвали.
