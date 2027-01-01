<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Equipment and software

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

By purpose, not by model: whoever understands will know what to look for. Our own set is in [the workshop](WORKSHOP.md#en).

## Equipment

**Enough to begin**

| What | Why | What not to trust |
|---|---|---|
| a decent multimeter with a continuity beep and diode mode | nine points out of ten | a beep does not prove that a trace is whole; near zero ohms subtract the probes |
| sharp probes, needles, clip hooks | parts are half a millimetre long | a hook comes off with one careless move |
| a soldering iron with fine tips and a hot air station | taking parts off and putting them back | the temperature on the display is not the temperature of the board |
| good flux, thin solder, braid, alcohol | half of the quality of the joint | |
| a chip programmer with a clip and adapters, **including 1.8 V** | reading and writing the BIOS | before you connect it to a board, measure the lines while it reads a spare chip: the supply may be 3.3 V and the data lines 5 V |
| a phone with a good camera | the agent sees the board only through your photos | shoot straight from above, without flash |
| the right adapters | a healthy board with the wrong adapter looks dead | same voltage, plug and polarity as the original, watts no lower |
| thin jumper wire and solder mask | repairing torn traces and pads | |
| fume extraction, safety glasses, an antistatic mat and strap | flux smoke, flying parts, static | the strap is for work on an unpowered board |
| a place for lithium batteries that cannot catch fire | a battery damaged while being removed may ignite later | not on the desk next to you |

**Helps a lot**

- **A bench supply with a current limit.** Shows how much the board draws and lets you find a short by heat. Without a limit it only burns. Get it before you replace your first power transistor: the first power-up after that is safest with a limit.
- **Hot tweezers.** Small parts and flash chips come off without heating the neighbours.
- **A microscope.** Small parts and cracks cannot be seen by eye. With a camera the agent would see them too.
- **A pass-through Type-C meter.** Shows whether the adapter and the laptop agreed on a voltage. It does not limit the current and protects nothing.
- **A component tester with tweezer probes:** the value of an unmarked part, taken off the board.
- **Donor boards.** A working board of the same model beside the sick one is worth more than tables.
- **A programmer for embedded controllers,** if keyboards and ECs come in often.
- **A cheap logic analyser, 8 channels.** The order of start-up signals and the talk on slow buses. It sees only "yes" or "no" and may miss 1.8 V signals. Its ground is the ground of your computer through USB, and its inputs take only low voltages: never on a 19 V line.

**We manage without these so far**

An oscilloscope (ripple, switching, short voltage drops), a thermal camera (finding shorts), a board preheater and stencils (large BGA chips). If you have them, tell the agent: it will choose other points.

## Software at the desk

| For | What to look for |
|---|---|
| looking at boards | a boardview program that opens many formats and shows where a net goes. Best of all, one an agent can talk to (an MCP server): then it highlights the point itself |
| schematics | any PDF viewer; for the agent, a set of command-line utilities that pull text and pages out of a PDF |
| chips | the programs of your programmer. Get them from the maker, and check what your version can do |
| dumps | a viewer of the structure of a UEFI image, a hex editor, a program that recognises the version and state of Intel ME or AMD firmware. Open projects cover most of it |
| the service region of the chipset | the vendor's own utilities for your generation are not handed out to everyone. Whoever gets this far usually knows what they are called; without them leave the region alone |
| embedded controllers | the program of your EC programmer; for some families there is open code |
| signals | an open program for logic analysers with decoders for I2C, SPI and UART |
| after the repair | tests of memory, disk, battery, temperature and load, a keyboard test, a screen test; better on a USB stick, so that nothing has to be installed on someone else's laptop |
| drivers | the programmer and the analyser often need their own. Changing a driver can break another device: do it one at a time |

## Software for the agent and for research

- **The agent itself,** with access to files and a terminal. For repairs take a strong model: a mistake costs solder.
- **A second model from another company.** Not for work but for arguing: it finds what the first one does not see in itself.
- **Python with a couple of packages** for numbers and pictures, **git** for the history.
- **Utilities for PDF:** text, pages as pictures, the number of sheets. Datasheets and schematics are PDFs, and without this the agent is half blind. For scans, text recognition.
- **Web search and page reading** that respect the rules of a site. Some sites forbid agents: you read those yourself.
- **A component catalogue with a search by parameters,** better if an agent can query it. Replacements are checked against the datasheet.
- **A table viewer or SQLite:** numbers live in tables, not in chats.
- **A place for a private history.** Private: it will hold other people's boards.

**Where to get it.** Makers' sites and the pages of open projects. Programs from file-sharing sites often carry malware: run them in an isolated environment, not on the computer where your dumps live. The agent downloads and installs only after your yes.

---

<a id="ru"></a>

# 🇷🇺 Оборудование и софт

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

По назначению, а не списком моделей: кто понимает, тот поймёт, что искать. Наш собственный набор — в [мастерской](WORKSHOP.md#ru).

## Оборудование

**Хватит, чтобы начать**

| Что | Зачем | Чему не верить |
|---|---|---|
| приличный мультиметр с прозвонкой и режимом диода | девять точек из десяти | писк не доказывает, что дорожка цела; около нуля ом вычитать щупы |
| острые щупы, иглы, крючки-зажимы | детали по полмиллиметра | крючок слетает от одного неловкого движения |
| паяльник с тонкими жалами и термовоздушная станция | снять и поставить деталь | температура на экране — не температура платы |
| хороший флюс, тонкий припой, оплётка, спирт | половина качества пайки | |
| программатор с клипсой и переходниками, **в том числе на 1,8 В** | прочитать и записать BIOS | до подключения к плате измерить линии, пока он читает ненужный чип: питание бывает 3,3 В, а линии данных 5 В |
| телефон с хорошей камерой | агент видит плату только на ваших фото | снимать строго сверху, без вспышки |
| подходящие блоки питания | здоровая плата с чужим блоком выглядит мёртвой | напряжение, разъём и полярность как у родного, мощность не ниже |
| тонкий провод для перемычек и паяльная маска | восстановить сорванные дорожки и площадки | |
| вытяжка, очки, антистатический коврик и браслет | дым флюса, отлетевшие детали, статика | браслет — для работы с платой без питания |
| негорючее место для литиевых батарей | повреждённая при снятии батарея может загореться позже | не на столе рядом с собой |

**Сильно помогает**

- **Лабораторный блок с ограничением тока.** Показывает, сколько берёт плата, и помогает найти замыкание по нагреву. Без ограничения он только жжёт. Завести его до первой замены силового ключа: первое включение после неё безопаснее с пределом тока.
- **Термопинцет.** Мелочь и флешки снимаются, не грея соседей.
- **Микроскоп.** Мелочь и трещины глазом не видно. С камерой их увидел бы и агент.
- **Проходной измеритель Type-C.** Видно, договорились ли блок и ноутбук о напряжении. Ток он не ограничивает и ничего не защищает.
- **Тестер деталей с щупами-пинцетом:** номинал детали без маркировки, снятой с платы.
- **Доноры.** Живая плата той же модели рядом с больной полезнее таблиц.
- **Программатор мультиконтроллеров,** если часто приходят клавиатуры и EC.
- **Недорогой логический анализатор на 8 каналов.** Порядок сигналов запуска и разговор на медленных шинах. Видит только «есть» или «нет» и может не заметить сигналы 1,8 В. Его земля через USB соединена с землёй компьютера, а входы рассчитаны на низкое напряжение: на линии 19 В не подключать.

**Без этого мы пока обходимся**

Осциллограф (пульсации, ШИМ, просадки), тепловизор (поиск замыканий), нижний подогрев и трафареты (большие BGA). Есть — скажите агенту: он выберет другие точки.

## Софт у стола

| Для чего | Что искать |
|---|---|
| смотреть плату | просмотрщик бордвью, который открывает много форматов и показывает, куда идёт цепь. Лучше всего такой, с которым умеет говорить агент (сервер MCP): тогда точку подсвечивает он сам |
| схемы | любой просмотр PDF; агенту — набор утилит командной строки, которые достают из PDF текст и страницы |
| микросхемы | программы вашего программатора. Брать у производителя и смотреть, что умеет ваша версия |
| дампы | просмотр строения образа UEFI, hex-редактор, программа, которая узнаёт версию и состояние Intel ME или прошивок AMD. Большую часть закрывают открытые проекты |
| служебная область чипсета | фирменные утилиты под своё поколение всем подряд не раздают. Кто до этого дошёл, обычно знает, как они называются; без них область не трогать |
| мультиконтроллеры | программа вашего программатора EC; для части семейств есть открытый код |
| сигналы | открытая программа для логических анализаторов с разбором I2C, SPI и UART |
| после ремонта | тесты памяти, диска, батареи, температуры и нагрузки, проверка клавиатуры и экрана; лучше с флешки, чтобы ничего не ставить на чужой ноутбук |
| драйверы | программатору и анализатору часто нужен свой. Замена драйвера может сломать другой прибор: менять по одному |

## Софт агенту и для исследований

- **Сам агент** с доступом к файлам и терминалу. Для ремонта брать сильную модель: ошибка стоит пайки.
- **Вторая модель другой компании.** Не для работы, а для спора: она находит то, чего первая у себя не видит.
- **Python с парой пакетов** для чисел и картинок, **git** для истории.
- **Утилиты для PDF:** текст, страницы картинками, число листов. Даташиты и схемы — это PDF, и без них агент наполовину слеп. Для сканов — распознавание текста.
- **Веб-поиск и чтение страниц** с уважением к правилам сайта. Часть сайтов запрещает агентов: их читаете вы.
- **Каталог микросхем с поиском по параметрам,** лучше такой, который умеет спрашивать агент. Замену сверять по даташиту.
- **Просмотр таблиц или SQLite:** числа живут в таблицах, а не в переписке.
- **Место для личной истории.** Именно личной: там будут чужие платы.

**Где брать.** Сайты производителей и страницы открытых проектов. Программы с файловых свалок часто приходят с пассажиром: запускать их в изолированной среде, а не на компьютере с вашими дампами. Агент качает и ставит только после вашего «да».
