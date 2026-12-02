# Changes, before and after

These changes were developed in c128-cpm and migrated here from revision `2ee0723`. Original behavior is identified by the annotated [4 KiB disassembly](../src/z80-rom.asm), reconstructed against Commodore's [CXROM sources](../archive/cxrom/). The three shipping overlays are [vdc.asm](../patches/vdc.asm), [insert.asm](../patches/insert.asm) and [block.asm](../patches/block.asm). The GCR overlay is a retained experiment and is **not included** in the release.

All instruction counts below are nominal Z80 T-states. They are useful for comparing instruction sequences, but C128 bus timing and VDC READY waits determine elapsed time. The measured system-level results are in [performance.md](performance.md).

## Character pointer

After the character write, the original code reloads the screen pointer even though the helper preserved HL. The replacement reuses it.

| Before | After |
| --- | --- |
| `INC A ; 4 T` | `INC A ; 4 T` |
| `LD ($2413),A ; 13 T` | `LD ($2413),A ; 13 T` |
| `LD HL,($2411) ; 16 T` | — |
| `INC HL ; 6 T` | `INC HL ; 6 T` |
| `LD ($2411),HL ; 16 T` | `LD ($2411),HL ; 16 T` |
| **55 T** | **39 T** |

The preceding wrap test changes from an untaken JR Z (7 T) to a taken JR NZ (12 T) on ordinary characters. The complete non-wrapping path therefore saves **11 T**, rather than claiming the entire 16 T fragment saving for every character. The wrap target remains unchanged.

## VDC register selection

The old routine preserves AF on the stack while reading status. IN C,(C) reads status into C and sets the sign flag without destroying A; resetting C with LD preserves those flags.

| Before | After |
| --- | --- |
| `PUSH AF ; 11 T` | — |
| `LD BC,$D600 ; 10 T` | `LD BC,$D600 ; 10 T` |
| `IN A,(C) ; 12 T` | `IN C,(C) ; 12 T` |
| `RLA ; 4 T` | `LD C,0 ; 7 T` |
| `JR NC,poll ; 7 T ready / 12 busy` | `JP P,poll ; 10 T` |
| `POP AF ; 10 T` | — |
| `OUT (C),A ; 12 T` | `OUT (C),A ; 12 T` |
| `INC C ; 4 T` | `INC C ; 4 T` |
| `RET ; 10 T` | `RET ; 10 T` |
| **80 T when ready at first probe** | **65 T when ready at first probe** |

The busy iteration is 28 T before and 29 T after, so the 15 T saving is a first-ready comparison, not a guaranteed saving for every wait. A and carry retain their caller-visible values.

## Consecutive VDC register writes

Cursor high/low bytes and update-pointer high/low bytes use consecutive registers. The new helper reuses BC and increments A instead of reinitializing both.

```asm
; Before: R14/R15 cursor pair, both first probes ready: 242 T
ld a,14            ; 7
call select        ; 17 + 80
out (c),h          ; 12
ld a,15            ; 7
call select        ; 17 + 80
out (c),l          ; 12
ret                ; 10
```

```asm
; After: same pair, both first probes ready: 203 T (39 T saved)
ld a,14            ; 7
call select        ; 17 + 65
out (c),h          ; 12
inc a              ; 4
dec c             ; 4: return BC to $D600
call poll_index    ; 17 + 55: skip LD BC,$D600
out (c),l          ; 12
ret                ; 10
```

## Editing and block operations

| Operation | Original | Replacement | Verification |
| --- | --- | --- | --- |
| Insert character | CPU reads and writes shifted characters and attributes individually; one old attribute is prematurely blanked | Stage both planes in offscreen VRAM, then use VDC block copies to shift right; restore R24 and blank with the active attribute | Distinct per-cell attributes, insert widths including one and zero shifted cells, rendered output |
| Scroll / large delete line | Repeat source/destination setup for each block | Program both pointers once per plane and stream R30 commands | Entire planes, status row and five extra delete boundaries in Z64K |
| Block-copy setup | General setup includes redundant register work | Reuse the consecutive-register writer and set only the needed destination/source pairs | General block service tests |
| Fill recovery | More expensive pointer verification | Read R18/R19 as a pair and repair incomplete fills until the expected end | Injected short fill; recovery retained for early 8563 behavior |
| Font initialization | Eleven inline operations | Compact destination/count/source records | All 8,192 resulting font bytes match |

A full upward screen move copies 1,840 bytes per plane: seven 256-byte transfers and a 48-byte tail. R30=0 means **256 bytes**, so an exact multiple must not emit a zero-byte tail. Smaller delete-line moves use the existing general path. Insert-line retains its safe bottom-up order. No interleaved or moving-origin screen layout is shipped.

There is no single fixed T-state count for VDC block transfers: the device executes asynchronously and READY waits vary. The table in performance.md gives measured complete terminal operations rather than assigning a misleading fixed cycle cost to a block command.

## Interface and provenance

The original Commodore ROM/source supplies the interface and baseline implementation. The local optimizations above are project findings, rather than patches attributed to FastCPM or ZPM; those systems are compatibility fixtures. Build-time assertions pin public addresses and unchanged byte ranges. See [source provenance](provenance.md), [compatibility](compatibility.md) and the [historical experiments](z80-rom.md).
