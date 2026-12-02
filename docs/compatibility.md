# Compatibility contract

The patch is intended for all C128 CP/M implementations using the Commodore ROM interface. It does not require the optimized disk BIOS. Universal compatibility cannot be established by a finite test suite; the release preserves the interface and supplies a reproducible matrix covering seven independent disk fixtures.

The builder checks that the reset, boot loader and dispatch region `$0000–$0525`, the 31-byte CPU-switch template `$0EE5–$0F03`, and all bytes outside the explicit patch ranges remain unchanged. Assembly assertions pin public entries, fixed jumps, relocated disk-helper operands, tables and the 4 KiB boundary. Neither CPU-switch destination nor the common-RAM ABI at `$FFD0–$FFEE` moves. The original source reconstruction produces the known complete 4 KiB SHA-256.

The VDC retains 80-byte rows, character base `$0000`, attribute base `$0800` and the stock status row. Insert-character uses offscreen scratch `$1000–$104E` and `$1800–$184E`. Software retaining private data in those unused VRAM locations must account for this scratch use. The public block service keeps its general overlap/chunk behavior. The batched path is used only for the known upward screen moves. Native KERNAL and editor bytes outside the Z80 window are preserved.

## Verified matrix

`make test` passed **175 cases: 25 public ROM containers × seven OS fixtures** on VICE 3.8 SVN r44935, PAL C128, 80-column screen. D64/D71 use a 1571 and D81 uses a 1581, with the pinned firmware in `assets/emulator/`. Each test boots an untouched image, reaches CCP, runs a transient through BDOS, verifies every record of PIP.COM against the reference disk, prints 1,024 characters, exercises terminal editing, and checks a final VDC message. See [the recorded report](results/compatibility.json) and [disk hashes and provenance](../assets/disks/manifest.json).

An independent fresh copy, without `build/`, `private-roms/` or a sibling checkout, passed `make all verify` and all seven OS fixtures using the distribution's unmodified VICE **3.6.1+dfsg-2**. [Stock-emulator report](results/vice-stock-compatibility.json) records the executable hash because that older version has no `-version` flag. Its loader requires firmware for unused regional slots too; the harness supplies those slots explicitly from bundled inputs. No custom VICE patch or external firmware installation is needed for these tests.

The seven fixtures are stock 1985, stock German 1986, stock May 1987, stock 1581, FastCPM, ZPM and integrated c128-cpm. The 32 KiB containers are tested by selecting their upper 16 KiB editor/KERNAL half; the builder verifies the lower half is unchanged. This tests the modified code and native transition, rather than a physical EPROM adapter.

`make test-private` additionally passed both 32 KiB halves of the private 64 KiB container with all seven fixtures (14 cases). Its local report and ROM remain under ignored `build/`; no private ROM data is included in published results. Physical hardware confirmation was reported for the patched ROM with stock CP/M, before this migration. Every regional variant has emulator coverage; they have not all been tested in physical machines.

`make test-runtime` checks VRAM editing, block copy/fill, short-fill recovery, font output and workload regressions. `make test-z64k` checks actual rendered VDC pixels, all screen bytes, delete-line boundaries and short-fill repair on 16/64 KiB configurations. An incorrect-stride negative control must produce different pixels.

## Loaded CP/M BIOS: return the 8502 to 1 MHz

Physical CP/M testing on a 256 KiB SRAM C128 established that the **disk-loaded 8502 BIOS must select 1 MHz before returning control to the Z80**. Leaving `$D030=1` (2 MHz) caused a startup hang or reset. Writing `$D030=0` immediately before the BIOS exit's `JMP $FFD6` restored operation on that machine. The 8502 may use 2 MHz while servicing a command, but must restore 1 MHz before the handoff, including alternate exit paths.

This requirement belongs to the BIOS loaded from the CP/M disk, rather than the Z80 ROM patch. The [bundled BIOS caller reference](../archive/callers/FAST8502.ASM) shows the exit sequence. The hardware result establishes the required exit state; the underlying electrical or clock-timing mechanism was not determined.

## Excluded Swiss dump

Zimmers `kernal.swiss.325172-02.bin` has four single-bit differences in its Z80 window, including `CPM+.SYS` becoming `BPM+.SYS` and an OUT instruction becoming IN. Replacing only those bytes with the canonical **unoptimized** Z80 still fails to reach the BIOS entry in the same boot test. Replacing the complete Z80 window by the optimized version also fails. The surrounding native ROM differs from valid Swiss revision 01, so a four-byte repair is insufficient evidence of a usable complete ROM.

The raw input remains archived and hashed. The builder places a diagnostic reconstruction in `build/quarantine/`, excluded from the public manifest and ZIP. Valid Swiss revision 01 is supplied as both 16 and 32 KiB images. No unverified native-ROM repair is shipped.
