# RPU-D1 pin allocation

Status: package pin identities VERIFIED; allocation PROPOSED, physical U1 endpoints implemented. No Vivado I/O validation or RF timing closure is claimed. The owner deferred Vivado in this pass.

| Bank | Voltage proposal | Use |
|---|---|---|
| 500 | 3.3 V | QSPI, boot, PS clock/POR |
| 501 | 3.3 V | USB0 ULPI, UART1, optional SD0, USB PHY reset |
| 502 | 1.35 V | x32 dedicated DDR3L |
| PL34 | 1.8 V | Управление RF, синхронизация, выбор опоры, LED, PUDC_B, FIFO DATA 8–31, CLK, флаги и стробы |
| PL35 | 1.8 V | AD9364 CMOS DDR, FIFO DATA 0–7 и BE 0–3 |
| PL13 | 1.8 V | Питание сохранено. Все 25 сигнальных площадок оставить свободными для XC7Z010 |
| Config0 | 3.3 V | JTAG/config; CFGBVS and RSVDVCC tied to this rail |

[Лист 03](PL03.md) · [Актуальные 400 шаров](../validation/pl03/CLG400.csv) · [Назначения, направления и домены PL](../validation/debug14/pl.csv). Для обеих сборок 87 портов XDC и одна аппаратная привязка U13. Свободны 2 вывода банка 34 и 10 банка 35.

[Синхронизация](SYNC15.md) использует R14, W14, Y16 и Y17 банка 34. [Карта J7](../validation/sync15/matrix.csv) задаёт направления со стороны U1. Внешний VREF банка 34 недоступен при таком назначении R14.

[Отладка](DEBUG14.md) использует JTAG банка 0, UART1 на MIO48/49 и LED_STATUS на V15 в банке 34. [Сопоставление обеих CLG400](../validation/debug14/matrix.csv) включает конфигурацию и разъёмы J1/J2.

## AD9364 digital endpoints

| Signal | Zynq ball | Bank | AD9364 ball | Radio pin | Zynq direction |
|---|---|---|---|---|---|
| RF_RX_DATA[0] | C20 | 35 | K11 | P1_D0 | input |
| RF_RX_DATA[1] | B20 | 35 | J12 | P1_D1 | input |
| RF_RX_DATA[2] | B19 | 35 | K10 | P1_D2 | input |
| RF_RX_DATA[3] | A20 | 35 | J11 | P1_D3 | input |
| RF_RX_DATA[4] | E17 | 35 | K9 | P1_D4 | input |
| RF_RX_DATA[5] | D18 | 35 | J10 | P1_D5 | input |
| RF_RX_DATA[6] | D19 | 35 | K8 | P1_D6 | input |
| RF_RX_DATA[7] | D20 | 35 | J9 | P1_D7 | input |
| RF_RX_DATA[8] | E18 | 35 | K7 | P1_D8 | input |
| RF_RX_DATA[9] | E19 | 35 | J8 | P1_D9 | input |
| RF_RX_DATA[10] | F16 | 35 | J7 | P1_D10 | input |
| RF_RX_DATA[11] | F17 | 35 | H8 | P1_D11 | input |
| RF_TX_DATA[0] | M19 | 35 | E12 | P0_D0 | output |
| RF_TX_DATA[1] | M20 | 35 | D11 | P0_D1 | output |
| RF_TX_DATA[2] | M17 | 35 | E11 | P0_D2 | output |
| RF_TX_DATA[3] | M18 | 35 | D10 | P0_D3 | output |
| RF_TX_DATA[4] | L19 | 35 | E10 | P0_D4 | output |
| RF_TX_DATA[5] | L20 | 35 | D9 | P0_D5 | output |
| RF_TX_DATA[6] | K19 | 35 | E9 | P0_D6 | output |
| RF_TX_DATA[7] | J19 | 35 | D8 | P0_D7 | output |
| RF_TX_DATA[8] | F19 | 35 | E8 | P0_D8 | output |
| RF_TX_DATA[9] | F20 | 35 | D7 | P0_D9 | output |
| RF_TX_DATA[10] | G17 | 35 | F8 | P0_D10 | output |
| RF_TX_DATA[11] | G18 | 35 | E7 | P0_D11 | output |
| RF_DATA_CLK | K17 | 35 | G11 | DATA_CLK_P | input |
| RF_FB_CLK | H16 | 35 | F10 | FB_CLK_P | output |
| RF_RX_FRAME | L16 | 35 | G8 | RX_FRAME_P | input |
| RF_TX_FRAME | J18 | 35 | G9 | TX_FRAME_P | output |
| RF_SPI_SCK | T11 | 34 | J5 | SPI_CLK | output |
| RF_SPI_MOSI | T10 | 34 | J4 | SPI_DI | output |
| RF_SPI_MISO | T12 | 34 | L6 | SPI_DO | input |
| RF_SPI_CS_B | U12 | 34 | K6 | SPI_ENB | output |
| RF_RESET_B | V12 | 34 | K5 | RESETB via U44 AND AD_POR_N ([08](RF08.md)) | output |
| RF_ENABLE | W13 | 34 | G6 | ENABLE | output |
| RF_TXNRX | T14 | 34 | H4 | TXNRX | output |
| RF_EN_AGC | T15 | 34 | G5 | EN_AGC | output |
| RF_SYNC_IN | P14 | 34 | H5 | SYNC_IN | output |
| RF_STATUS0 | T16 | 34 | D4 | CTRL_OUT0 | input |
| RF_STATUS1 | U17 | 34 | E4 | CTRL_OUT1 | input |

