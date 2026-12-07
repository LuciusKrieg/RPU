# RPU-D1 hardware risk register

Task002 status: **PARTIAL / engineering review required**. Owner deferred Vivado and requested schematic/PCB focus. Do not infer hardware completion from native file readability or zero geometric DRC findings.

| ID | Severity | State | Issue / closure evidence |
|---|---|---|---|
| R01 | Critical | PARTLY CLOSED |400-ball AMD map and96-ball Micron audits exist; complete AD9364/USB/QSPI/selected power/clock library audits before population. Retain exact source binaries/hashes and assembly approvals. |
| R02 | Critical | OPEN |Reset supervisor, configuration/JTAG pulls, XADC unused-pin treatment and PS/RF safe power-down still incomplete. Verify UG470/UG480 and selected regulator/supervisor circuits. Boot straps and internal recovery access alone do not make board bootable. |
| R03 | Critical | OPEN |DDR VTT/VREF source, CA/CK termination, per-memory decoupling, reset bias and timing/controller consistency are incomplete. Use MEMORY.md/DDR-ROUTING.md; verify no byte-lane swaps. |
| R04 | High | OWNER DEFERRED |No Vivado PS validation, RF I/O timing, synthesis or post-route checks. Prepared drafts do not close this risk. Must resume before manufacturing. |
| R05 | Critical | OPEN |Single USB input must qualify current before main rails. Model combined peak15.27W exceeds nominal5V/3A. Measure/estimate actual load, choose enforceable5V limits or PD power+data source/contract. TUSB320 cannot negotiatePD. |
| R06 | High | OPEN |80×35mm footprint study is not full fit: power/decoupling, RF launches, shields, USB and recovery components are unplaced. Verify escape/topology before freezing size. |
| R07 | High | OPEN |Passive enclosure cooling and commercial SoC0–85°C junction not demonstrated. Test rail loss, hotspot/contact pressure and RF reference drift. |
| R08 | High | OPEN |61.44MSPS CMOS FDD is supported as a mode by source tables but not validated on selected pins/board. Check port swap, DDR edge delays and BIST/eye. |
| R09 | High | OPEN |QSPI suffix/package and boot address/QE/reset behavior not frozen.32MiB may fit only a compact single image, not full redundant Linux; size built artifacts. |
| R10 | High | OPEN |RF matching/baluns/clock/low-noise rails not populated; tuning range is not analog performance proof. No speculative matching values. |
| R11 | Medium | VERIFIED LIMIT |USB2 cannot transport full-rate raw SC16 stream (245.76MB/s per direction). Runtime rate admission/decimation/finite capture is mandatory. |
| R12 | Medium | OPEN |All remaining ERC errors/warnings and unrouted PCB connections are retained. No exclusions/PWR_FLAG additions to conceal missing drivers. See generated validation summary and per-sheet classification. |
| R13 | Medium | OPEN |Source archive, tool/IP tuple and project license are not fully locked. Preserve upstream notices; no publication/manufacturing release. |
| R14 | Medium | OPTIONAL |XC7Z010 support not approved;375same/25bank13NC map result does not imply functional/timing/firmware equivalence.020 baseline takes priority. |

Next hardware task must close boot/reset/power and remaining critical part libraries, complete DDR termination/PDN and audit QSPI/USB, then perform full placement feasibility. Final routing, Gerbers and orders remain outside current authorization.

USB sheet follow-up: USB5744/USB3320/FT2232HL and support circuitry are now wired. Three USB ERC errors are missing rail drivers. Close current qualification/main-load admission, hub1.2V generation, protected5V input, hub port enable/fault and USB2-only configuration/descriptor/suspend policy. The previous total power model does not include hub/debug loads. JP2..JP5 default open because default UART ADBUS2 direction conflicts with the intended JTAG TDO input; qualify MPSSE startup/isolation before bridging. See USB-IMPLEMENTATION.md and usb-sheet/RESULTS.md for evidence. This update does not close the manufacturing approval gates.
