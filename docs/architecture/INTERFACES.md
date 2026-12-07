# RPU-D1 electrical interface contract

Status: source facts VERIFIED where cited; board integration PROPOSED/PARTIAL. Native nets, not visual adjacency, determine connectivity. See PIN-ALLOCATION.md and machine-readable endpoints.

## Radio interface

Baseline: 1.8 V CMOS DDR, dual-port full-duplex 1R1T, RX on P1 and TX on P0 with port-swap enabled. UG570 RevA Table48 p92 allows **61.44 MSPS complex samples** in dual-port full-duplex DDR 1R1T; two12-bit words per complex sample occupy both edges of a61.44MHz clock. That rate is an interface capability, not a timing-closure result. Default RX=P0/TX=P1 in UG570 pp103–105 differs from our proposed swapped wiring; driver/HDL configuration must agree. AD9363 Pluto wiring/settings are reference evidence, not proof for AD9364 timing or CLG400 balls.

| Property | CMOS baseline | LVDS alternative |
|---|---|---|
| Data | 12 single-ended pins per direction | Six differential pairs per direction |
| Timing | DATA_CLK, FB_CLK, RX_FRAME, TX_FRAME, single-ended | Four differential timing pairs |
| FPGA supply/standard | Banks34/35 1.8V / LVCMOS18 | Must re-audit HR-bank LVDS input/output and supply/termination; not “LVDS18” by assumption |
| Rate evidence | UG570 Table48; AD9364 RevC timing Table1 pp5–6 | AD9364 RevC specifies separate LVDS timing up to245.76MHz DATA_CLK |
| Routing risk | More single-ended switching and skew | Pair skew, termination/common-mode and bank placement |

AD9364 RevC pp5–6: at1.8V CMOS, DATA_CLK period ≥16.276ns; output data delay0..1.5ns, frame delay0..1ns, TX setup≥1ns/hold≥0ns, load condition3pF. These are at the radio pins, not ready-to-use XDC delays. Include both board/package paths, jitter, skew, duty cycle and IDDR/ODDR/IDELAY settings before accepting61.44MSPS.

DATA_CLK goes to K17 MRCC; RX capture must use I/O registers and a suitable clock buffer. FB_CLK must derive from the transmit timing domain; drive via ODDR/appropriate clock topology. Use asynchronous FIFOs into the DSP domain, synchronized reset release, framing/PN error counters and calibration sweeps. Avoid blanket false paths that hide RF constraints. Radio samples cannot be stopped by AXIS backpressure: overflow counters and timestamps advance through lost samples. TX underrun has explicit zero-fill and event reporting.

Four-wire SPI is PS SPI0 via EMIO into1.8V bank34. RESETB, ENABLE, TXNRX, EN_AGC and SYNC_IN are separate signals. FDD and TDD RF modes are distinct from digital port multiplexing. FDD TXNRX behavior depends on ENSM configuration; never derive RX/TX port direction from a pin name alone. Radio reset must remain asserted until supplies/clocks are stable; current unimplemented reset/power circuitry prevents claiming a working radio.

CMOS companion requirements from AD9364 RevC Table13: leave DATA_CLK_N H11 and RX_FRAME_N G7 open; ground FB_CLK_N G10 and TX_FRAME_N H9. External reference enters XTALN M12; XTALP M11 is open for external-clock operation. Internal40MHz low-noise reference is still an unselected component. Its coupling/amplitude/phase noise need UG570 pp14–15 and the actual oscillator data sheet. No RF matching is populated in Task002.

## PS and DDR

MIO0/1 proposed3.3V, PL RF1.8V, DDR1.35V; no mixed-voltage direct wires. USB3320C supports3.3V ULPI I/O [DS00001792F Table2-1]. DDR is dedicated PS bank502, one x32 rank; see MEMORY.md/DDR-ROUTING.md. Do not merge quiet DDR_VREF with a high-current VTT termination output despite the same nominal0.675V.

QSPI is MIO1..6. Seven20k boot resistors implement 3.3V MIO, PLL enabled, cascaded JTAG, QSPI selection; JP1 assembly bridge1–2 sets QSPI, bridge2–3 selects JTAG recovery (power off when changing). Flash is not yet populated; its exact suffix/land pattern/QE/address behavior still needs a full audit. USB recovery is not a ROM fallback.

## USB / power / internal development

One USB2 Type-C UFP feeds USB5744, then USB3320 for the SoC and FT2232HL for debug. D+/D− target90-ohm differential; ULPI60MHz is a separate parallel interface. USB2 orientation pairing, data-line ESD, VBUS sensing and passive CC attachment are now implemented on 10_USB. Current qualification and input power remain open. USB3320C-EZK is populated [DS00001792F ordering guide p69]. Its VDD18 pins use1.8V, VDDIO uses3.3V, VDD33 is a local internal regulator output. Never feed a negotiated9V VBUS into VBAT/ordinary3.3V rails; power conversion/protection must precede them. See USB-IMPLEMENTATION.md for exact circuit status.

Type-C current detection is not PD negotiation. TUSB320LAI can detect default/1.5A/3A. STUSB4500 is a candidate autonomous PD sink if the full load requires a higher contract. No controller/regulator is frozen; low-current attach/qualification must work before main SoC power, without relying on Linux.

J1 internal JTAG exposes VTREF3.3V/GND/TCK/TMS/TDI/TDO. J2 exposes GND/UART_TX/UART_RX/target3.3V sense. Sense pins are not external power inputs; adapters must not back-power unpowered domains. Required JTAG/configuration pulls and reset supervisor remain OPEN.

PPS/trigger/external reference/optional SD remain internal development options. PPS/trigger at the FPGA are1.8V; external3.3V requires qualified protection/translation. Define pulse width, loading and timing uncertainty before implementation. PPS alignment alone does not provide RF phase coherence. Ethernet and its clocks/rails are removed from the active design.
# USB sheet implementation update

The owner approved USB-C → USB5744 → USB3320 and FT2232HL. The current wiring, local-library audit, debug bridge defaults and explicit remaining power/configuration boundaries are documented in [USB-IMPLEMENTATION.md](USB-IMPLEMENTATION.md). This supersedes older direct-USB topology assumptions. The present assembly implements USB2 only; hub presence does not make the SoC interface USB3.

