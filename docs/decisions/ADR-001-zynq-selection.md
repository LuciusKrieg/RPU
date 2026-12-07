# ADR-001 — Zynq device and package selection

Date: 2026-12-07. Status: PROPOSED FOR ENGINEERING REVIEW.

## Decision

Use XC7Z020-1CLG400C/I as the primary device. Investigate XC7Z010-1CLG400C/I as a separate reduced-capability assembly option on the same copper. Do not market the two as equivalent and do not release an alternate BOM until the package-ball audit is complete.

## Verified comparison

| Attribute | XC7Z010 CLG400 | XC7Z020 CLG400 |
|---|---:|---:|
| LUT | 17,600 | 53,200 |
| Flip-flops | 35,200 | 106,400 |
| DSP48E1 | 80 | 220 |
| BRAM36 | 60 | 140 |
| Bonded PL HR I/O | 100 | 125 |
| PS MIO | 54 | 54 |
| PS DDR | Dedicated controller; x16/x32 design options | Same class of dedicated controller |
| Package | 400 balls, 0.8 mm pitch, 17 x 17 mm | Same outline/pitch |
| Mandatory common PL banks | 34 and 35 | 34 and 35; extra partially bonded bank 13 |

Sources: [AMD-190] v1.11.1 Tables 1/2; [AMD-865] v1.9 Table 1-6 and device banking sections pp.18–22. DS190's PS-I/O total of 128 includes dedicated DDR; it is not 128 free MIO.

## Compatibility conclusion

VERIFIED: AMD explicitly lists 7Z010 and 7Z020 in the CL400/CLG400 pin-compatible group. This conclusion is not inferred solely from package naming. AMD also warns about missing pins/NC indications and differing decoupling recommendations.

PROPOSED: a shared PCB is technically plausible using the common PS/DDR functions and common PL subset, with a supply plan sized for 7020. **Not yet verified:** every physical position, configuration pin, NC and bank supply. The exact all-ball audit and two Vivado I/O validation reports are blocking Task 002 items.

**Without functional compromises: no.** A 7010 cannot carry the proposed full fabric resource budget. It needs a separately built smaller image and reduced resident DSP/buffer resources. Reserving bank 13 also prevents using 25 additional 7020 pins for mandatory features. Physical compatibility does not mean identical power, timing closure or usable gateware.

## Interface and voltage consequences

CMOS DDR at nominal 1.8 V is the selected AD9364 proposal; it fits a common HR bank without requiring a high-speed serial transceiver. LVDS remains an alternative only after FPGA HR-bank standards/termination audit; no LVDS_18 output assumption. PS DDR3L uses 1.35 V; MIO0 3.3 V for boot flash; MIO1 1.8 V for PHYs with SD translation. Exact ball assignments remain OPEN.

## Price and availability observations

Observed 2026-12-07, not procurement quotes: DigiKey's XC7Z010-1CLG400C listing shows USD 81.34 at quantity one and zero stock, with 2027 inbound estimates. LCSC's XC7Z020-1CLG400C product listing shows USD 82.3157 at quantity one and 119 stock in the retrieved snapshot. These are different channels and snapshot times, not a controlled price comparison. Another LCSC image view reports a different 7020 price/stock, so availability must be refreshed before BOM freeze. Exact industrial-grade pricing and authorized supply chain are OPEN.

Sources: [DigiKey 7010](https://www.digikey.com/en/products/detail/amd/XC7Z010-1CLG400C/3925789), [LCSC 7020](https://www.lcsc.com/product-image/C2988113.html). No order is authorized by this document.

## Routing and alternatives

CLG400 is easier to budget than changing packages between builds; 0.8 mm BGA escape and x32 DDR still require a manufacturer-backed stack and SI review. Prefer an 8-layer study, evaluate 6 layers for cost. CLG225 would reduce available I/O and memory/peripheral freedom; it is not the selected footprint. A 7010-only design would reduce cost potential but conflicts with the runtime DSP headroom objective. Choosing a larger Zynq is outside Task 001.

## Acceptance before alternate-device support

All-ball diff, correct power/NC handling, common-pin netlist, both-device DRC/I/O validation, independent synthesis/timing reports, DDR stress test and power/thermal measurements on both assemblies. Until then only the 7020 is the implementation target.

## Task002 amendment — supersedes provisional pin compatibility and voltage paragraphs above

The complete official400-position comparison is now available:375 identical pin names and25 bank13 I/O versusNC differences; power, ground, configuration, MIO and DDR names match. See `docs/validation/task002/package-comparison.json` and the pinout CSVs. This establishes exact package-map differences, not approval of an010 assembly. XC7Z020-1CLG400C is the sole required assembly; optional010 support may not constrain it. ADR-002 changes both MIO banks to a3.3V proposal and removes Ethernet/SD translation requirements. Vivado checking is deferred at the owner's request. Full010 support remains unapproved because resources, initialization, PDN and firmware need separate validation.
