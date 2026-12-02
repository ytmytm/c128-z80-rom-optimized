# Performance

The ROM improves **terminal editing much more than ordinary character output**. Against the original Commodore ROM, the 16 KiB VDC test inserts a character in 6,358.8 instead of 28,316.4 CIA cycles (**4.45× throughput**) and scrolls in 14,070.2 instead of 19,925.6 cycles (**1.42×**). The complete stock CP/M BDOS print workload saves **1.55%**. The different workloads and baselines are identified below.

The companion [technical comparison](changes.md) shows the original and replacement instructions side by side, with T-state comments and an explanation of every shipped change.

Percentages are **time/cycle reductions**, `(original − optimized) / original × 100`. A **time factor** is `optimized / original`: 1.000 is unchanged and lower is faster. A **throughput factor** is `original / optimized`: higher is faster. These quantities should not all be called “percent faster.”

## Complete console path: original vs optimized ROM

The primary baseline is the **unmodified official Commodore CP/M 3.0 May 1987 disk** (`stock-1987.d64`, disk 622-3282252), with original 318020-05 U35. The compared run uses exactly the same OS, drive, firmware and guest, replacing only the Z80 ROM window. This measures the ROM contribution independently of disk-BIOS improvements.

VICE **3.8 SVN r44935**, PAL C128, 80-column VDC, pinned 1571 ROM 310654-05 for D64/D71 and 1581 ROM 318045-02 for D81. Values are emulated VICE stopwatch cycles, not host elapsed time or nominal Z80 instruction T-states. `make benchmark` reproduces the pairs. [Raw results and hashes](results/benchmark.json)

The first timed section prints 1,024 X characters through BDOS function 2. It includes the resulting screen behavior, dispatch and cursor handling. The second section combines ESC positioning, insert character, clear line, insert/delete line, bottom-row LF scrolling and screen clear. It is a mixed terminal workload, **not an isolated scroll benchmark**. File opening and record verification occur before timing. Each pair is a fresh boot; these are neither cached disk benchmarks nor claims of faster file transfer. The guest sets the multi-record count to one before sequential reads.

| OS fixture | 1,024-character cycles, original → optimized | Fewer cycles | Mixed terminal cycles, original → optimized | Fewer cycles |
| --- | --- | --- | --- | --- |
| stock-1987.d64 | 3,837,632 → 3,778,228 | 1.55% | 261,723 → 145,654 | 44.35% |
| stock-1581.d81 | 3,840,748 → 3,783,468 | 1.49% | 263,176 → 146,166 | 44.46% |
| zpm.d81 | 3,270,633 → 3,213,446 | 1.75% | 243,614 → 127,000 | 47.87% |
| fastcpm.d71 | 2,243,350 → 2,199,494 | 1.95% | 194,986 → 98,127 | 49.67% |
| stock-1985.d64 | 3,837,955 → 3,777,946 | 1.56% | 261,849 → 144,775 | 44.71% |
| stock-german-1986.d64 | 3,838,237 → 3,777,653 | 1.58% | 261,141 → 146,062 | 44.07% |
| integrated.d71 | 1,732,359 → 1,685,453 | 2.71% | 175,660 → 81,261 | 53.74% |

The additional FastCPM, ZPM and integrated rows are secondary compatibility/performance baselines. Their faster disk BIOSes are not attributed to this ROM patch. The headline stock May 1987 result is 1.55% fewer console cycles and 44.35% fewer mixed-terminal cycles, or approximately 1.016× and 1.797× throughput for those workloads respectively. Program speed depends on time spent in the affected terminal services.

## Individual VDC operations: Z64K

Z64K v3 JAR SHA-256 `2bbb8276ae1580bf42c0649d3102600c42ed7ea10e17eca5c4f4036a7ccbe0a4`, PAL C128, 80 columns, FastCPM booted from the generated 1581 D81. Each cell below is the mean of 32 calls, measured with the guest CIA2 timer. It includes BDOS dispatch, cursor handling and final-row clearing, with interrupts enabled. The original and optimized canonical 318020-05 ROMs use identical workloads. These are secondary FastCPM measurements, not official stock-system headline figures. Interrupt phase and device READY waits cause small run-to-run variation.

### 16 KiB VDC

| Operation | Original cycles | Optimized cycles | Fewer cycles | Time factor | Throughput |
| --- | ---: | ---: | ---: | ---: | ---: |
| ESC T — clear line tail | 4,704.9 | 4,443.5 | 5.56% | 0.944 | 1.06× |
| ESC Y — clear user screen | 19,561.7 | 18,265.8 | 6.62% | 0.934 | 1.07× |
| ESC R — delete line (row 10) | 15,901.7 | 11,777.3 | 25.94% | 0.741 | 1.35× |
| ESC E — insert line (row 10) | 27,492.1 | 22,667.2 | 17.55% | 0.825 | 1.21× |
| LF — scroll at bottom row | 19,925.6 | 14,070.2 | 29.39% | 0.706 | 1.42× |
| ESC Q — insert character (column 7) | 28,316.4 | 6,358.8 | 77.54% | 0.225 | 4.45× |
| **Six-command sum** | **115,902.4** | **77,582.9** | **33.06%** | **0.669** | **1.49×** |

### 64 KiB VDC

| Operation | Original cycles | Optimized cycles | Fewer cycles | Time factor | Throughput |
| --- | ---: | ---: | ---: | ---: | ---: |
| ESC T — clear line tail | 4,673.9 | 4,360.6 | 6.70% | 0.933 | 1.07× |
| ESC Y — clear user screen | 19,631.7 | 18,121.1 | 7.69% | 0.923 | 1.08× |
| ESC R — delete line (row 10) | 15,836.6 | 11,676.9 | 26.27% | 0.737 | 1.36× |
| ESC E — insert line (row 10) | 27,444.8 | 22,808.2 | 16.89% | 0.831 | 1.20× |
| LF — scroll at bottom row | 19,703.0 | 14,158.5 | 28.14% | 0.719 | 1.39× |
| ESC Q — insert character (column 7) | 28,188.9 | 6,249.0 | 77.83% | 0.222 | 4.51× |
| **Six-command sum** | **115,478.9** | **77,374.3** | **33.00%** | **0.670** | **1.49×** |

The sum includes one mean call to each of the six listed operations. It is an equally weighted synthetic mix, not a prediction for every application. The original columns use the unmodified 318020-05 ROM; the OS remains FastCPM for both columns.

ESC T clears the line tail; ESC Y clears the user screen; ESC R deletes a line; ESC E inserts a line; LF at the bottom scrolls; ESC Q inserts a character. The original insert-character test explicitly expects its known misplaced attribute. The optimized ROM preserves the intended shifted attributes, so that comparison includes a correctness fix.

[16 KiB original](results/vdc-original-16.json) · [16 KiB optimized](results/vdc-optimized-16.json) · [64 KiB original](results/vdc-original-64.json) · [64 KiB optimized](results/vdc-optimized-64.json)

`make benchmark-z64k Z64K_JAR=...` recreates these reports plus screenshots in `build/`. Raw planar/interleaved-copy experiments are retained in the reports for research; neither experimental layout is shipped. Physical VDC timing has not been measured. Historical incremental comparisons in [z80-rom.md](z80-rom.md) retain their older BIOS and previous-patch baselines and must not be added to these gains.
