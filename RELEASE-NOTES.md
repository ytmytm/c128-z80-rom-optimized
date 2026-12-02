# C128 Z80 ROM Optimized 0.1.0

First standalone release of the optimized C128 Z80 ROM, extracted from c128-cpm. The disk BIOS continues in its own project. Existing Commodore CP/M disks do not need rebuilding.

## Included improvements

- Faster VDC register polling, consecutive register writes and printable-character pointer updates.
- VDC block-copy insert-character with correct attribute movement.
- Batched scrolling and delete-line transfers, retaining the standard screen/status layout.
- Efficient fill-end checks with recovery for early-VDC incomplete fills.
- Compact font setup with byte-identical resulting glyphs.
- Assertions preserving reset, loader, dispatch entries and the fixed CPU-switch trampoline.

## Images

25 public images: 14 × 16 KiB U35 and 11 × 32 KiB U32, covering all usable kernal/complete variants in the archived Zimmers catalogue. Filenames retain regional part numbers; the manifest records source URLs and input/output SHA-256. Only the embedded 4 KiB Z80 region changes. Choose the correct socket, region and revision for the machine.

Swiss `325172-02` is excluded: its archived dump fails boot even when given the unoptimized canonical Z80. Valid Swiss revision 01 is included. The suspect raw input and diagnostic reconstruction remain available for research, outside the public release allowlist.

Optional private 64 KiB builds patch both embedded Z80 windows when the recognized local input is present. Neither that input nor its output is in Git or this release.

## Verification and performance

175 public ROM/OS combinations passed under VICE 3.8 SVN r44935, covering stock Commodore CP/M 1985, German 1986, May 1987, official 1581, FastCPM, ZPM and integrated c128-cpm. Both private ROM halves additionally passed all seven fixtures locally. Detailed VDC checks passed under Z64K v3 with 16 and 64 KiB VRAM, including rendered pixels, editing boundaries and injected short-fill recovery. Stock CP/M compatibility was also confirmed by the user on a physical C128; regional variants have emulator coverage.

Against the unmodified Commodore ROM on official May 1987 CP/M, the 1,024-character BDOS workload uses **1.55% fewer cycles** and the mixed terminal workload **44.35% fewer cycles**. These are ROM-only gains under matched conditions. Isolated Z64K terminal timings and instruction-level before/after counts are documented in the source repository; historical incremental gains are not presented as overall stock-system speedups.

Insert-character uses offscreen scratch VRAM `$1000–$104E` and `$1800–$184E`. Programs retaining private data there must account for it. No screen interleaving, moving screen origin, experimental GCR patch or native KERNAL repair is shipped.

Build, test fixtures and firmware are self-contained. VICE, Java/Z64K and host build dependencies remain external tools; no custom VICE patch is required. Full source provenance, compatibility reports and measurements: https://github.com/ytmytm/c128-z80-rom-optimized
