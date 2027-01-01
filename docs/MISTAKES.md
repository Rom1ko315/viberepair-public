<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# The agent's mistakes

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

People usually do not show this. We decided it is the most useful page: if you want to work with an agent, yours will make the same mistakes.

## What cost time and soldering

| What the agent did | What it cost | What we do now |
|---|---|---|
| believed the labels on a new measuring board nobody had checked | two connectors resoldered for nothing | check new equipment unplugged first, pinout and shorts, then on a healthy laptop |
| "this chip is innocent", while a different one had been removed | a hunt for a short inside the board | removed a part: one continuity check that it was the right one |
| did not suggest starting from the battery when the input was broken | half an hour before the main question was answered | broken input: the first test is from the battery, but only if the board was not flooded and the main rail is not shorted |
| twice pushed aside the theory about the soldering, which the repairer suspected | another delay at the end of a long evening | one observation does not kill a theory unless it explains the rest |
| named a part's place from a similar board's drawing, twice | we searched where it was not | no places in words from someone else's drawing |
| "the trace is fine" because it has continuity | the disk stayed invisible until a jumper wire went in | a beep does not prove that a trace can carry a fast signal |
| was quick to blame the chipset, and took it back | nothing, it was last in the queue anyway | suspect the expensive, awkward parts last |
| "the connector is melted", from a photo | nothing, but it was embarrassing: it had been broken | from a photo, write what you see, not why it happened |
| sent three points at once | the repairer no longer knew what to measure | one point |
| asked what it had already been told | nerves | read the record first |
| called a point "the metal end of the fuse", and the fuse has two | "write it more clearly", and one more round of messages | say which part and which end, say how to hold the board, attach a marked photo |

## What other models found before it was too late

- **A command that disables a battery for good** sat in the notes among the "keys". Sceptics found it during a check.
- **A protection diode disappeared.** When the text about batteries was shortened, one step lost a part without which you can kill a bench supply. Gemini noticed.
- **The calculation blamed the innocent.** The script that looks for a broken part by measurements could point only at healthy ones. A fresh agent that had not seen the script being written found it.
- **An inflated mark.** The lead wrote that a new idea had "half helped". The checker showed that it had not. The mark was lowered and the idea was not adopted.

## What did not take off

**The power-sequence model.** We built a model of an XPS 13 board from its schematic: who switches on whom, who waits for what. The yardstick was written down in advance, then the model was fed the measurements from two closed repairs. On the first it did not help, on the second it proved nothing. Shelved.

**Searching in different words.** If a case cannot be found, you can rephrase the complaint in several ways. On six solved cases that gave four right answers against three. The gain is small, so it stays as a spare.

## One pattern

Nearly all the expensive mistakes are alike: **a confident tone where there was a guess.** The agent does not lie on purpose; what it read on a sheet and what it made up simply come out equally smooth. Three things help: demand a place ("sheet, part, pin"), write the prediction down before the measurement, and keep a human nearby who says "show me".

---

<a id="ru"></a>

# 🇷🇺 Ошибки агента

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Обычно такое не показывают. Мы решили, что это самая полезная страница: если вы захотите работать с агентом, он будет ошибаться так же.

## Что стоило времени и пайки

| Что сделал агент | Чего стоило | Что теперь |
|---|---|---|
| поверил надписям на новой, ни разу не проверенной платке для замеров | зря перепаяны два разъёма | новую оснастку сначала прозвонить отдельно, потом проверить на исправном ноутбуке |
| «эта микросхема не виновата», а сняли не её | искали замыкание внутри платы | сняли деталь — одна прозвонка, та ли |
| не предложил запустить от батареи, когда сломан вход | полчаса до ответа на главный вопрос | сломан вход — первая проба от батареи, но только если плату не заливали и на силовой шине нет КЗ |
| дважды отодвинул версию о пайке, которую подозревал мастер | ещё одна задержка в конце длинного вечера | одно наблюдение не снимает версию, если не объясняет остальные |
| назвал место детали по чертежу похожей платы, дважды | искали там, где её нет | по чужому чертежу место словами не называть |
| «дорожка цела», потому что звонится | диск не видело, пока не поставили перемычку | писк не доказывает, что по дорожке пройдёт быстрый сигнал |
| поспешно обвинил чипсет и взял слова назад | ничего, он и так стоял в очереди последним | дорогое и трудное подозревать последним |
| «разъём оплавлен» по фото | ничего, но обидно: его сломали | по фото писать, что видно, а не отчего |
| присылал по три точки сразу | мастер перестал понимать, что мерить | одна точка |
| спрашивал то, что ему уже сказали | нервы | сначала перечитать запись |
| назвал точку «металлический торец предохранителя», а торцов у него два | «пиши понятнее» и лишний круг переписки | назвать деталь и конец, сказать, как держать плату, приложить фото с меткой |

## Что нашли другие модели, пока не стало поздно

- **Команда, которая навсегда отключает батарею,** лежала в заметках среди «ключей». Нашли скептики при проверке.
- **Пропал защитный диод.** При сокращении текста про батареи из одного шага выпала деталь, без которой можно убить лабораторный блок. Заметил Gemini.
- **Расчёт винил невиновных.** Скрипт, который ищет сломанную деталь по замерам, мог показать одни только целые. Нашёл свежий агент, который не видел, как скрипт писали.
- **Завышенная оценка.** Ведущий написал, что новая затея «наполовину помогла». Проверяющий показал, что нет. Оценку снизили, затею в работу не взяли.

## Что не взлетело

**Автомат запуска.** Собрали по схеме модель платы XPS 13: кто кого включает, кто чего ждёт. Мерку записали заранее, потом подали ей замеры из двух закрытых ремонтов. На первом она не помогла, на втором не доказала. Отложили.

**Поиск разными словами.** Если случай не находится, можно переформулировать жалобу по-разному. На шести решённых случаях вышло четыре верных против трёх. Разница мала, оставили запасным.

## Одна закономерность

Почти все дорогие ошибки одинаковы: **уверенный тон там, где была догадка.** Агент не врёт нарочно, у него просто одинаково гладко получается и то, что он прочёл на листе, и то, что он додумал. Помогают три вещи: требовать место («лист, деталь, вывод»), записывать предсказание до замера и держать рядом человека, который скажет «покажи».
