# Boot and recovery

Status: source-backed straps and internal debug implemented; QSPI device/reset/power completion OPEN.

Default MIO8..2 = `0001000` in index order: MIO8=0/MIO7=0 select3.3V banks; MIO6=0 enables PLL; MIO5=1/MIO4=0/MIO3=0 select QSPI; MIO2=0 cascades JTAG. Each uses20k as required by UG585 v1.15, Boot Mode Pin Settings Table1 (2026-02-06), and UG933 v1.13.1 p58. These seven pins are shared with runtime functions; no conflicting resistor tree is added. Keep strap stubs short, particularly MIO8 (<10mm per UG933 p58). JP1's open footprint requires an assembly solder bridge1–2 for default QSPI, or2–3 for JTAG; never bridge all three. Change with power off. The schematic symbol shows the default assembly state.

Internal J1/J2 provide JTAG and logic UART. Recovery: power off, select JTAG boot, attach an adapter that senses target VTREF, power through a qualified USB source, load a known-good DDR-init/FSBL/U-Boot image through JTAG, reprogram/verify QSPI, restore QSPI strap and cold-boot. Confirm QSPI DQ3/HOLD behavior and drive state during recovery for the selected flash. This is a documented recovery path requiring hardware/software bring-up, not a recovery test result. USB DFU depends on valid recovery software and is not assumed available after a corrupt flash.

## Preliminary 32 MiB partition proposal

All boundaries are64KiB-aligned; end addresses are exclusive. Actual image sizes and BootROM/device address behavior must be checked before defining the MTD device tree.

| Partition | Offset | Size | Intended contents |
|---|---:|---:|---|
| boot |0x00000000|8MiB| FSBL + U-Boot + PL bitstream, subject to actual7020 bitstream size |
| env-a |0x00800000|64KiB| Redundant environment A |
| env-b |0x00810000|64KiB| Redundant environment B |
| config |0x00820000|896KiB| Calibration, serial/config, rollback metadata |
| kernel-dtb |0x00900000|7MiB| Kernel and device tree |
| rootfs-runtime |0x01000000|14MiB| Compressed rootfs and RPU Runtime |
| recovery |0x01E00000|2MiB| Reserved rescue payload/config; likely too small for independent full Linux |

Total32MiB. An8MiB boot allocation provides headroom over an approximately4MiB-class7020 bitstream plus FSBL/U-Boot; measure exact build outputs before accepting it. This is a space-budget test, not an approved partition map. A second independent full-system image is not provided by this layout. Full runtime/rootfs may exceed14MiB. Options: compact initramfs with separately loaded PL image, larger audited flash (e.g.64MiB family candidate), or optional internal SD for the development root filesystem. Do not silently depend on USB to recover corrupt boot flash.

Keep initial BootROM-readable image within its verified address window. Access beyond16MiB requires tested3/4-byte addressing behavior, SFDP/driver support, warm reset handling and proper address-mode restoration. Flash QE/pull policy must be checked against the **exact orderable suffix**; a generic W25Q256 symbol does not establish those behaviors. No firmware image was built in this hardware-focused pass.
