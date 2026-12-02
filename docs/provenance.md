# Sources and reproducibility

This repository includes the ROM sources, overlays, reference disks and relevant disk-BIOS callers needed to build, test and inspect the changes. The frozen sources in `archive/callers/` and `archive/disk-bootstrap/` are interface references, not dependencies on an external checkout. The additional integrated D71 fixture comes from a private development project; its binary is bundled and hash-pinned like the public upstream disks. Public upstream inputs have exact download URLs and SHA-256 manifests.

## ROM layout and runtime interface

The 4 KiB Z80 region serves three roles: at reset it selects the machine mode and releases the 8502; during CP/M boot it loads `CPM+.SYS`; after boot it supplies resident console, VDC and other ROM services called by the disk BIOS. Loading CP/M from disk does not make these runtime services redundant. [Bundled console caller](../archive/callers/CXEM.ASM) · [Interface definitions](../archive/callers/CXEQU.LIB)

Addresses below are offsets as seen by the Z80, not offsets in the complete chip image. The annotated source emits embedded 8502 code as bytes with decoded instructions and relocated execution addresses in comments.

| ROM address | Contents |
| --- | --- |
| $0000–$00FF | Reset, cold boot and service dispatch vectors, date string, mode selection and small directory/compare helpers. The directory scan begins at $00B4. |
| $0100–$017F | 64 little-endian service pointers. The display services come in 80/40-column pairs. Unassigned selectors point to the same return-zero routine. |
| $0180–$018B | Four fixed jumps for VDC character/attribute access, update-address setup and register selection with a ready wait. |
| $018C–$0525 | System loader, extent and record handling, disk geometry, error messages and retry handling. |
| $0526–$0D19 | Message output, ASCII font installation, 80-column VDC and 40-column VIC display services, editing, scrolling, color translation and the SID bell. The 40-column code maintains a window into an 80-column logical screen. |
| $0D1A–$0D21 | Native 8502 reset stub, executed at $1100. |
| $0D22–$0EE4 | 8502 read-only bootstrap disk driver and its command data, copied to $3000–$31C2. |
| $0EE5–$0F03 | Common-RAM switch. The 8502 half runs at $FFD0 and the Z80 half at $FFE0. The byte copied to $FFEE is initially RST $08. The loader changes it to RET for later round trips. |
| $0F04–$0F09 | Six bytes left unspecified by the historical assembly. The physical ROM image contains 9E FF BD 58 6F CE. They are restored explicitly during source verification. |
| $0F0A–$0FA9 | VIC color to VDC RGBI conversion, nine extra glyphs, then the encoded credits at $0F62. |
| $0FAA–$0FFF | MMU initialization values and four logical-to-physical sector tables for 21, 19, 18 and 17 sectors per track. |

The dispatchers support both calls and tail jumps. At $0020 and $0028 the caller passes a byte offset in L and keeps its return address. At $0010 and $0018 the dispatcher pops the return address left by RST and reads the selector byte there. The selected routine returns directly to the preceding caller. The $0010/$0020 pair checks the display flag at $FD0F and adds two to the selector for the 40-column entry. The $0018/$0028 pair uses the offset unchanged. For example, selector $00 resolves to $0684 on the VDC and $096E on the VIC.

