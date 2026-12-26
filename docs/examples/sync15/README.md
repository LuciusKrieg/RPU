# RPU-D1 synchronization interface • sheet 15

[Electrical schematic, A3](ДЕМО.468153.015Э3.pdf) · [Parts list, A4](ДЕМО.468153.015ПЭ3.pdf) · [Editable drawing](ДЕМО.468153.015Э3.dxf)

The Russian sheets cover [sheet 15](../../../hardware/schematics/15_Synchronization.kicad_sch) only. The sheet numbers 03 and 15 refer to the KiCad project. U1 on sheet 03 is an external destination and is excluded from the [19-item BOM](../../../hardware/bom/sync15.csv). Read XP7 contacts by the printed pin numbers. Input pairs appear before output pairs to keep all four signal paths straight.

| Drawing | KiCad | Function |
|---|---|---|
| XP7 | J7 | JST SH header |
| DD48 | U48 | Two Schmitt input buffers |
| DD49 | U49 | A-to-B translation with DIR tied high |
| VD50 | U50 | Four-channel protection array |
| C910–C912, R600–R611 | Unchanged | Supply bypass and signal conditioning |

**Engineering draft.** No developer code or registered number was found. The provisional base ДЕМО.468153.015 uses [class 468153](https://prilan.ru/eskd/46/468/4681/46815/) for digital signal conversion preserving the code. Replace BASE in draw.py with an approved designation before formal release. See [engineering notes](../../architecture/SYNC15.md) for open checks and manufacturer documents. The VD50 circuit follows [TI SLVSBO7O, Fig. 6-2](../../Texas_Instruments/TPD6E05U06/TPD6E05U06.pdf#page=11).

## Rebuild

Run from the repository root with KiCad CLI, gost-drafting, ezdxf and GOST type B installed.

```sh
~/.local/share/codex-gost/venv/bin/python docs/examples/sync15/draw.py
```

The script exports the current hierarchy to temporary XML, runs the project synchronization test, compares the drawn wire connections with 63 local pin records and four FPGA endpoints, checks the parts list and audits the DXF. Changes to component assignments or topology require a drawing review. The DXF uses millimetres and references gosttypeb.ttf. The PDFs embed the font.
