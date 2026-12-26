# RPU-D1 — Radio Processing Unit Dongle

Compact Linux SDR research platform: XC7Z020 + AD9364, resident FPGA DSP blocks and runtime stream routing. External interfaces: USB-C PD and USB 2.0 / SuperSpeed (draft), RX SMA, TX SMA,1–2LEDs. Internal JTAG/UART/PPS/trigger/reference and optional microSD. No Ethernet.

**Проект на инженерной проверке. Подавать питание и заказывать плату рано.** ERC показывает 18 ошибок по питанию. Требуют проверки питание, управление портами USB5744, уровни и тайминги интерфейсов, согласование RF и компоновка. Vivado отложен.

[Трассировка QSPI и microSD](docs/architecture/BOOT-ROUTING.md) · [Карта U1–U40–J4](docs/validation/boot-routing/boot.html) · [Задержки](docs/validation/boot-routing/boot-delay.csv) · [Проверка двух CLG400](docs/validation/boot-routing/results.txt) · [Актуальное размещение](docs/validation/boot-routing/placement.html)

[FT2232HL, кварц и EEPROM](docs/architecture/FT2232.md) · [Карта JTAG и UART](docs/validation/boot-routing/ft2232.html) · [Проверки на этапе U4](docs/validation/ft2232/results.txt)

[USB3320 и ULPI](docs/architecture/ULPI.md) · [Интерактивная карта U1–U6](docs/validation/ulpi/ulpi.html) · [Текущие длины ULPI](docs/validation/boot-routing/ulpi.csv)

[Задержки FIFO](docs/architecture/FIFO-TIMING.md) · [Карта 42 линий до и после](docs/validation/fifo-timing/fifo.html) · [Медь по слоям](docs/validation/fifo-timing/FIFO.pdf) · [Проверка двух CLG400](docs/validation/fifo-timing/results.txt) · [Исходная трассировка](docs/architecture/FIFO-ROUTING.md)