The credits illustrate why some apparent glyph data makes little visual sense. The 80-column insert-line routine at $07DC points DE at $0F62. When invoked on row 24, column 24 (both zero-based), it branches to the message decoder with an initial XOR accumulator of $FF. Each decoded byte becomes the key for the next. The text names Von Ertwine, Fred Bowen, Terry Ryan, Bil Herd, Dave Haynie and Frank Palaia. This CP/M Easter egg was documented previously. [Earlier demonstration](https://commodore128.mirkosoft.sk/cpm.html)

### Fixed CPU-switch addresses

The CPU-switch template must remain at `$0EE5–$0F03` and its common-RAM copy at `$FFD0–$FFEE`. The bundled official 1581 system track copies exactly 31 bytes from `$0EE5` to `$FFD0`; disk code also enters internal trampoline addresses directly. Updating a symbol inside the ROM would not update those existing disk callers.

| Template address | RAM execution address | Entry |
| --- | --- | --- |
| `$0EE5` | `$FFD0` | Full 8502 return path |
| `$0EEB` | `$FFD6` | Short 8502 return after the caller sets mapping |
| `$0EF1` | `$FFDC` | 8502 resume jump; its operand is at `$FFDD/$FFDE` |
| `$0EF5` | `$FFE0` | Full Z80-to-8502 service entry |
| `$0EFB` | `$FFE6` | Short Z80 entry after the caller sets mapping |
| `$0F03` | `$FFEE` | Z80 continuation; initially RST $08, changed by the loader |

The 451-byte 8502 disk helper also retains its template at `$0D22–$0EE4` and relocated range `$3000–$31C2`. The build asserts these locations and fixed public entries, and checks that loader, dispatch and trampoline bytes are unchanged. [Original 1581 system track](../assets/1581-system-track.bin) · [Bundled bootstrap reference](../archive/disk-bootstrap/1571.asm) · [8502 caller](../archive/callers/FAST8502.ASM) · [Z80 caller](../archive/callers/CXIO.ASM)

## Original Commodore source

The five CXROM modules, libraries and build instructions were extracted from user area 2 of official Commodore disk **622-5002336**, mirrored at [Zimmers](https://www.zimmers.net/anonftp/pub/cbm/demodisks/c128/cpm.622-5002336.d81.gz). The uncompressed D81 is included as `assets/disks/stock-1581.d81`, SHA-256 `5d803c0222f15cac76a6cfd7a2f15c2db13a99a5489cf1a0ebfb26a024b58819`. [Module inventory and preserved file formats](../archive/cxrom/README.md)

`make verify` joins the original modules, assembles them using the original MAC.COM under vendored RunCPM, reads the emitted Intel HEX and compares the defined bytes with the disassembly and physical ROM. The historical source defines 4,090 bytes. Its six unspecified bytes at `$0F04–$0F09` are restored from the reference ROM (`9E FF BD 58 6F CE`). All 4,096 bytes then match SHA-256 `39c7656b326e4ad724ff4b50c995cb3b2b8ff9ed3bb2b4d277eb0ecd3cac062f`. This is a byte comparison, not merely a successful assembler exit.

Original files retain CRLF, CP/M EOF and record padding. The independently annotated Pasmo disassembly is kept in LF. It includes decoded 8502 instructions inside the Z80 window, runtime interface addresses and assertions. [Annotated source](../src/z80-rom.asm)

These sources were already catalogued by [Peter Dassow](https://z80.eu/c128.html). A prior comparison with [mist64/cbmsrc at 01bd60f](https://github.com/mist64/cbmsrc/tree/01bd60f162ef92212ef0cb67546ae8f42be34168) found none of the five CXROM module names; that collection includes the C128 editor/KERNAL, while its `z80com` files concern CBM-II. This is a statement about the checked revision, not a claim that the source had never been found elsewhere.

## Binary inputs

[ROM manifest](../assets/roms/manifest.json) records all 26 `kernal.*.bin` and `complete.*.bin` 16/32 KiB inputs found in the [Zimmers C128 firmware directory](https://www.zimmers.net/anonftp/pub/cbm/firmware/computers/c128/). Twenty-five contain the same canonical Z80 window; Swiss revision 02 is [quarantined](compatibility.md). The builder verifies full input hashes, selects the window at `$1000` or `$5000`, replaces that window only, and writes a source/output manifest and SHA256SUMS.

[Disk manifest](../assets/disks/manifest.json) identifies original Commodore disks, ZPM, the FastCPM release at csoren/c128cpm revision `bf6a9c4498afe5ef50dce6ee124b65a02b75c117`, and the local integrated fixture. Compatibility tests read the original images without repacking or modifying them. The detailed VDC harness also uses a generated FastCPM D81, with the included original 1581 system track.

[Emulator-firmware manifest](../assets/emulator/manifest.json) identifies the seven pinned BASIC, character, C64 and drive ROM dependencies. Standard VICE and Z64K require no local binary patch. [Tool notices](../THIRD-PARTY.md) identify included build components.

Private 64 KiB input is intentionally absent from Git, manifests and release archives. The builder recognizes the local reference by hash and changes only its two Z80 windows. The published test report contains public ROMs only.
