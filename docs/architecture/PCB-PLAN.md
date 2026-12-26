# RPU-D1 / Предварительное размещение

> [QSPI и microSD](BOOT-ROUTING.md) · [Текущее размещение](../validation/boot-routing/placement.html) · [Карта памяти](../validation/boot-routing/boot.html)

> [Трассировка U6 и ULPI](ULPI.md) · [Карта U1–U6](../validation/ulpi/ulpi.html) · [Размещение на этапе U6](../validation/ulpi/placement.html)

> [Питание FT601Q, RREF и Y4](FT601-POWER.md) · [Карта U8](../validation/ft601/ft601.html) · [Размещение на этапе U8](../validation/ft601/placement.html).

> [Трассировка USB 3.0](USB3-ROUTING.md) · [Карта двух ориентаций USB-C](../validation/usb3/usb3.html) · [Размещение после USB 3.0](../validation/usb3/placement.html).

> [Трассировка USB 2.0](USB2-ROUTING.md) · [Карта D+ и D−](../validation/usb2/usb2.html) · [Размещение после переноса C317 и C405](../validation/usb2/placement.html).

> [Этап питания DDR3L](DDR-POWER.md) · [Карта 32 цепей](../validation/ddr-power/flyby.html) · [Размещение](../validation/ddr-power/placement.html). Ниже сохранены результаты предыдущего этапа.

> Состояние после размещения отражено в [отчёте по выходам BGA и первым маршрутам](BGA-FANOUT.md). [Карта этапа BGA](../validation/fanout/placement.html) учитывает перенос 81 компонента. Ниже сохранены исходные требования и результаты до трассировки.

25.12.2026 · KiCad 9.0.7 · [Плата](../../hardware/RPU-1.kicad_pcb) · [Интерактивная карта](../validation/placement/placement.html) · [Карта на двух страницах A3](../validation/placement/placement.pdf) · [Координаты](../validation/placement/placement.csv)

**Проверено (VERIFIED).** На плате размещены все 608 позиций схемы. Сверху 324, снизу 284. Учтены три DNP основной комплектации (C202, C628, C629). Сохранены восемь слоёв меди, настройки и исходные UUID U1–U3 и их 592 площадок. С исходным XML совпадают 613 цепей и 2 571 контакт. Схема изменилась только в поле посадочного места Y4. В KiCad нет расхождений PCB со схемой, замыканий и пересечений монтажных зон. Дорожек, переходов и зон меди пока нет.

**Предложено (PROPOSED).** Пробный контур 108 × 76 мм, от (94, 80) до (202, 156) мм в KiCad. На исходном эскизе 80 × 35 мм из [ADR-002](../decisions/ADR-002-dongle-architecture.md) были только три BGA. Контур расширен для размещения обоих SMA, каскадов питания, разъёмов, памяти и пассивных компонентов на двух сторонах. Минимальный размер не определён. [Исходная плата](../validation/placement/before.kicad_pcb.gz) сохранена.

Карта HTML работает локально. Введите, например, U43 или J4 и нажмите Enter. Вторая страница PDF и вид снизу в HTML отражают плату слева направо относительно вида сверху. Прямоугольники показывают габариты монтажных зон CrtYd. Точки TP показаны кругами. Цвет соответствует листу схемы, красный пунктир обозначает DNP. Координаты CSV и углы на обеих сторонах даны по исходнику KiCad в виде сверху, включая точки привязки краевых разъёмов. CSV предназначен для проверки компоновки.

## Расположение узлов

