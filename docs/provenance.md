# Sources and reproducibility

This standalone project was extracted from the ROM investigation in c128-cpm at `2ee0723`. The frozen disk-BIOS callers in `archive/callers/` and disk bootstrap in `archive/disk-bootstrap/` are interface references, not dependencies on that checkout. The integrated D71 fixture is a frozen build from that revision. All source/input manifests use SHA-256 and exact download URLs.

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
