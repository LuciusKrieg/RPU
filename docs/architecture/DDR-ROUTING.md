# DDR3L routing and controller contract

> [Текущая плата и питание DDR3L](DDR-POWER.md) · [Карта 32 цепей](../validation/ddr-power/flyby.html) · [Размещение](../validation/ddr-power/placement.html). Ниже сохранены результаты предыдущего этапа.

> Состояние после размещения отражено в [отчёте по выходам BGA и первым маршрутам](BGA-FANOUT.md). [Карта этапа BGA](../validation/fanout/placement.html) учитывает перенос 81 компонента. Ниже сохранены исходные требования и результаты до трассировки.

[Лист 05](DDR05.md) — подключение и цепи терминации реализованы. Проверка SI, питания и временных параметров открыта.

Baseline is two **MT41K256M16TW-107:P**, each 256M × 16 = 4 Gbit = 512 MiB. Together they form one x32, 1-GiB rank; they do not form two ranks. Official Micron catalog lists the commercial part as production, 1.35 V, 1866 MT/s speed bin, 96-ball TW 8 × 14 × 1.2 mm. Actual purchase availability is not a stock guarantee. Manufacturer-authored `4Gb_DDR3L.pdf`, Rev R 09/18, Fig 7 p18 and Fig13 p28 were accessed through a mirror; binary provenance must be locked before release.

Mapping: U2 DQ0..15 → PS DQ0..15, LDQS/UDQS → lanes0/1, LDM/UDM → DM0/1; U3 DQ0..15 → PS DQ16..31, LDQS/UDQS → lanes2/3, LDM/UDM → DM2/3. All A0..14, BA0..2, RAS_B/CAS_B/WE_B, CS_B, CKE, ODT, RESET_B and CK_P/N retain direct names. No data-bit or byte-lane swaps. Database and exported netlist must agree before any swap is introduced.

Proposed initial data rate: 800 MT/s (400 MHz clock); consider 1066 MT/s only after controller and SI review. Memory maximum speed grade is not the Zynq board's rated speed. Geometry is 15 row bits, 10 column bits, 8 internal banks per x16 device. Check CL/CWL, tRCD, tRP, tRAS, tRC, tRFC, tFAW, tRRD, tWR, tWTR, tRTP and refresh mode against the exact low-frequency timing bin. Do not use the part's CL13-at-1866 setting at every lower rate. Controller configuration is deferred along with Vivado by the owner, not validated.

VDD/VDDQ and VCCO_DDR share nominal 1.35 V; VREFDQ/VREFCA and PS DDR VREF0/1 need a low-noise half-supply reference, nominal 0.675 V. VTT is also nominal 0.675 V but is a **separate source/sink termination output**, not a load to place on the quiet VREF pin. U33 supplies both nets. R500–R524 terminate CA and CK. Micron ZQ pins each use 240 Ω ±1% to GND (Table4 pp21–22, Table39 p68). PS VRP pulls down and VRN pulls up: selected 80.6 Ω ±1% follows the ADI SOM sheet5, consistent with UG933 Table5-2 nominal80 Ω for a 40-ohm study. Rev R Fig13's Ø0.42 SMD opening is reproduced by the audited local footprint.

Route each DQ/DM group with its own DQS pair; retain byte group membership and DQS polarity. Use deliberate CA/CK fly-by topology and model stubs/loads. Derive total flight time as package delay + board delay + memory package delay. Match **time**, not just geometric length. Training offsets depend on DQS-to-CK and board flight time; do not copy delays from Pluto or another PCB. DDR power/ground escapes and local capacitors compete with signal-via space.

Requirements before length limits: chosen manufacturer stack and impedance, package trace lengths, Micron/AMD IBIS models, controller timing at selected rate, topology and termination simulation. UG933 v1.13.1 Ch5 DDR/PS signaling, DS187 v1.21 DDR timing and Micron RevR timing tables are the primary constraints. No invented ±0.1 mm tolerance is supplied.

At 800 MT/s × 4 B = 3.2 GB/s theoretical DDR payload. Concurrent host-connected raw RX/TX requires approximately 983.04 MB/s in DDR traffic if each direction is written and read once, before ARM traffic, refresh, burst and arbitration losses. This needs measured bandwidth; 61.44 MSPS cannot be streamed raw through USB2. The x32 layout appears geometrically possible within the current envelope, but 3 BGA placement alone does not prove escape, termination/PDN or SI feasibility.