На [листе 06](DIGITAL06.md) выполнены все 39 назначений для [обоих вариантов CLG400](../validation/digital06/compatibility.csv), включая сброс через U44 на листе 08. В UG-673, рис. 69 приём назначен P0, передача P1. Для проводки **RX=P1 / TX=P0** требуется Swap Ports в 0x012[D6] по UG-672, табл. 11.

SPI0 EMIO avoids the 3.3 V MIO/1.8 V RF voltage conflict. DATA_CLK uses MRCC K17 in bank35. FB_CLK is a driven source-synchronous output on H16; its clock routing still needs implementation review. No LVDS option is allowed to reuse this CMOS allocation without a new electrical/pair audit.

All 400 Zynq positions are in `hardware/pinout/xc7z020_clg400.csv`. Differential pair names and SRCC/MRCC are extracted from official AMD pin names. No official source mandates an RPU signal allocation; the status distinguishes source identity from engineering assignment.

NC/configuration exceptions: F10 is **RSVDGND: do not connect**, despite its name; N6/R6/T6 RSVDVCC pins tie to VCCO0; M6 CFGBVS ties to VCCO0 at3.3V; U13 PUDC_B ties to GND and is not RF GPIO; F11 VCCBATT is grounded for non-battery operation. PS_MIO_VREF E11 may float with no RGMII. See [sheet 04](ZYNQ04.md) for J9/J10 and the grounded VP, VN, VREFP, VREFN, DXP and DXN pins on sheet 14. Sources: UG865 v1.9 Table1-5 pp12–16, UG933 v1.13.1 Ch5.

## MIO reservations

| Function | MIO | Status |
|---|---|---|
| QSPI CS0 / IO0..3 / clock | 1 / 2..5 / 6 | Verified UG585 v1.15 MIO Programming; U40 W25Q256JVFAQ wired, boot test pending |
| USB0 | 28..39 | [ULPI U1–U6](ULPI.md) по UG585, обе CLG400. Настройка PS открыта |
| SD0 optional | 40..45 | J4 wired, internal 3.3 V only, no mechanical CD |
| UART1 TX/RX | 48/49 | UG585 v1.15, J2 и U52. Проверить настройку PS |
| USB PHY reset | 52 | [MIO52 → U6.27](ULPI.md), R112 1 кОм к GND. Проверить последовательность запуска |
| RF SPI0 + control | EMIO into bank34 | 1.8V; no direct3.3V SPI wires |

MIO register legality and controller preset are not validated. Full 400-ball package diff is under `docs/validation/task002/package-comparison.json`. 25 bank13 signals differ; no power/dedicated/PS/DDR name differences were found. This does not approve a010 assembly or bitstream.
