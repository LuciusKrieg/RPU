#!/usr/bin/env python3
"""RPU-1: documentation downloader v2 (Python 3.9+, stdlib only).

Run from the RPU-1 repository: python3 download_rpu_docs_v2.py --output docs
By default existing structurally valid PDFs are kept; use --force to refresh.
Documents available only via a web portal are listed in MANUAL-DOWNLOADS.md.
A PDF signature/EOF check is not a full document or revision audit.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
from pathlib import Path
import tempfile
import time
import urllib.error
import urllib.request

# (relative filename, candidate URLs, manual landing page, note)
DOCS = [
    ("AMD/UG585_Zynq_7000_TRM.pdf", [
        "https://www.xilinx.com/support/documentation/user_guides/ug585-Zynq-7000-TRM.pdf",
        "https://docs.amd.com/v/u/en-US/ug585-Zynq-7000-TRM"],
     "https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM", "Prefer latest official revision; PDF export may require browser."),
    ("AMD/UG933_Zynq_7000_PCB.pdf", ["https://docs.amd.com/api/khub/documents/emfVNNoDnc5paYCtwGzwPg/content"], "https://docs.amd.com/v/u/en-US/ug933-Zynq-7000-PCB", ""),
    ("AMD/UG865_Zynq_7000_Pkg_Pinout.pdf", ["https://docs.amd.com/api/khub/documents/kOAtMqkVamwUDaIfCXO91A/content"], "https://docs.amd.com/v/u/en-US/ug865-Zynq-7000-Pkg-Pinout", ""),
    ("AMD/DS187_XC7Z010_XC7Z020.pdf", ["https://docs.amd.com/api/khub/documents/uaBd8Qxmf_K1~~tiVnOxrw/content", "https://docs.amd.com/v/u/en-US/ds187-XC7Z010-XC7Z020-Data-Sheet"], "https://docs.amd.com/v/u/en-US/ds187-XC7Z010-XC7Z020-Data-Sheet", "Check publication/revision against the official document page."),
    ("AMD/UG471_7Series_SelectIO.pdf", ["https://docs.amd.com/api/khub/documents/IbGcnPFe6eF19RHma_Y~IA/content"], "", ""),
    ("AMD/DS190_Zynq_7000_Overview.pdf", ["https://docs.amd.com/v/u/en-US/ds190-Zynq-7000-Overview"], "https://docs.amd.com/v/u/en-US/ds190-Zynq-7000-Overview", ""),
    ("AMD/UG908_Programming_and_Debugging.pdf", [], "https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging", "Export PDF matching Vivado version; read Programming FTDI Devices."),
    ("Analog_Devices/AD9364_Datasheet.pdf", ["https://www.analog.com/media/en/technical-documentation/data-sheets/AD9364.pdf"], "", ""),
    ("Analog_Devices/UG673_AD9364_Reference_Manual.pdf", ["https://www.analog.com/media/cn/technical-documentation/user-guides/ad9364_reference_manual_ug-673.pdf"], "https://www.analog.com/en/lp/001/integrated-rf-agile-transceiver-design-resources.html", ""),
    ("Analog_Devices/ADRV9364_Z7020_Schematic.pdf", ["https://wiki.analog.com/_media/resources/eval/user-guides/adrv936x_rfsom/adrv9364-z7020_revd-1.pdf"], "https://wiki.analog.com/resources/eval/user-guides/adrv936x_rfsom/hardware", "Check schematic title-block revision and errata."),
    ("Analog_Devices/UG672_AD9364_Register_Map.pdf", [], "https://www.analog.com/en/lp/001/integrated-rf-agile-transceiver-design-resources.html", "Download design resource package; extract UG-672."),
    ("Analog_Devices/AD936x_Documentation_Errata.pdf", [], "https://ez.analog.com/rf/wide-band-rf-transceivers/design-support/a/documents/DO26512/ad936x-documentation-changes", "HTML errata; optionally print to PDF."),
    ("FTDI/FT601/FT600Q_FT601Q_Datasheet.pdf", ["https://ftdichip.com/wp-content/uploads/2024/11/DS_FT600Q-FT601Q-IC-Datasheet.pdf"], "", ""),
    ("FTDI/FT601/AN430_FT60X_PCB_Layout.pdf", ["https://ftdichip.com/wp-content/uploads/2020/08/AN_430-FT60X-PCB-Layout-Guidelines.pdf"], "", ""),
    ("FTDI/FT601/AN412_FT600_FT601_Integration.pdf", ["https://ftdichip.com/wp-content/uploads/2020/08/AN_412_FT600_FT601-USB-Bridge-chips-Integration.pdf"], "", ""),
    ("FTDI/FT601/AN376_Xilinx_FPGA_FIFO_Master.pdf", ["https://ftdichip.com/wp-content/uploads/2020/07/AN_376-Xilinx-FPGA-FIFO-master-Programming-Guide.pdf"], "", ""),
    ("FTDI/FT2232H/FT2232H_Datasheet.pdf", ["https://ftdichip.com/wp-content/uploads/2025/11/DS_FT2232H.pdf", "https://ftdichip.com/wp-content/uploads/2024/03/DS_FT2232H.pdf"], "https://ftdichip.com/", "FT2232HL package information included."),
    ("FTDI/FT2232H/AN124_FT_PROG.pdf", ["https://www.ftdichip.com/Support/Documents/AppNotes/AN_124_User_Guide_For_FT_PROG.pdf"], "https://ftdichip.com/document/application-notes/", ""),
    ("FTDI/FT2232H/AN108_MPSSE_Command_Processor.pdf", ["https://ftdichip.com/wp-content/uploads/2020/08/AN_108_Command_Processor_for_MPSSE_and_MCU_Host_Bus_Emulation_Modes.pdf"], "", ""),
    ("FTDI/FT2232H/AN135_MPSSE_Basics.pdf", ["https://www.ftdichip.com/Documents/AppNotes/AN_135_MPSSE_Basics.pdf"], "https://ftdichip.com/document/application-notes/", ""),
    ("Microchip/USB5744/USB5744_DS00001855.pdf", ["https://ww1.microchip.com/downloads/aemDocuments/documents/UNG/ProductDocuments/DataSheets/USB5744-Data-Sheet-DS00001855.pdf"], "https://www.microchip.com/en-us/product/USB5744", ""),
    ("Microchip/USB5744/USB5744_Hardware_Design_Checklist.pdf", ["https://ww1.microchip.com/downloads/en/DeviceDoc/USB5744-Hardware-Design-Checklist-00002970A.pdf", "https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/SupportingCollateral/USB5744-Hardware-Design-Checklist-00002970A.pdf"], "", ""),
    ("Microchip/USB5744/EVB_USB5744_Schematic.pdf", ["https://ww1.microchip.com/downloads/en/DeviceDoc/EVB-USB5744_A1-sch.pdf", "https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/BoardDesignFiles/EVB-USB5744_A1-sch.pdf"], "https://www.microchip.com/en-us/development-tool/EVB-USB5744", ""),
    ("Microchip/USB5744/EVB_USB5744_User_Guide.pdf", ["https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/UserGuides/50002306B.pdf"], "", ""),
    ("Microchip/USB3320/USB3320_DS00001792.pdf", ["https://ww1.microchip.com/downloads/aemDocuments/documents/UNG/ProductDocuments/DataSheets/USB3320-Data-Sheet-DS00001792.pdf"], "https://www.microchip.com/en-us/product/USB3320", ""),
    ("Microchip/USB3320/USB3320_Hardware_Design_Checklist.pdf", ["https://ww1.microchip.com/downloads/en/DeviceDoc/USB3320-Hardware-Design-Checklist-00003003B.pdf"], "", ""),
    ("Microchip/USB3320/EVB_USB3320_Schematic.pdf", ["https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/BoardDesignFiles/evb3320.pdf"], "https://www.microchip.com/en-us/development-tool/evb-usb3320", "OrCAD, Gerber and BOM also available on EVB page."),
    ("Texas_Instruments/DP83867IR/DP83867IR_Datasheet.pdf", ["https://www.ti.com/lit/ds/symlink/dp83867ir.pdf"], "", ""),
    ("Texas_Instruments/DP83867IR/SNLA387_Ethernet_PHY_Layout_Checklist.pdf", ["https://www.ti.com/lit/pdf/SNLA387"], "", ""),
    ("Texas_Instruments/DP83867IR/SNLA246_DP83867_Troubleshooting.pdf", ["https://www.ti.com/lit/pdf/SNLA246"], "", ""),
    ("Texas_Instruments/DP83867IR/DP83867_Schematic_Checklist.pdf", [], "https://www.ti.com/product/DP83867IR", "Separate exact checklist URL not confirmed; see SNLA246 section 2.1."),
    ("Micron/MT41K256M16TW_4Gb_DDR3L_Datasheet.pdf", ["https://www.uttc.com.tw/wp-content/uploads/2025/12/4Gb-x4x8x16-DDR3L-SDRAM_Rev.-M-0815-EN_Data-sheet.pdf"], "https://www.micron.com/products/memory/dram-components/ddr3-sdram/part-catalog/part-detail/mt41k256m16tw-107-p", "Third-party mirror of Micron Rev M; verify exact ordering suffix and current revision."),
    ("Micron/TN4113_DDR3_Point_to_Point_Design.pdf", ["https://perso.esiee.fr/~poulichp/CEM/Signal_Integrity/tn4113_ddr3_point_to_point_design.pdf"], "https://www.micron.com/products/memory/dram-components/ddr3-sdram", "University-hosted copy; check revision."),
    ("Winbond/W25Q256JV_Datasheet.pdf", ["https://www.winbond.com/hq/support/documentation/downloadV2022.jsp?__locale=en&level=1&xmlPath=/support/resources/.content/item/DA00-W25Q256JV.html"], "https://www.winbond.com/hq/support/documentation/?__locale=en&category=/.categories/resources/datasheet/&family=/product/code-storage-flash/qspi-nor/index.html&line=/product/code-storage-flash/index.html&pno=W25Q256JV", "Portal may return HTML rather than PDF. Select SPI Data Sheet, not DTR."),
    ("Texas_Instruments/HD3SS3212/HD3SS3212_Datasheet.pdf", ["https://www.ti.com/lit/ds/symlink/hd3ss3212.pdf"], "", "Includes Layout Guidelines."),
    ("Texas_Instruments/HD3SS3212/SLAU785_HD3SS3212_EVM.pdf", ["https://www.ti.com/lit/ug/slau785/slau785.pdf"], "", ""),
    ("Texas_Instruments/TUSB320LAI/TUSB320LAI_Datasheet.pdf", ["https://www.ti.com/lit/ds/symlink/tusb320lai.pdf"], "", ""),
    ("Texas_Instruments/TUSB320LAI/SLLU235_TUSB320_EVM.pdf", ["https://www.ti.com/lit/pdf/SLLU235"], "https://www.ti.com/tool/TUSB320-LA-EVM", ""),
]


# v2: alternative public sources checked by document title in web search.
# Some copies are older; the source and note remain visible in the manifest.
# Do not attempt to circumvent an HTTP 403 by impersonating a browser.
ALTERNATIVES = {
    "AMD/UG585_Zynq_7000_TRM.pdf": (
        ["https://levent.tc/files/courses/soc_design/files/ug585-Zynq-7000-TRM.pdf"],
        None, "Course-hosted UG585 v1.13 (2021); AMD v1.15 is newer. Verify and replace with official latest if needed."),
    "AMD/DS190_Zynq_7000_Overview.pdf": (
        ["https://www.mouser.com/datasheet/2/903/ds190-Zynq-7000-Overview-1595492.pdf"],
        None, "Mouser-hosted Xilinx DS190 v1.11.1 (2018)."),
    "Analog_Devices/UG672_AD9364_Register_Map.pdf": (
        ["https://www.analog.com/media/cn/technical-documentation/user-guides/ad9364_register_map_reference_manual_ug-672.pdf"],
        None, "ADI official PDF, Rev 0; read published AD936x errata."),
    "FTDI/FT601/FT600Q_FT601Q_Datasheet.pdf": (
        ["https://www.mouser.com/datasheet/2/163/DS_FT600Q-FT601Q_IC_Datasheet-1078787.pdf"],
        None, "Mouser-hosted FTDI datasheet v1.05. Check latest errata and revision."),
    "FTDI/FT601/AN376_Xilinx_FPGA_FIFO_Master.pdf": (
        ["https://ftdichip.cn/Support/Documents/AppNotes/AN_376%20Xilinx%20FPGA%20FIFO%20master%20Programming%20Guide.pdf"],
        None, "FTDI regional documentation site."),
    "FTDI/FT601/AN412_FT600_FT601_Integration.pdf": (
        ["https://ftdichip.cn/Support/Documents/AppNotes/AN_412_FT600_FT601%20USB%20Bridge%20chips%20Integration.pdf",
         "https://datasheet.datasheetarchive.com/originals/crawler/ftdichip.com/47ca177981a83b8bbb5b935e6a5ed142.pdf"],
        None, "Prefer FTDI regional site; archive is a third-party copy."),
    "FTDI/FT601/AN430_FT60X_PCB_Layout.pdf": (
        [], "https://ftdichip.com/wp-content/uploads/2020/08/AN_430-FT60X-PCB-Layout-Guidelines.pdf",
        "No reliable alternate PDF found. Official server responded HTTP 403 in prior run. Download normally in browser if available; do not substitute another document."),
    "FTDI/FT2232H/FT2232H_Datasheet.pdf": (
        ["https://www.mouser.com/datasheet/2/163/DS_FT2232H-1621240.pdf"],
        None, "Mouser-hosted version 2.6. Check against v2.7/current FTDI revision before sign-off."),
    "FTDI/FT2232H/AN124_FT_PROG.pdf": (
        ["https://ftdichip.cn/Support/Documents/AppNotes/AN_124_User_Guide_For_FT_PROG.pdf"],
        None, "FTDI regional documentation site."),
    "FTDI/FT2232H/AN108_MPSSE_Command_Processor.pdf": (
        ["https://ftdichip.cn/Support/Documents/AppNotes/AN_108_Command_Processor_for_MPSSE_and_MCU_Host_Bus_Emulation_Modes.pdf",
         "https://courses.cs.washington.edu/courses/cse466/10wi/labs/l4/an108.pdf"],
        None, "Prefer FTDI regional site; university copy may be older."),
    "FTDI/FT2232H/AN135_MPSSE_Basics.pdf": (
        ["https://ftdichip.cn/Support/Documents/AppNotes/AN_135_MPSSE_Basics.pdf"],
        None, "FTDI regional documentation site."),
    "Winbond/W25Q256JV_Datasheet.pdf": (
        ["https://www.mouser.com/catalog/specsheets/Winbond%20Electronics%20Corporation_08-25-2025_W25Q256JV.pdf"],
        None, "Mouser-hosted Winbond datasheet; verify against current SPI datasheet on Winbond portal."),
}

# Keep the original paths so existing PDFs and their provenance are preserved.
# For these entries use alternative PDFs instead of repeatedly requesting
# the HTML portal or the same server which already returned HTTP 403.
DOCS = [(name, ALTERNATIVES[name][0], ALTERNATIVES[name][1] or portal or (urls[0] if urls else ""), ALTERNATIVES[name][2])
        if name in ALTERNATIVES else (name, urls, portal, note)
        for name, urls, portal, note in DOCS]

LIMIT = 150 * 1024 * 1024

def valid_pdf(path: Path) -> bool:
    try:
        if path.stat().st_size < 100:
            return False
        with path.open("rb") as f:
            if b"%PDF-" not in f.read(1024):
                return False
            f.seek(max(0, path.stat().st_size - 8192))
            return b"%%EOF" in f.read()
    except OSError:
        return False

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(256 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def download(url: str, dest: Path, timeout: float) -> str:
    req = urllib.request.Request(url, headers={
        "User-Agent": "RPU-1-documentation-downloader/1.0",
        "Accept": "application/pdf, application/octet-stream, */*;q=0.1",
    })
    tmp = None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            if response.headers.get("Content-Length", "").isdigit() and int(response.headers["Content-Length"]) > LIMIT:
                raise ValueError("File exceeds size limit")
            final_url = response.geturl()
            with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".rpu-", suffix=".part", delete=False) as out:
                tmp = Path(out.name)
                total = 0
                first = response.read(1024)
                if b"%PDF-" not in first:
                    raise ValueError("Server returned non-PDF (HTML/portal or other format)")
                out.write(first)
                total += len(first)
                while True:
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > LIMIT:
                        raise ValueError("File exceeds size limit")
                    out.write(chunk)
            if not valid_pdf(tmp):
                raise ValueError("PDF header/EOF check failed")
            tmp.replace(dest)
            return final_url
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)

def process(entry, root: Path, force: bool, timeout: float):
    name, urls, portal, note = entry
    dest = root / name
    row = {"file": name, "candidates": urls, "manual_url": portal or (urls[0] if urls else ""), "note": note, "status": "", "errors": []}
    if dest.exists() and not force:
        if valid_pdf(dest):
            row.update(status="existing", bytes=dest.stat().st_size, sha256=digest(dest),
                       source_url=None)
        else:
            row.update(status="failed", errors=["Existing file is not a valid PDF; preserved. Use --force to replace it."])
        return row
    if not urls:
        row["status"] = "manual"
        return row
    dest.parent.mkdir(parents=True, exist_ok=True)
    for url in urls:
        for attempt in range(2):
            try:
                final_url = download(url, dest, timeout)
                row.update(status="downloaded", bytes=dest.stat().st_size,
                           sha256=digest(dest), source_url=final_url, requested_url=url,
                           retrieved_at=dt.datetime.now(dt.timezone.utc).isoformat())
                return row
            except Exception as exc:
                row["errors"].append(f"{url}: {exc}")
                retry = (isinstance(exc, (TimeoutError, urllib.error.URLError, OSError))
                         and not isinstance(exc, urllib.error.HTTPError))
                if isinstance(exc, urllib.error.HTTPError):
                    retry = exc.code in (408, 429, 500, 502, 503, 504)
                if attempt == 0 and retry:
                    time.sleep(2)
                else:
                    break
    row["status"] = "failed"
    if valid_pdf(dest):
        row["preserved_existing"] = True
    return row

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--output", type=Path, default=Path("docs"), help="Destination directory (default: docs)")
    p.add_argument("--workers", type=int, default=3, help="Concurrent downloads (1–6, default 3)")
    p.add_argument("--timeout", type=float, default=45, help="Network read timeout in seconds")
    p.add_argument("--force", action="store_true", help="Refresh existing PDFs; retain old file if download fails")
    p.add_argument("--dry-run", action="store_true", help="Show planned downloads without modifying files")
    args = p.parse_args()
    if not 1 <= args.workers <= 6 or args.timeout <= 0:
        p.error("--workers must be 1–6 and --timeout positive")
    root = args.output.expanduser().resolve()
    if args.dry_run:
        for name, urls, portal, note in DOCS:
            print(f"{'AUTO' if urls else 'MANUAL':6} {root / name}")
        print(f"Total: {len(DOCS)} entries")
        return 0
    root.mkdir(parents=True, exist_ok=True)
    results = []
    # Keep known provenance for an unchanged PDF when the script is run again.
    try:
        prior = json.loads((root / "SOURCE-MANIFEST.json").read_text(encoding="utf-8"))
        previous = {r["file"]: r for r in prior.get("documents", [])}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        previous = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(process, entry, root, args.force, args.timeout): entry for entry in DOCS}
        for fut in concurrent.futures.as_completed(futures):
            entry = futures[fut]
            try:
                r = fut.result()
            except Exception as exc:
                r = dict(file=entry[0], status="failed", candidates=entry[1], manual_url=entry[2] or (entry[1][0] if entry[1] else ""), note=entry[3], errors=[str(exc)])
            if r["status"] == "existing":
                old = previous.get(r["file"], {})
                if old.get("sha256") == r.get("sha256"):
                    for key in ("source_url", "requested_url", "retrieved_at"):
                        if old.get(key):
                            r[key] = old[key]
            results.append(r)
            print(f"[{r['status'].upper():10}] {r['file']}", flush=True)
    results.sort(key=lambda r: r["file"])
    summary = {k: sum(r["status"] == k for r in results) for k in ("downloaded", "existing", "manual", "failed")}
    data = {"created_at": dt.datetime.now(dt.timezone.utc).isoformat(), "summary": summary,
            "integrity_check": "PDF header and EOF only; title, revision and technical content require independent review",
            "documents": results}
    (root / "SOURCE-MANIFEST.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manual = ["# RPU-1 — Manual downloads / failed requests", "", "Check the document number, exact part and revision. Save the verified PDF using the specified relative filename.", ""]
    for r in results:
        if r["status"] in ("failed", "manual"):
            manual += [f"- [{r['status']}] `{r['file']}`", f"  - {r['manual_url']}", f"  - {r['note']}"]
            if r.get("errors"):
                manual.append(f"  - Last error: {r['errors'][-1]}")
    if len(manual) == 4:
        manual.append("No manual items remaining.")
    (root / "MANUAL-DOWNLOADS.md").write_text("\n".join(manual) + "\n", encoding="utf-8")
    print("\nSummary:", ", ".join(f"{k}={v}" for k, v in summary.items()))
    print("Manifest:", root / "SOURCE-MANIFEST.json")
    print("Manual list:", root / "MANUAL-DOWNLOADS.md")
    return 1 if summary["failed"] or summary["manual"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
