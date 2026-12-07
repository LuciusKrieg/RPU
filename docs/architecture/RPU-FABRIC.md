# RPU-FABRIC — runtime-configurable streaming DSP

Status: PROPOSED architecture contract. Resource/frequency numbers below are ASSUMED budgets, not synthesis results. No gateware implementation or timing closure is claimed.

## Reference assessment

[RFNoC](https://files.ettus.com/manual/page_rfnoc_intro.html) separates data and control planes and represents processing as blocks and routes with runtime/build-time constraints. RPU adopts that distinction, not the RFNoC packet format, UHD compatibility or its complete routing fabric. The observed manual is UHD 4.11.0.0-0-g0d7ed3b1. Reusing implementation would require a separate resource/license review.

[Maia SDR](https://github.com/maia-sdr/maia-sdr) demonstrates useful DSP on a small Zynq platform, with FPGA, embedded server and browser components. It is an architectural/performance reference for on-device spectral processing, not evidence that arbitrary runtime graphs are already provided. Its HDL is MIT, user software MIT/Apache-2.0 and kernel component GPL-2.0; imported files would keep their own licenses.

## Data representation and stream ABI v0

- Radio ingress: signed 12-bit I and Q, sign-extended to 16 bits without implicit left-shift. Canonical SC16 sample: `TDATA[15:0]=I`, `[31:16]=Q`; little-endian memory ordering. Saturation/rounding at each format change must be specified; no wraparound overflow.
- Sample processing link: 32-bit AXI4-Stream, one complex sample per beat. Metadata is associated with sample packets; a stable `TUSER` accompanies `TVALID` during a stall. `TKEEP=0xF` for full samples. `TLAST` marks packet boundaries, not necessarily an FFT boundary.
- Proposed packet length: 1024 complex samples for DMA; detector/end-of-capture packets can be shorter. FFT block length is separately configurable within supported build-time limits.
- `TUSER` contract contains first-sample 64-bit time tag, sequence number, graph epoch, format ID and discontinuity flags. Final packed bit positions are OPEN until register/packet ABI review. Metadata is not silently discarded at a DMA boundary: a parallel descriptor ring stores it alongside sample buffers.
- FFT initially outputs complex fixed point internally with documented scaling; power/averaging produces unsigned 32-bit values with exponent/normalization metadata. A graph may connect only compatible format IDs.

AXI4-Stream is suitable for the stallable internal links; AXI4-Lite is suitable for configuration/status. This is a design choice, not a license to apply backpressure to the ADC pins.

## Resident blocks and routing

Initial build: radio interface, RX/TX CDC FIFOs, timestamp source, restricted stream router, one NCO/complex mixer, one CIC, one FIR, one FFT, power/averager, detector, recorder and two DMA directions. A single NCO/mixer can serve an RX or TX graph, not both at once unless duplicated in a future build. CIC/FIR instances advertise decimation/interpolation capabilities; DUC support may be staged after RX.

Use a sparse mux/demux network with allowed edges and registered elastic buffers, rather than a full crossbar. Routes have static capacity limits. Reject cycles, unsupported rate changes and format mismatches. Intentional fanout needs explicit independent queues; a slow diagnostic branch must not silently stall the recording branch. No combinational READY loop.

Example legal graphs after the corresponding resident blocks are implemented:

```
RX -> NCO/Mixer -> CIC -> FIR -> RX DMA
RX -> FFT -> Power -> Average -> RX DMA
RX -> NCO/Mixer -> Detector -> Event recorder -> RX DMA
TX DMA or NCO -> FIR interpolation / DUC -> TX FIFO -> TX
```

An application cannot instantiate a new block at runtime. It can select routes and parameters among compiled resources. No partial reconfiguration.

## Clock domains and timing

| Domain | Preliminary rate | Crossing policy |
|---|---:|---|
| RF capture | Source synchronous, derived from AD9364 DATA_CLK | I/O capture first; then asynchronous FIFO |
| RF TX | Derived feedback clock, rate controlled by radio | FIFO drain paced by radio; no independent free-running sample clock |
| DSP | Target 125 MHz PS FCLK | Independent of retunable RF clock; asynchronous crossings wherever relation is not proven |
| AXI memory | Target 150 MHz, 64-bit HP interfaces | Clock converter/FIFO between DSP and DMA |
| AXI-Lite | Target 100 MHz | Proper CDC request/acknowledge for RF-domain registers |
| PPS/trigger | Asynchronous external event | Input protection, synchronizer, edge capture; timestamp latency specified |

DSP target capacity is 500 MB/s for a 32-bit one-beat/clock path at 125 MHz, slightly more than twice the raw sample payload. It does not guarantee every DSP block sustains this rate. Radio retuning/sample-rate changes may stop or alter its clock; stop capture explicitly and start a new epoch on reinitialization. Reset assertion can be asynchronous; deassertion must be synchronized in every clock domain. Use Gray-pointer asynchronous FIFOs and reset handshakes, not multi-bit register sampling.

## Continuous source, overflow and TX underrun

RX ADC data arrives regardless of downstream `TREADY`. An ingress adapter always counts sample slots. FIFO capacity absorbs only finite stalls. At overflow, preserve queued old samples, drop new arrivals, count lost samples and emit a discontinuity marker/time tag before the next accepted segment. If loss count is no longer exact, set an explicit unknown-loss flag. ADC sample counter advances through drops; it must not count only AXI handshakes.

A proposed 8192-sample ingress FIFO stores 32768 bytes and covers about 133.3 us at 61.44 MSPS. It cannot cover Linux scheduling stalls. Use DMA descriptor rings prepared ahead of time; size DDR capture buffers and interrupt coalescing for bounded service latency. Export sticky overflow, frame-error, FIFO watermark, packet sequence and dropped-sample counters. Test deliberate stalls longer than the FIFO depth.

TX is also a paced sink. FIFO underrun emits defined zero samples, increments a counter and marks the burst invalid; do not repeat stale samples unnoticed. Prefill before TX enable, handle scheduled timestamps and keep RF enable policy separate from the stream graph.

## DMA and memory traffic

PROPOSED: independent RX and TX scatter/gather or cyclic DMA engines on distinct 64-bit PS HP ports, with aligned, preallocated buffer rings. Use Linux DMA API/cache synchronization; do not hand userspace arbitrary physical RAM addresses. No assumption of coherence through HP ports. Descriptor ownership and IOMMU absence must be considered in driver design.

Raw RX write + CPU/USB read is 491.52 MB/s of DDR traffic; concurrent TX producer write + DMA read adds another 491.52 MB/s. Full-duplex end-to-end total is thus approximately 983.04 MB/s before software copies, descriptors, refresh and other ARM use. x32 at 1066 MT/s has 4.264 GB/s theoretical payload, not guaranteed sustained service. Initial measured bandwidth acceptance target: at least 1.5 GB/s mixed sequential traffic with defined CPU load and zero source drops. If not achieved, reduce rates/graph admission limits rather than hiding loss.

1 GiB holds about 4.37 s of one-direction raw samples if entirely available; actual reserved capture space is smaller. A 256 MiB ring holds about 1.09 s.

## Timestamping and atomic graph changes

Use a 64-bit sample-slot counter at radio ingress plus an epoch ID; PPS captures a correspondence to an independent reference-time counter. Decimators propagate first-input-sample time and rational sample-rate ratio; FIR/FFT record group delay/window origin. A new RF rate or PLL restart creates a new epoch. PPS alone does not establish coherent RF phase between boards.

Runtime update procedure: validate graph and rate budget; stop admission at a packet boundary (or explicitly declare loss while RF continues); drain/reset affected FIFOs; write shadow routing/parameters; commit a new graph epoch atomically; restart and return status. Maintain monotonic packet sequence within each epoch. Clock changes are a separate operation, not a live router register write.

## Preliminary 7020 resource budget

| Subsystem | LUT budget | DSP48 budget | BRAM36 budget |
|---|---:|---:|---:|
| ADI radio interface + capture/TX CDC | 6000 | 0 | 12 |
| Router, adapters, metadata, AXI-Lite | 4500 | 0 | 8 |
| NCO / complex mixer | 2500 | 12 | 4 |
| CIC | 1500 | 0 | 2 |
| Time-multiplexed FIR | 4500 | 32 | 10 |
| FFT | 6000 | 24 | 24 |
| Power, averaging, detector | 2500 | 8 | 8 |
| Event capture FIFO | 1500 | 0 | 24 |
| DMA / AXI / control / timing | 5000 | 0 | 8 |
| **Planning total** | **34000** | **76** | **100** |

7020 capacity: 53200 LUT, 220 DSP48, 140 BRAM36 [AMD-190 Table 1]. Planning headroom: 19200 LUT, 144 DSP and 40 BRAM36. Budgets include CDC/recording buffers, but remain unverified. FIR arithmetic must be scheduled for its tap count and rate (e.g. 64 taps x two components at 61.44 MSPS is 7.86432 GMAC/s before decimation or symmetry). A 7010's 17600 LUT / 60 BRAM36 cannot host this budget; its build must omit blocks and reduce buffers. Synthesis, timing, power and worst-case backpressure tests are explicit gates before feature claims.


## Task002 execution status

Owner requested schematic/PCB focus and deferred Vivado. Prepared feasibility RTL/Tcl under gateware is unexecuted draft work, not synthesized resource evidence. The planning budget above is unchanged as an estimate. See gateware/vivado/README.md for prototype limitations; it does not implement the final radio interface or graph protocol.