| Узел | Решение и проверка до фиксации |
|---|---|
| RF, 70 МГц – 2 ГГц | Слева J5 RX и J6 TX с шагом 14 мм, затем T1/T2 и U43. Под U43 со стороны нижнего края расположены U47 и Y6. Проверить доступ ключа к SMA, возвратный ток, геометрию 50 Ом и экранирование. |
| Zynq и DDR3L | U1 сохранил центр (X 140, Y 117,5 мм) и повёрнут с 270° до 180°. U2 в точке (X 158,5, Y 123 мм), U3 в (X 158,5, Y 112 мм), обе памяти повёрнуты на 90°. DQ0–15 идут к нижней U2, DQ16–31 к верхней U3. R500–R523 размещены с обратной стороны за U3 по направлению предполагаемой цепочки CA/CK. |
| USB | Сверху U8 FT601 с Y4 рядом с XI/XO, U5 USB5744, U9 и J3 у правого края. U6 USB3320 ниже DDR. До фиксации проверить SuperSpeed в обеих ориентациях, USB 2.0 до U4, ULPI и FIFO. |
| Питание | U10 и Q1/Q2 под J3, U23/L20 и U24/L21 ближе к правому краю. Часть вторичных DC/DC внизу, U26 и L23 с обратной стороны. Проверить горячие петли, возвраты, нагрев и связь преобразователей с опорным генератором. |
| Загрузка и отладка | U40 у U1. J4 microSD снизу у края, J1 JTAG и J2 UART сверху, J7 синхронизации слева. Проверить траекторию карты, доступ щупов, кабелей и перемычек при установленном теплоотводе. |

По координатам центров площадок KiCad среднее расстояние по прямой для 44 пар DQ, DQS± и DM сократилось с 17,96 до **9,18 мм**, максимальное с 27,12 до **13,18 мм**. Оценка не учитывает обход препятствий, переходы и задержки корпусов. Требования по длинам и временным запасам остаются открытыми по [плану DDR3L](DDR-ROUTING.md). Проверка варианта XC7Z010 охватывает схему и общую распиновку CLG400. Сборка на плате и карте соответствует XC7Z020.

## Что мешает начать трассировку

**Открыто (OPEN).** В текущих правилах минимальный сквозной переход имеет диаметр 0,50 мм и отверстие 0,30 мм. Класс Default требует 0,20 мм до соседней меди другой цепи, проект требует 0,25 мм от отверстия до меди. Для четырёх соседних площадок с шагом 0,8 мм расстояние от центра квадрата до центра площадки равно 0,8 / √2 мм. Вычитаем радиус площадки и радиус меди перехода или его отверстия.

| BGA | Ø площадки, мм | До меди, мм | До отверстия, мм | Центры квадратов над габаритами площадок B.Cu |
|---|---:|---:|---:|---:|
| U1 | 0,4000 | 0,1157 | 0,2157 | 95 из 361 |
| U2 | 0,5200 | 0,0557 | 0,1557 | 19 из 60 |
| U3 | 0,5200 | 0,0557 | 0,1557 | 20 из 60 |
| U43 | 0,3556 | 0,1379 | 0,2379 | 28 из 121 |

В каждом из четырёх корпусов такой переход в центре квадрата нарушил бы зазоры до площадок других цепей. Отдельно в последней колонке посчитаны точки, лежащие внутри габаритных прямоугольников нижних площадок. Колонка не учитывает скругления, цепи, диаметр перехода и зазоры. Это оценка плотности, а не количество нужных или допустимых отверстий. В DRC этих гипотетических переходов нет.

