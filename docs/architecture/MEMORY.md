# RPU-D1 memory implementation

Two MT41K256M16TW-107:P devices, one x32 rank, 1 GiB. U2 is the lower16 bits, U3 the upper16. All 192 memory package balls were included in the symbol/pad/connectivity audit. See [DDR-ROUTING.md](DDR-ROUTING.md) and the machine-readable reports in `docs/validation/task002/`.

The schematic now contains both memory devices, direct PS connections, independent 240 Ω ZQ resistors, 80.6 Ω PS DCI calibration resistors and three10 nF VREF bypasses. Sheet 13 now supplies VTT/VREF. Sheet 05 includes proposed termination, bypass and reset bias. [Review](DDR05.md). Do not manufacture or describe this as a completed DDR circuit.

Controller frequency/geometry/timing consistency is still open; owner deferred Vivado. The proposed 800 MT/s bring-up setting is not tested on silicon. Official manufacturer timing and package documents must be retained with hashes before closing the audit for release.
