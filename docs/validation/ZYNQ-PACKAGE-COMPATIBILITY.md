# XC7Z010 / XC7Z020 CLG400 package comparison

Status:400-position source comparison COMPLETED; dual-device board approval NOT GIVEN. Primary assembly remains XC7Z020-1CLG400C;010 compatibility is optional.

Sources: official AMD package files for both devices, dated2012-09-18; UG865v1.9 Table1-5 and pin-compatibility/banking sections. Normalized source text and CSVs are retained. `task002/package-comparison.json` compares name, bank, memory byte group, I/O type, VCCAUX group, SLR and No-Connect columns for every position. Every coordinate in the20×20grid exists exactly once in each map.

375 positions have identical names;25 differ. The latter are bank13 I/O on020 andNC on010:

`V5 U7 V7 T9 U10 Y7 Y6 Y9 Y8 V8 W8 W10 W9 U9 U8 W11 Y11 T5 U5 Y12 Y13 V11 V10 V6 W6`

No power, ground, dedicated configuration, PS MIO or PS DDR pin-name difference was found. Matching names are traceable package-map evidence, not proof of identical behavior for every firmware/electrical condition. The files expose no further spare/unpopulated coordinate beyond their documented NC differences. Do not generate missing positions or infer additional bank13 balls.

| Resource / interface | XC7Z010 | XC7Z020 |
|---|---:|---:|
| LUT |17,600|53,200|
| Flip-flops |35,200|106,400|
| DSP48E1 |80|220|
| BRAM36 |60|140|
| CLG400 PL HR I/O |100|125|
| PS MIO |54|54|
| Dedicated DDR |x16/x32 controller options|x16/x32 controller options|
| Required baseline |Optional reduced assembly|Primary020C assembly|

Resource source: DS190 tables retained in ADR-001/reference records; exact package I/O count is independently supported by current package maps. PS DDR and MIO are not PL I/O resources. PL banks34/35 offer100 common signals; extra25 bank13 signals on020 are not needed by the proposed RF allocation, but020 remains free to use them in later revisions.

A commonPCB appears physically plausible using the common required interfaces and a worst-case020 power design, but it is **not compromise-free**:010 cannot fit the planning fabric budget; different bitstreams/FSBL/DDR settings/power characterization are required, and pin availability differs. Any010 variant needs its own configuration/power/unused-pin audit. No unconditional alternate BOM is approved, and no FPGA timing/PS validation was executed.