**Оценка для PCBWay.** В [общей таблице Standard PCB](https://www.pcbway.com/capabilities.html) указаны межпроводниковый зазор от 0,10 мм, сверление CNC от 0,15 мм и ширина кольца 0,15 мм для площадок с переходом по центру. Даже при зазоре 0,10 мм между четырьмя площадками DDR3L остаётся место под медь перехода диаметром не более 2 × (0,8 / √2 − 0,26 − 0,10) ≈ 0,411 мм. Для сравнения, отверстие 0,15 мм с кольцом 0,15 мм потребовало бы 0,45 мм. Это предварительная геометрическая оценка. Правила именно для сквозных переходов восьмислойной платы, соотношение диаметра сверления и готового отверстия, допуск совмещения и возможность сместить выходы в свободный промежуток между группами шаров нужно проверить отдельно.

До фиксации пассивных компонентов выбрать с PCBWay стек, медь, сверловку и условия контролируемого импеданса. Проверить варианты вывода из BGA и место для развязки на обратной стороне, затем один байт DDR3L, CA/CK, пары USB и тракты RF. Крепёж, размеры корпуса и тепловой контакт Zynq пока открыты. Правила проекта не ослаблялись.

## Разбор проверок

[Результаты тестов](../validation/placement/results.txt) · [ERC](../validation/placement/ERC.json) · [DRC и сопоставление со схемой](../validation/placement/DRC.json)

В ERC сохранилась [21 ошибка исходной схемы](ROOT.md), включая 18 замечаний к питанию и 3 метки управления портами USB5744. В DRC остаются 28 нарушений геометрии. Модель связности KiCad насчитывает **1 971 неразведённое соединение**. В JSON DRC выведено только 499 записей этого типа.

| Поз. | Количество | Причина и необходимая проверка |
|---|---:|---|
| J3 | 15 | Между площадками внутри USB-C 0,1500–0,1562 мм при 0,20 мм. |
| J3 | 3 | До неметаллизированных отверстий разъёма 0,2692–0,3063 мм при 0,50 мм. Эти записи copper_edge_clearance относятся к отверстиям внутри J3. |
| J5, J6 | 5 + 5 | Экраны подходят к краю вплотную, сигнал отступает на 0,10 мм при правиле 0,50 мм. Требуется согласовать обработку торца и местные ограничения. |

По [копии чертежа Amphenol 12401548E4#2A](https://s3.amazonaws.com/snapeda/datasheet/12401548E4_2A_Amphenol_ICC_-Commercial_Products-.pdf) проверены базовые размеры площадок и отверстий J3. **Допущение (ASSUMED)** для примерки края принято расстояние 4,35 мм от точки привязки J3. Нужна проверка по актуальной ревизии для точного артикула, ответной вилке и корпусу. Для [Samtec SMA-J-P-H-ST-EM1](../Samtec/sma-j-p-x-st-em1-mkt.pdf) сверена привязка краевого монтажа. Толщина в чертеже 1,57 мм, в файле PCB 1,60 мм. Совместимость с готовым стеком требует подтверждения.

## Два изменения посадочных мест

- **U5.** У исходного USB5744 маска соседних площадок перекрывалась. По [Microchip DS00001855M, рис. 11-3](../Microchip/USB5744/USB5744_DS00001855.pdf#page=44) при шаге 0,40 мм выбраны площадки 0,20 × 0,80 мм вместо 0,22 × 0,84 мм. GD и GE равны 6,07 мм, открытая площадка 4,60 × 4,60 мм. Расширение маски на 0,04 мм с каждой стороны даёт расчётную перемычку 0,12 мм. Это предложение для проверки с производителем. Трафарет и тепловые переходы требуют отдельного расчёта. [Исходная библиотечная деталь](../validation/placement/U5-before.kicad_mod.gz).
- **Y4.** В схеме FT601 отсутствовало посадочное место кварца 30 МГц. Предложен двухконтактный корпус [Abracon ABM3, стр. 3](https://abracon.com/Resonators/ABM3.pdf#page=3) размером 5 × 3,2 мм с площадками 1,9 × 2,4 мм, центры на ±2,05 мм. Назначение записано на листе 10A и в [BOM USB](../../hardware/bom/usb-sheet.csv). По [FTDI FT_001118 v1.06, §4.5](../FTDI/FT601/DS_FT600Q-FT601Q-IC-Datasheet.pdf#page=16) ориентиры составляют 30 МГц ±30 ppm, 18 пФ, 50 Ом, −40…+85 °C. В [более старой редакции](../FTDI/FT601/FT600Q_FT601Q_Datasheet.pdf#page=18) указан допуск ±20 ppm. Конкретный артикул, суммарный уход частоты, уровень возбуждения, паразитные ёмкости и C404/C405 остаются открытыми.

## Воспроизведение

[Полная проверка](ROOT.md#повторная-проверка) создаёт XML, ERC, DRC и карту во временном каталоге. Для проверки координат и расстояний нужен модуль Python `pcbnew` из KiCad 9. Для PDF открыть сгенерированный HTML и напечатать в A3 без колонтитулов. Карта содержит отдельные представления обеих сторон. Требуется инженерная проверка перед трассировкой.

---

## Архив первоначального эскиза 80 × 35 мм

Ниже сохранён ранний план с тремя BGA. Для текущего состояния используйте верхнюю часть документа.

### RPU-D1 PCB feasibility plan

Status: PRELIMINARY. Eight copper layers retained. Native board now contains a closed **80 × 35 mm study outline**, actual U1/U2/U3 audited BGA footprints and pad nets imported from the KiCad XML netlist. There are no tracks, vias, filled zones or fabrication outputs. Other subsystem boxes are drawing regions only. This is not placement completion or proof of routability.

Proposed left-to-right arrangement: two SMA launches at left; RF matching/baluns; AD9364 and quiet reference; central Zynq; two DDR3L devices adjacent to its DDR-facing escape; USB3320 and USB-C at right. PD/input protection and switchers are at the right edges. Internal debug/recovery pads stay accessible. Reserve shield attachment and enclosure contacts before routing.

U1 is rotated 270 degrees as an initial escape study, with U2/U3 beside its DDR side. Verify actual ball-bank orientation in the native board before freezing placement. Memory bodies are 8 × 14 mm and Zynq 17 × 17 mm, with significant escape/decoupling space still needed. The unplaced 2917/D-class bulk capacitor from UG933's conservative PDN baseline is a compactness risk. Deriving a smaller PDN needs impedance/current analysis, not silent capacitor deletion.

Layer allocation proposal: L1 RF/components/short signals; L2 solid GND; L3 high-speed; L4 solid GND; L5 power; L6 high-speed; L7 solid GND; L8 components/signals. Manufacturer dielectric heights, material, copper thickness, via rules and coupons remain OPEN. Existing generic board thickness is a file default, not an approved stack. No trace widths have been selected.

| Interface | Electrical target | Remaining closure |
|---|---|---|
| RF | 50 ohm single-ended | Selected connector launch, balun/matching, laminate loss to 6 GHz |
| USB D+/D− | 90 ohm differential | Connector orientation, ESD, common return, PHY routing guide |
| DDR3L | UG933 DDR3/3L 40-ohm-class SI/DCI study | Stack/package delays, IBIS, fly-by CA/CK and per-byte timing |
| RF CMOS | 1.8 V source-synchronous DDR | 61.44 MHz DATA_CLK, pin delay tuning and eye test |
| ULPI | 60 MHz source-synchronous | PHY setup/hold with package and board delays |
| LVDS alternative | Differential pair SI study | Re-audit FPGA supply/termination before replacing CMOS |

DDR DQ/DQS/DM travel by byte lane; CA/CK topology must be coherent with termination and controller training. No arbitrary mm/mil length tolerance is assigned. See DDR-ROUTING.md for timing equations and evidence gates.

Use continuous ground planes, ground-via stitching near RF/USB transitions, and no return-path cuts under interfaces. Separate switch-node geometry from RF/reference sections. Cooling through an aluminum enclosure needs an actual thermal stack and measured load test, accounting for commercial SoC 85°C maximum operating junction [DS187 v1.21 Table 2]. Eight layers alone do not solve BGA escape or heat flow.

The 80 × 35 mm target remains conditional. Required next placement evidence: add audited AD9364, PHY, QSPI, power and connectors; fit all decoupling and recovery pads; check courtyards/enclosure/launches; route representative BGA escape and DDR byte lanes before accepting the size. Ethernet is absent.