[Питание FT601Q, RREF и кварц Y4](docs/architecture/FT601-POWER.md) · [Интерактивная карта U8](docs/validation/ft601/ft601.html) · [Медь и увеличенные участки](docs/validation/ft601/FT601.pdf#page=11) · [Проверка двух CLG400](docs/validation/ft601/results.txt)

[Трассировка USB 3.0 SuperSpeed](docs/architecture/USB3-ROUTING.md) · [Интерактивная карта CC1 и CC2](docs/validation/ft601/usb3.html) · [Медь и увеличенные участки](docs/validation/usb3/USB3.pdf#page=11) · [Проверка двух CLG400](docs/validation/usb3/results.txt)

[Плата в KiCad](hardware/RPU-1.kicad_pcb) · [Трассировка USB 2.0](docs/architecture/USB2-ROUTING.md) · [Интерактивная карта D+ и D−](docs/validation/ft601/usb2.html) · [Участки J3, U7, U5 и трёх портов](docs/validation/usb2/USB2.pdf#page=11) · [Проверка двух CLG400](docs/validation/usb2/results.txt)

[Питание портов PRT_CTL1–3 и защита](docs/architecture/PORT-CONTROL.md) · [Карта управления](docs/validation/port-control/ports.html) · [Участки U5 и U55–U58](docs/validation/port-control/Ports.pdf#page=11) · [Проверка двух CLG400](docs/validation/port-control/results.txt)

[Запуск USB5744](docs/architecture/HUB-CONTROL.md) · [Карта шести цепей](docs/validation/port-control/hub.html) · [Участки U5, Y1 и U54](docs/validation/hub-control/Hub-control.pdf#page=11) · [Проверка двух CLG400](docs/validation/hub-control/results.txt)

[Питание USB и PG_SYS](docs/architecture/USB-POWER.md) · [Карта шин и сигналов готовности](docs/validation/ft601/usb.html) · [10 слоёв и увеличенные участки питания USB](docs/validation/usb-power/USB-power.pdf) · [Проверка обеих CLG400](docs/validation/usb-power/results.txt)

[Дежурное питание, USB-C PD и сбросы PS](docs/architecture/AON-RESET.md) · [Карта 28 цепей](docs/validation/usb-power/standby.html) · [10 слоёв и увеличенные участки J3 и U36](docs/validation/aon-reset/AON-reset.pdf)

[Питание Zynq и SYS_5V](docs/architecture/ZYNQ-POWER.md) · [Интерактивная карта питания](docs/validation/usb-power/power.html) · [Медь на этапе питания Zynq](docs/validation/zynq-power/Zynq-power.pdf) · [Питание DDR3L, VREF и DCI](docs/architecture/DDR-POWER.md) · [DDR3L Fly-by](docs/architecture/DDR-FLYBY.md) · [Карта отдельных цепей](docs/validation/usb-power/flyby.html) · [Медь на этапе DDR](docs/validation/ddr-power/DDR-power.pdf) · [Выходы BGA и проверка двух Zynq](docs/architecture/BGA-FANOUT.md) · [Поиск компонентов на плате](docs/validation/ft2232/placement.html) · [Обе стороны в PDF](docs/validation/zynq-power/placement.pdf) · [Компоновка, зазоры и результаты DRC](docs/architecture/PCB-PLAN.md)

[Корневой лист A2](docs/validation/root/Root.pdf) · [Актуальная схема, 17 страниц](docs/validation/port-control/RPU-D1.pdf) · [Проверка соединений и разбор ERC](docs/architecture/ROOT.md) · [Цепи и контакты](docs/validation/port-control/connections.csv)

В PDF всей схемы показана текущая иерархия. Отдельные PDF ниже относятся к этапам разработки узлов.

[USB-C PD](docs/architecture/USB-PD.md) и [лист 13](docs/architecture/POWER-PD.md) соединены через PD_VSNK и PDO2_N. [Схема питания](docs/validation/port-control/RPU-D1.pdf#page=15) · [Бюджет](docs/validation/port-control/budget.csv). Предложен профиль 15 В / 2 А. При 5 В доступна только дежурная часть. Защита и отключение при потере контракта требуют доработки. Не подавать питание.

[Опорная частота AD9364](docs/architecture/CLOCK09.md) · [Схема 09](docs/validation/clock09/Clocking.pdf) · [BOM](hardware/bom/clock09.csv) · [Расчёт уровней](docs/validation/clock09/model.txt)

[Цифровой интерфейс AD9364](docs/architecture/DIGITAL06.md) · [Схема 06](docs/validation/digital06/AD9364-Digital.pdf) · [XC7Z010 и XC7Z020 в CLG400](docs/validation/digital06/compatibility.csv) · [BOM](hardware/bom/digital06.csv)

[Радиотракт AD9364, 70 МГц – 2 ГГц](docs/architecture/RF07.md) · [Схема 07](docs/validation/rf07/AD9364-RF.pdf) · [Расчёт](docs/validation/rf07/model.csv) · [BOM](hardware/bom/rf07.csv)

[Питание AD9364](docs/architecture/RF08.md) · [Схема 08](docs/validation/rf08/AD9364-Power.pdf) · [BOM](hardware/bom/rf08.csv)

[QSPI и microSD](docs/architecture/BOOT12.md) · [Схема загрузочной памяти](docs/validation/boot12/Boot-Storage.pdf) · [BOM](hardware/bom/boot12.csv)

[JTAG, UART1 и индикация](docs/architecture/DEBUG14.md) · [Схема 14 для XC7Z020](docs/validation/ft2232/Debug.pdf) · [Для XC7Z010](docs/validation/ft2232/Debug-010.pdf) · [FT2232HL на листе 10](docs/validation/ft2232/USB.pdf) · [BOM](hardware/bom/debug14.csv)

[Синхронизация PPS и триггера](docs/architecture/SYNC15.md) · [Схема 15](docs/validation/sync15/Synchronization.pdf) · [J7 и обе CLG400](docs/validation/sync15/matrix.csv) · [BOM](hardware/bom/sync15.csv)

[Интерфейсы PL и FT601](docs/architecture/PL03.md) · [Лист 03 для XC7Z020](docs/validation/debug14/PL-020.pdf) · [Для XC7Z010](docs/validation/debug14/PL-010.pdf) · [Лист 10A](docs/validation/port-control/RPU-D1.pdf#page=12) · [Карта PL](docs/validation/debug14/pl.csv)

[Питание Zynq](docs/architecture/ZYNQ04.md) · [Лист 04 для XC7Z020](docs/validation/zynq04/Zynq-Power-020.pdf) · [Для XC7Z010](docs/validation/zynq04/Zynq-Power-010.pdf) · [Карта CLG400](docs/validation/zynq04/compatibility.csv) · [BOM обеих сборок](hardware/bom/zynq04.csv)

[Zynq PS](docs/architecture/PS02.md) · [Схема PS](docs/validation/ps02/Zynq-PS.pdf) · [BOM PS](hardware/bom/ps02.csv)

[DDR3L x32](docs/architecture/DDR05.md) · [Схема памяти](docs/validation/ddr05/DDR3L.pdf) · [BOM](hardware/bom/ddr05.csv)

Открыть [проект](hardware/RPU-1.kicad_pro) в KiCad 9.0.7. У корня 14 дочерних листов, в 10_USB вложены 10A_FIFO и 10B_PD. Локальные таблицы библиотек находятся в `hardware/`. На пробном контуре 108 × 76 мм размещены 634 позиции, 324 сверху и 310 снизу. Расхождений PCB со схемой нет. Пробная трассировка выполнена на 10 слоях. Выведено 583 шара U1, U2, U3 и U43. Проведены 44 линии данных DDR3L, 28 цифровых линий AD9364, 27 цепей DDR3L по Fly-by, VTT, VREF, VRP/VRN и питание памяти от выходов L20 и L27. Разведены SYS_5V, питание ядер PS и PL, AUX, PLL, XADC и банков U1 для обеих CLG400. Подключены +3V3_AON, контроль USB-C PD, U36, PS_POR_B и PS_SRST_B. Разведены U34, U35, L30, L31, +1V2_USB_HUB, +3V3_USB и +5V_USB_PROTECTED. Проверена связность PG_IO, PG_HUB и PG_SYS. У U5 разведены VBUS_DET, RESET_N, RBIAS, тактирование 25 МГц и конфигурационные подтяжки. Добавлены U54 и C336 для блокировки VBUS_DET до готовности +3V3_USB.

Разведены PRT_CTL1–3, ключи U55–U57 и контроль сброса FT601Q через U58. Номинал +3V3_USB изменён до 3,35 В. Требуется проверить распознавание перегрузки при запуске, очередность подачи питания и обратные токи на стенде.

Пары USB 2.0 соединяют обе ориентации J3 через U7 с USB5744 и три его порта с FT601Q, USB3320 и FT2232HL. Максимальная разница длин в плоскости равна 0,133 мм. Импеданс 90 Ом требует согласования стека и проверки купона.

Разведены пары SuperSpeed от USB-C через HD3SS3212 к USB5744 для обеих ориентаций и от порта 1 хаба к FT601Q. Максимальная разница длин P и N между концами канала по плоскости платы составляет 0,052 мм. Требуется проверить импеданс на L3 около вырезов L4, переходы и работу на 5 Гбит/с.

Разведены FT_CORE, VCCIO, локальная развязка FT601Q, R203 и Y4. Номиналы C404 и C405 требуют проверки с конкретным кварцем. На U1 и U8 соединены 42 линии FIFO, включая CLK и три отвода к подтяжкам. Для обеих CLG400 проверены распиновка и связность. После выравнивания все 36 линий DATA и BE длиннее CLK. По модели PCBWay Regular №2 разброс задержек DATA и BE снизился с 274,4 до 145,5 пс, опережение CLK составляет 52,1–197,6 пс. Открыты согласование 50 Ом и DFM у PCBWay, настройка FT601Q на 66,67 МГц при 1,8 В и проверка setup/hold обоих исполнений.

Разведены USB3320 и ULPI, питание FT2232HL, кварц Y3, EEPROM U59, четыре линии JTAG и UART1. Для XC7Z010 и XC7Z020 проверены все шесть путей через U51/U52. Требуют проверки нагрузка кварца, фильтрация питания PHY/PLL, запуск отладки и работа MPSSE.

Разведены W25Q256JVFAQ, SD0, R541, подтяжки, U41 и питание памяти. JP1 выбирает QSPI (1–2) либо JTAG (2–3). Для обеих CLG400 открыта проверка задержек с учётом корпусов и целостности сигналов.

Остаются 357 неразведённых соединений и 28 нарушений DRC на J3, J5, J6. Требуются проверка стека PCBWay и временной анализ обеих сборок. Открывать проект вместе с файлом правил RPU-1.kicad_dru.

Start with [Task002 review](docs/validation/TASK-002-REPORT.md), [open issues](docs/validation/OPEN-ISSUES.md), [architecture decision](docs/decisions/ADR-002-dongle-architecture.md), [component audit](docs/validation/COMPONENT-LIBRARY-AUDIT.md), [dependencies](docs/setup/REQUIRED-DEPENDENCIES.md) and [roadmap](docs/ROADMAP.md). Original Task001 reports remain historical evidence.

## Проверка без перезаписи исторических отчётов

```sh
out=$(mktemp -d)
kicad-cli sch export netlist --format kicadxml -o "$out/current.xml" hardware/RPU-1.kicad_sch
python3 tests/validate_structure.py --netlist "$out/current.xml"
python3 tests/validate_ddr.py --netlist "$out/current.xml"
python3 tests/validate_root.py --netlist "$out/current.xml"
python3 tests/validate_zynq_variant.py --pcb-drc "$out/DRC-010.json"
kicad-cli sch erc --format json --output "$out/ERC.json" hardware/RPU-1.kicad_sch
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --output "$out/DRC.json" hardware/RPU-1.kicad_pcb
python3 scripts/placement_map.py "$out"
python3 tests/validate_placement.py --netlist "$out/current.xml" --csv "$out/placement.csv" \
  --drc "$out/DRC.json" --erc "$out/ERC.json"
python3 tests/validate_fanout.py --out "$out" --drc "$out/DRC.json" --drc-010 "$out/DRC-010.json"
python3 scripts/boot_map.py "$out"
python3 scripts/ulpi_dfm.py "$out" boot-routing
python3 scripts/ft2232_paths.py "$out"
python3 scripts/ft2232_map.py "$out"
python3 scripts/flyby_map.py "$out"
python3 scripts/zynq_power_map.py "$out"
python3 scripts/standby_map.py "$out"
python3 scripts/standby_limits.py > "$out/limits.csv"
python3 scripts/hub_control_map.py "$out"
python3 scripts/hub_limits.py > "$out/hub-limits.csv"
python3 scripts/usb_power_map.py "$out"
python3 scripts/usb_power_limits.py > "$out/usb-limits.csv"
python3 scripts/port_control_map.py "$out"
OPENBLAS_NUM_THREADS=1 python3 scripts/usb_plane_dc.py > "$out/port-dc.csv"
python3 scripts/port_limits.py "$out"
OPENBLAS_NUM_THREADS=1 python3 scripts/usb2_impedance.py > "$out/impedance.csv"
python3 scripts/usb2_map.py "$out"
OPENBLAS_NUM_THREADS=1 python3 scripts/usb3_model.py "$out"
python3 scripts/usb3_map.py "$out"
OPENBLAS_NUM_THREADS=1 python3 scripts/ft601_model.py "$out"
python3 scripts/ft601_map.py "$out"
python3 scripts/fifo_dfm.py "$out"
OPENBLAS_NUM_THREADS=1 python3 scripts/fifo_model.py "$out"
python3 tests/validate_fifo_delays.py "$out"
python3 scripts/fifo_map.py "$out"
```

[Полная проверка обеих сборок и сравнение с исходной схемой](docs/architecture/ROOT.md#повторная-проверка). Проверяйте содержимое отчётов, код возврата CLI сам по себе не подтверждает отсутствие ошибок. `scripts/sync_bga_nets.py` меняет плату и для этих проверок не требуется.

Construction scripts are not a released replay/build system; inspect before reuse. No files in the separate `sdr` workspace were modified. Licensing is pending under LICENSE-STATUS.md; copied local KiCad assets retain their upstream notices.
