<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# The workshop

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#en)

## What comes in

Mostly ordinary faults of office laptops: Dell Latitude, Vostro and Inspiron, Lenovo ThinkPad and ThinkBook, HP EliteBook and ProBook. Mainly Intel from the sixth generation on. Gaming machines are rare. Japanese ones turn up too, and that is a pleasure of its own kind: there are almost no schematics, and they are built like nothing else.

Boards somebody has gone over with a screwdriver are common. Broken SSD and Wi-Fi connectors come in almost all the time; the repairer hardly mentions them any more. Some machines are flooded. Now and then one comes after someone else's repair.

And there are donors on the shelves. What was taken from which, we deliberately do not write down.

## What we work with

| For | What |
|---|---|
| measuring | a UNI-T UT61E multimeter, a second one, BSIDE ZT101, a cheap T7 component tester with tweezer probes |
| power | a Korad 3005DS bench supply, a heap of leads for different sockets |
| looking | an RF4-7050 Pro microscope. It has no camera, so the agent sees only photos from a phone |
| soldering | an ATTEN ST-862D hot air station, a C210 iron, hot tweezers, an ultrasonic bath |
| flashing | an XGecu T48 every day, a CH341A with a 1.8 V adapter, a SUCCESSOR 50 for embedded controllers |
| listening | the cheapest logic analyser there is, 8 channels, 24 MHz |
| Type-C | a pass-through meter and that very green board with the shifted labels |

**What there is not:** an oscilloscope, a thermal camera, a board preheater, stencils. So the whole order of measurements is made for a multimeter, fingers and patience.

**About the Type-C meter.** An unknown port is first inspected and checked for a short to ground without power, and only then switched on through the meter. A couple of times a socket with a short inside began to smoke together with the plug. The meter shows what is going on, but it does not limit the current and will not save the port. We trust its volts, not its amps.

**About the analyser.** It did not get along with the usual program, so we had to write [our own recorder](../инструменты/README.md#en). On its very first working board it heard the whole conversation between the embedded controller and the charger. On ours the black wire, by the way, is not ground: check the pinout of yours before connecting it.

## The repairer's tricks

This is personal experience, not data from documents.

- **Hot tweezers,** two soldering irons in one, are the best way to take off an inductor or a flash chip without a pad underneath.
- **A working board next to the sick one** is worth more than any value from a table.
- **Windows updates the BIOS by itself,** sometimes to a version newer than the one on the maker's site. If you fixed something in the firmware, think of that at once.
- **A dump from a working laptop and a dump ready to be flashed are different things.** In the first, the Intel ME region has already been initialised on its own board.
- **Some ASUS boards start from the adapter alone** when the CMOS settings are reset. That is not a fault.
- **Case-opening sensors** can be a button, optical or magnetic. One laptop would not switch on while it lay upside down on its own lid.

## Shop talk

Working words of Russian-speaking repairers, nothing personal:

| | |
|---|---|
| *koryto*, "trough" | the bottom cover of a laptop |
| *ovoshchnoy rezhim*, "vegetable mode" | the processor is stuck at 0.4 GHz and will not speed up |
| *zhmur*, "a stiff" | a board that does not start |
| *kirpich*, "brick" | a laptop after an unlucky flash |
| *zalitik*, "a little flooded one" | a board that had liquid on it; a *tough* one had a lot |
| *donor* | a laptop nobody will fix any more, but there is something to take from it |
| *dezhurka*, "the one on duty" | the supplies that live while the laptop is off |
| *borda* | the board drawing in a program: where each part is and where each pin goes |
| *mult* | the embedded controller: keyboard, battery, switching the supplies on |
| *kolkhoz*, "collective farm" | when there is no original part and it has to work anyway |

---

<a id="ru"></a>

# 🇷🇺 Мастерская

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

## Что приходит

Чаще всего обычные поломки офисных ноутбуков: Dell Latitude, Vostro и Inspiron, Lenovo ThinkPad и ThinkBook, HP EliteBook и ProBook. В основном Intel от шестого поколения. Игровые редко. Японские тоже бывают, и это отдельное удовольствие: схем почти нет, сборка ни на кого не похожа.

Часто приходит то, по чему прошлись отвёрткой. Выломанные разъёмы SSD и Wi-Fi — почти постоянно, мастер о них уже особо и не упоминает. Бывает залитое. Изредка — после чужого ремонта.

И доноры на полках. Что с какого снято, мы нарочно не записываем.

## Чем работаем

| Для чего | Что |
|---|---|
| мерить | мультиметр UNI-T UT61E, второй BSIDE ZT101, копеечный тестер деталей T7 с щупами-пинцетом |
| питать | лабораторный блок Korad 3005DS, ворох шнуров под разные разъёмы |
| смотреть | микроскоп RF4-7050 Pro. Камеры на нём нет, так что агент видит только фото с телефона |
| паять | фен ATTEN ST-862D, паяльник C210, термопинцет, ультразвуковая ванна |
| шить | XGecu T48 каждый день, CH341A с адаптером 1,8 В, SUCCESSOR 50 для мультиконтроллеров |
| слушать | самый дешёвый логический анализатор, 8 каналов, 24 МГц |
| Type-C | проходной измеритель и та самая зелёная платка со сдвинутыми надписями |

**Чего нет:** осциллографа, тепловизора, нижнего подогрева, трафаретов. Поэтому весь порядок замеров рассчитан на мультиметр, пальцы и терпение.

**Про измеритель Type-C.** Неизвестный порт сначала осматриваем и прозваниваем на землю без питания, и только потом включаем через измеритель. Пару раз разъём с замыканием внутри начинал дымить вместе со штекером. Приборчик показывает, что происходит, но ток не ограничивает и порт не спасёт. Напряжению на нём верим, току нет.

**Про анализатор.** С обычной программой он не подружился, пришлось написать [свою запись](../инструменты/README.md#ru). Зато на первой же живой плате услышал весь разговор мультиконтроллера с зарядником. Чёрный провод у нашего, кстати, не земля: распиновку своего проверьте до подключения.

## Приёмы мастера

Это его опыт, а не данные из документов.

- **Два паяльника в одном пинцете** — лучший способ снять дроссель или флешку без площадки на брюхе.
- **Живая плата рядом** важнее любой нормы из таблицы.
- **Windows сама обновляет BIOS,** и бывает, что на версию новее, чем лежит на сайте производителя. Починили что-то в прошивке — подумайте об этом сразу.
- **Дамп с рабочего ноутбука и дамп, готовый к заливке, — разные вещи.** В первом область Intel ME уже прошла первый запуск на своей плате.
- **На некоторых ASUS старт от одного только блока** бывает, если сброшены настройки CMOS. Это не поломка.
- **Датчики вскрытия корпуса** бывают кнопкой, оптические и магнитные. Один ноутбук не включался, пока лежал вверх ногами на своей же крышке.

## Рабочий лексикон

Обычные слова мастеров, ничего личного:

| | |
|---|---|
| корыто | нижняя крышка ноутбука |
| овощной режим | процессор застрял на 0,4 ГГц и не разгоняется |
| жмур | плата, которая не стартует |
| кирпич | ноутбук после неудачной прошивки |
| залитик | залитая плата; «жёсткий залитик» — сильно залитая |
| донор | ноутбук, который чинить уже не будут, зато с него есть что снять |
| дежурка | питания, которые живут при выключенном ноутбуке |
| борда | чертёж платы в программе: где какая деталь и куда идёт каждый вывод |
| мульт | мультиконтроллер: клавиатура, батарея, включение питаний |
| колхоз | когда родного нет, а работать должно |
