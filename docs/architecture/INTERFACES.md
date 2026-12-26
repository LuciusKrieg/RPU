# RPU-D1 electrical interface contract

Status: source facts VERIFIED where cited; board integration PROPOSED/PARTIAL. Native nets, not visual adjacency, determine connectivity. See PIN-ALLOCATION.md and machine-readable endpoints.

[Корневой лист и проверка связей](ROOT.md) · [Машиночитаемые порты](sheet-contracts.json) · [Контакты по цепям](../validation/root/connections.csv)

## Radio interface

[Лист 06](DIGITAL06.md) соединяет U43 с U1 по двум 12-битным шинам CMOS DDR 1,8 В. Предложен полнодуплексный режим 1R1T с приёмом P1 и передачей P0. Для обмена портов относительно рис. 69 UG-673 требуется 0x012[D6] по UG-672, табл. 11. По UG-673, табл. 51, предел интерфейса составляет 61,44 млн комплексных отсчётов/с на направление. Проверены назначения шаров обеих сборок. Для PL → AD9364 запас по предельным уровням составляет −90 мВ при номинальном питании. Требуются проверка нагрузки и временной анализ.

| Property | CMOS baseline | LVDS alternative |
|---|---|---|
| Data | 12 single-ended pins per direction | Six differential pairs per direction |
| Timing | DATA_CLK, FB_CLK, RX_FRAME, TX_FRAME, single-ended | Four differential timing pairs |
| FPGA supply/standard | Banks34/35 1.8V / LVCMOS18 | Must re-audit HR-bank LVDS input/output and supply/termination; not “LVDS18” by assumption |
| Rate evidence | UG-673 Table 51 and AD9364 Rev C Table 1, pp. 5–6 | AD9364 RevC specifies separate LVDS timing up to245.76MHz DATA_CLK |
| Routing risk | More single-ended switching and skew | Pair skew, termination/common-mode and bank placement |

AD9364 RevC pp5–6: at1.8V CMOS, DATA_CLK period ≥16.276ns; output data delay0..1.5ns, frame delay0..1ns, TX setup≥1ns/hold≥0ns, typical load 3 pF. These are at the radio pins, not ready-to-use XDC delays. Include both board/package paths, jitter, skew, duty cycle and IDDR/ODDR/IDELAY settings before accepting61.44MSPS.

DATA_CLK goes to K17 MRCC; RX capture must use I/O registers and a suitable clock buffer. FB_CLK must derive from the transmit timing domain; drive via ODDR/appropriate clock topology. Use asynchronous FIFOs into the DSP domain, synchronized reset release, framing/PN error counters and calibration sweeps. Avoid blanket false paths that hide RF constraints. Radio samples cannot be stopped by AXIS backpressure: overflow counters and timestamps advance through lost samples. TX underrun has explicit zero-fill and event reporting.

Four-wire SPI is PS SPI0 via EMIO into1.8V bank34. RESETB, ENABLE, TXNRX, EN_AGC and SYNC_IN are separate signals. FDD and TDD RF modes are distinct from digital port multiplexing. FDD TXNRX behavior depends on ENSM configuration; never derive RX/TX port direction from a pin name alone. U44 on [sheet 08](RF08.md) gates reset with AD_POR_N. Keep V12 low until the supplies and reference clock are stable.

CMOS companion requirements from AD9364 RevC Table13: leave DATA_CLK_N H11 and RX_FRAME_N G7 open; ground FB_CLK_N G10 and TX_FRAME_N H9.

На [листе 09](CLOCK09.md) выбран TCXO Y6 40 МГц и предусмотрена внешняя опора той же частоты через TP50. U1.Y14 управляет выбором. В обеих конфигурациях C896 подключает опору к XTALN M12, XTALP M11 открыт. Амплитуду, фазовый шум и запуск предстоит измерить.

[Лист 07](RF07.md) соединяет секцию U43C с отдельными SMA J5 (RXA) и J6 (TXA). Диапазон настройки 70 МГц – 2 ГГц остаётся целью. Цепи RF_RX_P/N и RF_TX_P/N замыкаются внутри листа. Запрещён выбор TXB, оба его выхода подключены к +1V3_RF_D через перемычки 0 Ом.

## PS and DDR

MIO0/1 proposed3.3V, PL RF1.8V, DDR1.35V; no mixed-voltage direct wires. USB3320C supports3.3V ULPI I/O [DS00001792F Table2-1]. DDR is dedicated PS bank502, one x32 rank; see MEMORY.md/DDR-ROUTING.md. Do not merge quiet DDR_VREF with a high-current VTT termination output despite the same nominal0.675V.

QSPI занимает MIO1–6, SD0 — MIO40–45. На [листе 12](BOOT12.md) выбрана W25Q256JVFAQ. Проверена [связность на плате](BOOT-ROUTING.md). Уровни загрузки задают R5–R11 по 20 кОм. При отключённом питании замкнуть JP1 1–2 для QSPI либо 2–3 для JTAG. Для USB и microSD режима восстановления через JP1 нет. Адресацию Flash после тёплого сброса проверить на обеих сборках.

## USB / power / internal development

[Схема USB-C](USB-PD.md) использует USB5744, U8 FT601Q-B на P1, U6 USB3320C-EZK на P2 и U4 FT2232HL на P3. USB 2.0 PS через ULPI 60 МГц и FIFO PL через FT601 имеют разные тактовые домены. Для D+/D− целевой дифференциальный импеданс 90 Ом. Для [FIFO 32 бит](PL03.md) предусмотрены банки 34 и 35 с питанием 1,8 В и целевой частотой 66,67 МГц.

[Питание от PD](POWER-PD.md) использует STUSB4500 и отдельный выход +5V_USB_PROTECTED. Проверить ограничение тока, обратное питание и выключение при потере контракта. USB3320 получает 1,8 В на VDD18 и 3,3 В на VDDIO. VDD33 — выход внутреннего стабилизатора. Согласованное повышенное напряжение PD не подавать на VBAT и цепи 3,3 В.

[Лист 14](DEBUG14.md) соединяет U4 с JTAG банка 0 через U51 и с UART1 через U52. Встроенный JTAG включается низким уровнем ADBUS7 после настройки MPSSE. Перед внешним JTAG снять R620, перед внешним передатчиком UART снять R622. Все изменения выполнять при отключённом питании. J1.1 и J2.4 предназначены только для измерения напряжения цели. Проверить отключение при просадках.

[Лист 15](SYNC15.md) соединяет два входа и два выхода PPS/trigger с внутренним J7 через логику 1,8 ↔ 3,3 В и защиту от ЭСР. Предложены CMOS 3,3 В, нагрузка от 1 МОм и длительность каждого уровня от 1 мкс. Проверить на стенде. PPS сам по себе не синхронизирует фазу ВЧ. Внешняя опора и опциональная microSD остаются внутренними. Ethernet исключён из проекта.

[Предыдущая реализация USB2](USB-IMPLEMENTATION.md) сохранена для сравнения. Проверка SuperSpeed и перечисления USB на прототипе остаётся открытой.
