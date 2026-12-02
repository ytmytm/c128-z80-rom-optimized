# C128 Z80 ROM Optimized

[![Build ROMs and release](https://github.com/ytmytm/c128-z80-rom-optimized/actions/workflows/continuous-integration.yml/badge.svg)](https://github.com/ytmytm/c128-z80-rom-optimized/actions/workflows/continuous-integration.yml) · [Download release ROMs](https://github.com/ytmytm/c128-z80-rom-optimized/releases/latest)

Faster 80-column CP/M terminal services in the original Commodore 128 Z80 ROM, with the original reset, loader and public interface preserved. These changes work with existing CP/M disks; rebuilding the operating system is unnecessary.

The release provides **25 regional ROM images: fourteen 16 KiB U35 images and eleven 32 KiB combined U32 images**. Select the socket, language and revision matching your machine. The filename retains the source part number; [the catalogue](docs/rom-catalogue.md) links every input and records the one excluded dump. Only the embedded 4 KiB Z80 region changes. The editor, native KERNAL, C64 ROM and regional behavior outside that window retain their original bytes.

## What gets faster

The largest gains are in **editing and scrolling on the 80-column VDC screen**. Existing programs benefit through the CP/M terminal interface:

| Workload | Measured reduction in cycles | Throughput vs. original ROM |
| --- | ---: | ---: |
| Print 1,024 characters through BDOS, official May 1987 CP/M | **1.55%** | **1.016×** |
| Mixed terminal editing, same official CP/M | **44%** | **1.80×** |
| Clear user screen, VDC 16/64 KiB | **6.62–7.69%** | **1.07–1.08×** |
| Scroll up one line, VDC 16/64 KiB | **28–29%** | **1.39–1.42×** |
| Delete line, VDC 16/64 KiB | **25–26%** | **1.35–1.36×** |
| Insert line, VDC 16/64 KiB | **16–17%** | **1.20–1.21×** |
| Insert character, VDC 16/64 KiB | **77%** | **4.45–4.51×** |

[Performance report: cycles before/after, time factors and reproduction](docs/performance.md) · [Technical changes: original/optimized code side by side, instruction cycles and explanations](docs/changes.md) · [Experiments not shipped and why](docs/changes.md#experiments-not-shipped-and-failed-assumptions)

Every comparison uses the unmodified Commodore ROM as its baseline. The first two rows use official CP/M in VICE; the individual VDC commands use FastCPM in Z64K, averaging 32 calls. The ranges cover the two VDC memory configurations, not all cursor positions. These are terminal workload gains; they do not imply the same gain for computation or disk I/O.

## Build and release

On Linux, install a C/C++ toolchain, make, GNU binutils (objcopy), Python 3 and ncurses development headers. Pasmo 0.5.3, RunCPM and ctools sources, the original MAC assembler, reference ROMs and test disks are included. Building needs no sibling checkout or network access.

```sh
make help
make                 # public ROMs and optional private 64 KiB image
make verify          # reconstruct original sources; check unchanged bytes and ABI
make test            # 175 ROM/OS compatibility cases, requires x128
make release         # public ZIP, requires a matching successful compatibility report
```

GitHub Actions builds and verifies the public ROMs on pushes to `main` and pull requests. It runs the complete compatibility matrix, detailed runtime checks, and Z64K VDC tests using the hash-pinned emulator download. Tags such as `v0.1.0` publish the verified 16/32 KiB binaries, manifest, SHA-256 sums and ZIP automatically. Private inputs are absent from CI, and neither private outputs nor quarantined images enter its release artifact.

Public binaries, source mapping and SHA-256 sums are in `build/public/`; the ZIP is in `build/release/`. A 16 KiB image is a U35 replacement, and a 32 KiB image is a combined ROM for the corresponding U32 machine. These are raw chip contents; choose the layout appropriate to the board or ROM adapter. No 64 KiB image is published.

If `private-roms/C128-kernal-mine-64k.BIN` exists, `make` also builds `build/private/C128-private-dual-bank-Z80-optimized-64K.bin`. Both Z80 windows are patched; every other byte is preserved. The input is hash-pinned, ignored by Git and excluded from release packaging. Override its location with `PRIVATE_ROM64=/absolute/path`. Absence of the private file is normal. `make test-private` exercises both 32 KiB halves with every OS fixture.

## Tests

Install VICE (`x128`) for compatibility and workload tests; override its path with `X128=/path/to/x128`. Stock VICE is sufficient: **no project-specific emulator patch is needed**. Boot and drive firmware are included and selected explicitly.

```sh
make benchmark
make test-runtime
make test-z64k Z64K_JAR=/path/to/Z64K.jar
make benchmark-z64k Z64K_JAR=/path/to/Z64K.jar
```

VDC correctness and timings use Z64K v3, Java 11 or later and Pillow (`python3-pil`). Obtain the emulator separately from [Z64K](https://www.z64k.com/); its JAR is an external runtime, not a sibling-project dependency. The test guest, Java instrumentation, disks and firmware are included. `make clean` removes generated files, including a JAR placed in `build/`, while retaining private inputs.

The checked matrix covers official Commodore CP/M 1985, German 1986, May 1987, the official 1581 release, FastCPM, ZPM and a frozen integrated c128-cpm disk. It boots each combination, executes a transient, verifies a file through BDOS, and checks terminal output. Detailed tests cover editing, scrolling, font construction and early-VDC short-fill recovery in both 16/64 KiB VDC configurations. A patched ROM was also confirmed working with stock CP/M on a physical C128. [Compatibility contract and evidence](docs/compatibility.md)

## Changes and sources

- Faster VDC register polling and consecutive-register writes; less work per printed character.
- Block-copy insert-character with correct attribute movement.
- Batched VDC scrolling and delete-line moves, while retaining the standard screen layout.
- Correct fill-end verification and recovery for short hardware fills.
- Compact font-initialization description makes room without changing generated glyphs.
- Build assertions preserve fixed entry addresses and the CPU-switch trampoline.

[Before/after code and cycle counts](docs/changes.md) · [Performance](docs/performance.md) · [Original source reconstruction](docs/provenance.md) · [Release notes](RELEASE-NOTES.md)

Disk-BIOS boot-device selection and RAM-disk changes are separate from these ROM optimizations. The additional integration fixture and relevant BIOS caller references are bundled in this repository; no external development checkout is required. Commodore ROMs, OS fixtures and vendored tools retain their respective copyrights; see [third-party notices](THIRD-PARTY.md).
