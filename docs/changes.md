# Technical changes: original and optimized code

Each comparison below shows the original instructions from [the reconstructed Commodore ROM](../src/z80-rom.asm) beside the instructions shipped by the [VDC](../patches/vdc.asm), [insert](../patches/insert.asm) and [block](../patches/block.asm) overlays. Addresses are offsets in the 4 KiB Z80 window. Original branch labels refer to that listing; new labels refer to the overlays. Assembly directives are omitted except where they explain the packed font data. The historical [GCR experiment](../patches/gcr.asm) is not shipped.

## Reading the cycle counts

Instruction comments give **nominal Z80 T-states**, including conditional alternatives. `17 + callee` means the CALL instruction costs 17 T in addition to the called routine. These counts do not include C128 bus stretching or VDC execution time. A first-ready total assumes every VDC status probe immediately reports READY. A busy iteration must be added for every unsuccessful probe; it costs 28 T in the original polling loop and 29 T in the new loop. The remaining explicit status loop in `$0967` still costs 28 T per unsuccessful probe.

Measured terminal-operation figures use **emulated CIA cycles**, with BDOS and interrupt overhead, and are deliberately shown separately. They come from Z64K v3 with FastCPM, 80 columns, 16 KiB VDC and 32 samples per command. The 64 KiB figures, emulator hash, disk provenance and complete stock-Commodore BDOS benchmarks are in [performance.md](performance.md). “Fewer cycles” means `(before − after) / before`; throughput speedup is `before / after`.

| Change | CPU comparison, all probes ready | Measured complete operation, original → optimized |
| --- | --- | --- |
| Ordinary character pointer update | 62 → 51 T, including the branch | Full stock-1987 BDOS print workload: 3,837,632 → 3,778,228 VICE cycles |
| Select a VDC register | 80 → 65 T | Shared helper; no isolated wall-time claim |
| Write cursor register pair | 242 → 203 T | Shared helper; included in console measurements |
| Program update pointer and R31 | 377 → 323 T | Shared helper; included in terminal measurements |
| Start one-plane block copy | 908 → 700 T, excluding transfer/waits | Shared helper; included in editing measurements |
| Read back fill end pointer | 263 → 207 T, before common comparison | Clear screen: 19,561.7 → 18,265.8 CIA cycles |
| Insert character | Variable VDC waits; see actual instruction paths below | ESC Q: 28,316.4 → 6,358.8 CIA cycles |
| Scroll / delete line | 16 → 2 full pointer setups per complete scroll | LF: 19,925.6 → 14,070.2; ESC R: 15,901.7 → 11,777.3 CIA cycles |
| Font setup representation | 511 → 1,930 T of setup/dispatch overhead, excluding callees | Space tradeoff, not a claimed startup speedup: 130 → 89 bytes, freeing 41 bytes |

## 1. Printable character: reuse the existing pointer ($068F)

`L0907` preserves HL, so reloading the same screen pointer is redundant. The non-wrapping branch changes from an untaken JR Z to a taken JR NZ. That costs 5 T more, leaving **11 T saved** on the ordinary path. The right-margin path retains the original target; it changes from a taken JR (12 T) to an untaken JR plus JP (17 T), costing 5 T more. This tradeoff favors the 79 ordinary columns over the one wrap column.

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; ordinary path 7 + 55 = 62 T; wrap 12 T
jr z,L06CD                     ; 12 taken / 7 not taken T
inc a                          ; 4 T
ld (02413h),a                  ; 13 T
ld hl,(02411h)                 ; 16 T
inc hl                         ; 6 T
ld (02411h),hl                 ; 16 T</pre></td>
<td><pre>; ordinary path 12 + 39 = 51 T; wrap 7 + 10 = 17 T
jr nz,advance_column           ; 12 taken / 7 not taken T
jp $06cd                       ; 10 T
advance_column:
inc a                          ; 4 T
ld ($2413),a                   ; 13 T
inc hl                         ; 6 T
ld ($2411),hl                  ; 16 T</pre></td>
</tr></tbody>
</table>

The full BDOS print result is smaller than the local instruction saving because it includes dispatch, terminal parsing, interrupts, cursor updates and wrapping. The stock May 1987 1,024-character workload saves **1.55%** overall; this is the measured printout gain.

## 2. Register selection: read READY without saving A ($0945)

The original saves AF before reading status into A. The replacement reads status into C; IN C,(C) sets the sign flag from bit 7, and LD C,0 preserves it for JP P. A and carry retain their caller-visible values. The routine still returns BC=$D601. Eliminating stack traffic saves **15 T at the first successful probe**; the busy loop itself is 1 T longer per iteration.

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; 80 T + 28 T per busy probe
wait_select_vdc:
push af                        ; 11 T
ld bc,0d600h                   ; 10 T
L0949:
in a,(c)                       ; 12 T
rla                            ; 4 T
jr nc,L0949                    ; 12 taken / 7 not taken T
pop af                         ; 10 T
out (c),a                      ; 12 T
inc c                          ; 4 T
ret                            ; 10 T</pre></td>
<td><pre>; 65 T + 29 T per busy probe
ld bc,$d600                    ; 10 T
poll_index:
in c,(c)                       ; 12 T
ld c,0                         ; 7 T
jp p,poll_index                ; 10 T
out (c),a                      ; 12 T
inc c                          ; 4 T
ret                            ; 10 T</pre></td>
</tr></tbody>
</table>

## 3. Consecutive register pairs: reuse A and BC ($069C, $095A)

R14/R15 hold the cursor. After writing the high byte, A already contains the first register number and BC already addresses $D601. INC A / DEC C prepare the next selection, and `poll_index` skips the redundant LD BC,$D600. Both bytes are still protected by a READY wait.

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; 242 T, including the two 80 T callees
ld a,00eh                      ; 7 T
call wait_select_vdc           ; 17 + callee T
out (c),h                      ; 12 T
ld a,00fh                      ; 7 T
call wait_select_vdc           ; 17 + callee T
out (c),l                      ; 12 T
ret                            ; 10 T</pre></td>
<td><pre>; 203 T, including 65 T and 55 T callees
ld a,14                        ; 7 T
write_vdc_pair:
call $0945                     ; 17 + callee T
out (c),h                      ; 12 T
inc a                          ; 4 T
dec c                          ; 4 T
call poll_index                ; 17 + callee T
out (c),l                      ; 12 T
ret                            ; 10 T</pre></td>
</tr></tbody>
</table>

The update-pointer helper at `$0953` uses the same idea for R18/R19, then selects R31 for data access. The unchanged R31 selection and final READY loop are included below. This complete helper costs **377 → 323 T** when all probes are ready.

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; L0953: 377 T, all probes ready
ld a,012h                      ; 7 T
call wait_select_vdc           ; 17 + callee T
out (c),h                      ; 12 T
ld a,013h                      ; 7 T
call wait_select_vdc           ; 17 + callee T
out (c),l                      ; 12 T
ld a,01fh                      ; 7 T
call wait_select_vdc           ; 17 + callee T
dec c                          ; 4 T
L0967:
in a,(c)                       ; 12 T
rla                            ; 4 T
jr nc,L0967                    ; 12 taken / 7 not taken T
inc c                          ; 4 T
ret                            ; 10 T</pre></td>
<td><pre>; L0953: 323 T, all probes ready
ld a,012h                      ; 7 T
call wait_select_vdc           ; 17 + callee T
out (c),h                      ; 12 T
inc a                          ; 4 T
dec c                          ; 4 T
call poll_index                ; 17 + callee T
out (c),l                      ; 12 T
ld a,01fh                      ; 7 T
call wait_select_vdc           ; 17 + callee T
dec c                          ; 4 T
L0967:
in a,(c)                       ; 12 T
rla                            ; 4 T
jr nc,L0967                    ; 12 taken / 7 not taken T
inc c                          ; 4 T
ret                            ; 10 T</pre></td>
</tr></tbody>
</table>

## 4. Block-copy setup: program only the required registers ($08D8)

The original calls L0953, which selects R31 and waits for data access, although block copy only needs the R18/R19 destination. It then programs R32/R33 separately. The replacement uses the consecutive-register writer for both pairs, avoiding the R31 selection and its extra wait. EX DE,HL exposes the source to the same writer and restores HL afterward.

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; 908 T; copy duration and busy probes excluded
L08D8:
push af                        ; 11 T
call L0953                     ; 17 + callee T
ld a,018h                      ; 7 T
call wait_select_vdc           ; 17 + callee T
in a,(c)                       ; 12 T
or 080h                        ; 7 T
out (c),a                      ; 12 T
ld a,020h                      ; 7 T
call wait_select_vdc           ; 17 + callee T
out (c),d                      ; 12 T
ld a,021h                      ; 7 T
call wait_select_vdc           ; 17 + callee T
out (c),e                      ; 12 T
ld a,01eh                      ; 7 T
call wait_select_vdc           ; 17 + callee T
pop af                         ; 10 T
out (c),a                      ; 12 T
ret                            ; 10 T</pre></td>
<td><pre>; 700 T; copy duration and busy probes excluded
L08D8:
push af                        ; 11 T
ld a,18                        ; 7 T
call write_vdc_pair            ; 17 + callee T
ld a,24                        ; 7 T
call wait_select_vdc           ; 17 + callee T
in a,(c)                       ; 12 T
or $80                         ; 7 T
out (c),a                      ; 12 T
ex de,hl                       ; 4 T
ld a,32                        ; 7 T
call write_vdc_pair            ; 17 + callee T
ex de,hl                       ; 4 T
ld a,30                        ; 7 T
call wait_select_vdc           ; 17 + callee T
pop af                         ; 10 T
out (c),a                      ; 12 T
ret                            ; 10 T</pre></td>
</tr></tbody>
</table>

This is **208 T less CPU setup** per single-plane command under the first-ready model. It is not a fixed reduction in the duration of a complete VRAM copy: the VDC may still be busy with the transfer. The general public block service retains its original chunk/overlap order.

## 5. Fill completion: cheaper readback and correct repair port ($088F)

The fill path must verify the update pointer because early VDC hardware may stop short. The expected end is already in HL; EX DE,HL preserves it without an extra PUSH/POP pair. Reading R18/R19 uses the paired selector. From `$088F` to the comparison entry this costs **263 → 207 T** with immediate READY.

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; 263 T before comparison; then variable repair iterations
push hl                        ; 11 T
ld a,012h                      ; 7 T
call wait_select_vdc           ; 17 + callee T
in h,(c)                       ; 12 T
ld a,013h                      ; 7 T
call wait_select_vdc           ; 17 + callee T
in l,(c)                       ; 12 T
pop de                         ; 10 T
pop bc                         ; 10 T
L08A0:
call compare_hl_de             ; 17 + callee T
ret nc                         ; 11 taken / 5 not taken T
push bc                        ; 11 T
call L0953                     ; 17 + callee T
pop bc                         ; 10 T
out (c),b                      ; 12 T
inc hl                         ; 6 T
jr L08A0                       ; 12 T</pre></td>
<td><pre>; 207 T before comparison; then variable repair iterations
ex de,hl                       ; 4 T
ld a,18                        ; 7 T
call wait_select_vdc           ; 17 + callee T
in h,(c)                       ; 12 T
inc a                          ; 4 T
dec c                          ; 4 T
call poll_index                ; 17 + callee T
in l,(c)                       ; 12 T
pop bc                         ; 10 T
check_fill:
call compare_hl_de             ; 17 + callee T
ret nc                         ; 11 taken / 5 not taken T
push bc                        ; 11 T
call L0953                     ; 17 + callee T
pop af                         ; 10 T
out (c),a                      ; 12 T
ld b,a                         ; 4 T
inc hl                         ; 6 T
jr check_fill                  ; 12 T</pre></td>
</tr></tbody>
</table>

The repair loop also fixes a correctness problem: the old POP BC restores the saved fill/attribute bytes over the VDC port address, then OUT (C),B uses that overwritten port. POP AF instead restores the fill byte into A while leaving BC=$D601 from L0953; OUT (C),A reaches the data register. LD B,A retains the byte for another repair iteration. A forced short-fill test poisons the missing cells and verifies recovery in both planes.

The common `compare_hl_de` costs 19 T when the high bytes differ and 31 T when they match. RET NC then costs 11 T on completion, or 5 T if another repair is required. An iteration cannot be assigned a useful fixed elapsed duration without its READY waits. Complete clear-screen calls measured **19,561.7 → 18,265.8 CIA cycles (6.62% fewer)** on the 16 KiB configuration; this includes the other shared-helper changes too.

## 6. Insert character: move the row inside the VDC ($0791)

The original shifts both planes backward one cell at a time through the Z80, repeatedly programming the read and write addresses. The replacement first stages the row tail in offscreen VRAM, then block-copies it back one cell to the right. Staging avoids destructive forward overlap. A one-cell shift uses a direct non-overlapping copy; the last column only needs blanking. R24 is saved/restored so the caller's copy/fill mode survives.

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; per-cell CPU read/write loop in both planes
call cursor_address_80         ; 17 + callee T
ld hl,0004fh                   ; 10 T
add hl,de                      ; 11 T
dec a                          ; 4 T
jr z,L07C7                     ; 12 taken / 7 not taken T
ld d,h                         ; 4 T
ld e,l                         ; 4 T
dec hl                         ; 6 T
push bc                        ; 11 T
push hl                        ; 11 T
push de                        ; 11 T
call L07AD                     ; 17 + callee T
ld bc,00800h                   ; 10 T
pop hl                         ; 10 T
add hl,bc                      ; 11 T
ex de,hl                       ; 4 T
pop hl                         ; 10 T
add hl,bc                      ; 11 T
pop bc                         ; 10 T
L07AD:
push bc                        ; 11 T
call L0953                     ; 17 + callee T
in a,(c)                       ; 12 T
ex de,hl                       ; 4 T
push af                        ; 11 T
call L0953                     ; 17 + callee T
pop af                         ; 10 T
out (c),a                      ; 12 T
ex de,hl                       ; 4 T
pop bc                         ; 10 T
dec hl                         ; 6 T
dec de                         ; 6 T
dec bc                         ; 6 T
ld a,b                         ; 4 T
or c                           ; 4 T
jr nz,L07AD                    ; 12 taken / 7 not taken T
ld hl,(02411h)                 ; 16 T
L07C7:
jp L0905                       ; 10 T</pre></td>
<td><pre>; VDC copies; one-cell and zero-cell special cases
call cursor_address_80         ; 17 + callee T
dec a                          ; 4 T
jp z,L0905                     ; 10 T
ld e,a                         ; 4 T
ld a,24                        ; 7 T
call wait_select_vdc           ; 17 + callee T
in d,(c)                       ; 12 T
push de                        ; 11 T
ld a,e                         ; 4 T
cp 1                           ; 7 T
jr z,insert_one                ; 12 taken / 7 not taken T
push hl                        ; 11 T
push af                        ; 11 T
ld de,$1000                    ; 10 T
call L08C5                     ; 17 + callee T
pop af                         ; 10 T
pop de                         ; 10 T
ld hl,$1000                    ; 10 T
jr insert_shift                ; 12 T
insert_one:
ld d,h                         ; 4 T
ld e,l                         ; 4 T
insert_shift:
inc de                         ; 6 T
call L08C5                     ; 17 + callee T
ld a,24                        ; 7 T
call wait_select_vdc           ; 17 + callee T
pop de                         ; 10 T
out (c),d                      ; 12 T
ld hl,($2411)                  ; 16 T
jp L0905                       ; 10 T</pre></td>
</tr></tbody>
</table>

The comments expose CPU instruction costs; the total depends on remaining columns, helper calls and hardware waits. The measured ESC Q case shifts the row tail at column 7: **28,316.4 → 6,358.8 CIA cycles, 77.54% fewer, 4.45× throughput**. The test checks all 80 insertion columns separately. This also fixes the original premature blanking of a shifted attribute; the original benchmark expects that known behavior rather than treating it as correct output.

Scratch space is `$1000–$104E` and `$1800–$184E`, outside the standard visible planes. The status row and font area are preserved. Software storing private data in those scratch locations must account for their use.

## 7. Scroll and delete line: stream consecutive VDC commands

A complete upward scroll moves 1,840 bytes per plane. The original L08B0 runs the two-plane L08C5 wrapper eight times: seven 256-byte chunks and a 48-byte tail. Each invocation reprograms both pointers for each plane. The new path programs one plane once, streams R30 counts while the VDC advances its own pointers, then repeats for attributes. Thus it performs **2 full setups instead of 16**, while still issuing 16 transfer counts and waiting for READY before each command.

At `$0702`, `CALL L08B0` becomes `CALL screen_move`; each CALL instruction itself still costs 17 T. Here are the original chunk driver and the replacement stream driver:

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; 8 two-plane chunks; L08D8 entered 16 times
L08B0:
ld a,b                         ; 4 T
and a                          ; 4 T
jr z,L08C2                     ; 12 taken / 7 not taken T
L08B4:
push hl                        ; 11 T
push de                        ; 11 T
push bc                        ; 11 T
xor a                          ; 4 T
call L08C5                     ; 17 + callee T
pop bc                         ; 10 T
pop de                         ; 10 T
pop hl                         ; 10 T
inc h                          ; 4 T
inc d                          ; 4 T
djnz L08B4                     ; 13 taken / 8 not taken T
L08C2:
ld a,c                         ; 4 T
and a                          ; 4 T
ret z                          ; 11 taken / 5 not taken T
L08C5:
ex de,hl                       ; 4 T
push af                        ; 11 T
push hl                        ; 11 T
push de                        ; 11 T
call L08D8                     ; 17 + callee T
ld bc,00800h                   ; 10 T
pop hl                         ; 10 T
add hl,bc                      ; 11 T
ex de,hl                       ; 4 T
pop hl                         ; 10 T
add hl,bc                      ; 11 T
call L08FE                     ; 17 + callee T
pop af                         ; 10 T</pre></td>
<td><pre>; one stream per plane; L08D8 entered twice
screen_or_short:
jp z,L08C2                     ; 10 T
screen_move:
ex de,hl                       ; 4 T
push bc                        ; 11 T
call stream_plane              ; 17 + callee T
pop bc                         ; 10 T
set 3,h                        ; 8 T
set 3,d                        ; 8 T
stream_plane:
push de                        ; 11 T
push bc                        ; 11 T
xor a                          ; 4 T
call L08D8                     ; 17 + callee T
pop de                         ; 10 T
stream_next:
ld a,30                        ; 7 T
call wait_select_vdc           ; 17 + callee T
dec d                          ; 4 T
jr z,stream_tail               ; 12 taken / 7 not taken T
xor a                          ; 4 T
out (c),a                      ; 12 T
jr stream_next                 ; 12 T
stream_tail:
ld a,e                         ; 4 T
or a                           ; 4 T
jr z,stream_done               ; 12 taken / 7 not taken T
out (c),a                      ; 12 T
stream_done:
pop de                         ; 10 T
ret                            ; 10 T</pre></td>
</tr></tbody>
</table>

R30=0 means **256 bytes**, so `stream_tail` skips a zero remainder rather than copying an unwanted page. The source remains 80 bytes ahead of the destination. The measured complete bottom-row LF is **19,925.6 → 14,070.2 CIA cycles (29.39% fewer, 1.42× throughput)** on 16 KiB VDC. This includes the final-row clear, BDOS and cursor handling.

Delete-line needs a variable length, `1840 − cursor_address`. A zero high byte chooses the existing short path; larger moves use the stream driver. Its front end also avoids the original temporary stack save:

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; 87 T before CALL, then 17 T + helper + 10 T JP
ld hl,00050h                   ; 10 T
add hl,de                      ; 11 T
ex de,hl                       ; 4 T
push hl                        ; 11 T
ld hl,00780h                   ; 10 T
xor a                          ; 4 T
sbc hl,de                      ; 15 T
ld b,h                         ; 4 T
ld c,l                         ; 4 T
pop hl                         ; 10 T
ex de,hl                       ; 4 T
call L08B0                     ; 17 + callee T
jp L0705                       ; 10 T</pre></td>
<td><pre>; 62 T before CALL, then 17 T + helper + 10 T JP
ld hl,1840                     ; 10 T
sbc hl,de                      ; 15 T
ld b,h                         ; 4 T
ld c,l                         ; 4 T
ld hl,80                       ; 10 T
add hl,de                      ; 11 T
ld a,b                         ; 4 T
or a                           ; 4 T
call screen_or_short           ; 17 + callee T
jp L0705                       ; 10 T</pre></td>
</tr></tbody>
</table>

The front-end subtotal excludes callees and includes the instructions up to, but excluding CALL. ESC R at row 10 measured **15,901.7 → 11,777.3 CIA cycles (25.94% fewer)**. Additional tests cover exact-page, short and zero-length boundaries. Insert-line retains its safe bottom-up order; it also benefits from the shared block setup changes, measuring **27,492.1 → 22,667.2 cycles (17.55% fewer)**. No moving screen origin or interleaved layout is introduced.

## 8. Font initialization: trade startup instructions for code space ($05C6)

This change supplies the space needed by the stream driver. The original has eleven inline fill/copy setups. The replacement describes exactly the same operations in eleven five-byte records and interprets them. Lengths are multiples of eight, allowing the high count bits to share the low three bits of the packed byte. Destination zero denotes a zero fill.

<table>
<thead><tr><th>Original Commodore ROM</th><th>Optimized ROM</th></tr></thead>
<tbody><tr>
<td><pre>; 130 bytes; 511 T setup/CALL overhead, excluding callees
ld hl,03800h                   ; 10 T
ld bc,00400h                   ; 10 T
ld d,000h                      ; 7 T
call L0847                     ; 17 + callee T
ld hl,037a0h                   ; 10 T
ld de,038a0h                   ; 10 T
ld bc,00008h                   ; 10 T
call L08B0                     ; 17 + callee T
ld hl,03690h                   ; 10 T
ld de,03890h                   ; 10 T
ld bc,00008h                   ; 10 T
call L08B0                     ; 17 + callee T
ld hl,035e0h                   ; 10 T
ld de,038e0h                   ; 10 T
ld bc,00018h                   ; 10 T
call L08B0                     ; 17 + callee T
ld hl,03010h                   ; 10 T
ld de,03610h                   ; 10 T
ld bc,00198h                   ; 10 T
call L08B0                     ; 17 + callee T
ld hl,03000h                   ; 10 T
ld bc,00200h                   ; 10 T
ld d,000h                      ; 7 T
call L0847                     ; 17 + callee T
ld hl,02000h                   ; 10 T
ld de,03400h                   ; 10 T
ld bc,00008h                   ; 10 T
call L08B0                     ; 17 + callee T
ld hl,021b0h                   ; 10 T
ld de,035b0h                   ; 10 T
ld bc,00028h                   ; 10 T
call L08B0                     ; 17 + callee T
ld hl,021c0h                   ; 10 T
ld de,03800h                   ; 10 T
ld bc,00008h                   ; 10 T
call L08B0                     ; 17 + callee T
ld hl,021e0h                   ; 10 T
ld de,03810h                   ; 10 T
ld bc,00018h                   ; 10 T
call L08B0                     ; 17 + callee T
ld hl,02400h                   ; 10 T
ld de,03c00h                   ; 10 T
ld bc,003f8h                   ; 10 T
call L08B0                     ; 17 + callee T</pre></td>
<td><pre>; 89 bytes of interpreter/data; 1,930 T dispatch overhead
ld hl,font_ops                 ; 10 T
font_op:
ld e,(hl)                      ; 7 T
inc hl                         ; 6 T
ld d,(hl)                      ; 7 T
inc hl                         ; 6 T
ld a,(hl)                      ; 7 T
ld c,a                         ; 4 T
and 7                          ; 7 T
ld b,a                         ; 4 T
xor c                          ; 4 T
ld c,a                         ; 4 T
inc hl                         ; 6 T
ld a,(hl)                      ; 7 T
inc hl                         ; 6 T
push hl                        ; 11 T
ld h,(hl)                      ; 7 T
ld l,a                         ; 4 T
ld a,d                         ; 4 T
or a                           ; 4 T
call font_dispatch             ; 17 + callee T
pop hl                         ; 10 T
inc hl                         ; 6 T
ld a,l                         ; 4 T
cp font_ops_end &amp; $ff          ; 7 T
jr nz,font_op                  ; 12 taken / 7 not taken T
jr $0648                       ; 12 T
font_dispatch:
jr nz,L08B0                    ; 12 taken / 7 not taken T
jp L0847                       ; 10 T
; Each font_record emits 5 data bytes (no execution T-states).
font_ops:
font_record 0,$400,$3800
        font_record $38a0,8,$37a0
        font_record $3890,8,$3690
        font_record $38e0,$18,$35e0
        font_record $3610,$198,$3010
        font_record 0,$200,$3000
        font_record $3400,8,$2000
        font_record $35b0,$28,$21b0
        font_record $3800,8,$21c0
        font_record $3810,$18,$21e0
        font_record $3c00,$3f8,$2400
font_ops_end:</pre></td>
</tr></tbody>
</table>

The old setup overhead is nine copies × 47 T plus two fills × 44 T = **511 T**. The new overhead is LD HL (10 T), eleven decoder iterations (149 T each, including CALL but excluding its callee), ten taken loop branches (12 T), one untaken branch (7 T), the final JR (12 T), nine copy-dispatch branches (12 T), and two fill-dispatch paths (7+10 T): **1,930 T**. The fill/copy callees and their READY waits are excluded from both subtotals. Shared helpers also change, so this is not a measured total startup penalty.

The interpreter plus data occupies **89 bytes instead of 130**, freeing **41 bytes** in the existing ROM window for the stream driver. The dispatcher occupies five spare bytes in the block-copy slot. Including that dispatcher, the font representation uses 94 bytes in total, 36 fewer than the original; the 41 bytes recovered in the original slot remain contiguous for the stream routines. All 8,192 resulting font bytes match the original construction. No font-initialization speedup is claimed.

## Experiments not shipped and failed assumptions

The history records several different outcomes: a working experiment that would change the compatibility contract, a correct optimization with negligible workload benefit, an unimplemented design, and a reproduced bug. They should not all be described as “failed optimizations.”

Most of the original ROM experiments were committed together in **c128-cpm `057b7a875ca2536949b3d9b2bd53921a90f3f98b`**, rather than as one commit per attempted variant. Its [investigation record](https://github.com/ytmytm/c128-cpm/blob/057b7a875ca2536949b3d9b2bd53921a90f3f98b/docs/z80-rom.md) and [renderer/VRAM checks](https://github.com/ytmytm/c128-cpm/tree/057b7a875ca2536949b3d9b2bd53921a90f3f98b/tests/z64k) preserve the evidence. The standalone repository imported that material in `1ec573f9d0cff371419ad675b4cf718976eda28c`. Its local [historical record](z80-rom.md) and test sources make the reasoning available without the old checkout. No separately committed failing implementation is claimed for proposals documented only as analysis.

| Idea or assumption | Recorded outcome | Release decision |
| --- | --- | --- |
| Interleave character and attribute rows | Correct rendered pixels and VRAM moves in Z64K; a modest raw-copy gain | Retain as research; preserve the standard layout |
| Scroll by changing the display origin | Design analysis; no completed implementation or timing in the recorded history | Defer because ROM and disk BIOS need coordinated changes |
| Insert with one forward overlapping copy | Rejected by overlap analysis; no separately committed failing prototype | Stage the suffix in scratch VRAM before moving it right |
| Assume fill always finishes, or trust the old repair loop | Injected short fill reproduced uncorrected cells in the earlier display ROM | Keep verification and fix the repair port |
| Faster GCR translation guarantees faster file reads | Isolated service improved; measured file reads barely changed | Keep the experimental overlay out of the shipped ROM |
| Repairing four Z80 bytes makes the Swiss revision 02 dump usable | Boot still fails with an unoptimized canonical Z80 window | Quarantine the dump; ship valid Swiss revision 01 |

### Interleaved rows: the VDC worked, existing software assumptions did not fit

The prototype used the following physical organization:

| Address calculation / register | Standard planar layout | Interleaved layout |
| --- | --- | --- |
| Character at column x, row y | `80*y + x` | `160*y + x` |
| Attribute at column x, row y | `$0800 + 80*y + x` | `160*y + x + 80` |
| Display start, R12/R13 | `$0000` | `$0000` |
| Attribute start, R20/R21 | `$0800` | `$0050` |
| Row increment, R27 | `0` | `80` |
| Status-row characters / attributes | `$0780` / `$0F80` | `$0F00` / `$0F50` |

R1 stays at 80 displayed cells. In the interleaved layout each display stream fetches 80 bytes and skips another 80, so both streams advance by 160 bytes per row. All 25 rows fit below `$0FA0`; this does not itself overwrite the font at `$2000`.

The committed guest writes patterned characters and attributes and compares the **actual rendered VDC pixels**, not just a readable character dump. Planar and interleaved images matched on both 16 KiB and 64 KiB Z64K configurations. Setting R27 back to zero while retaining interleaved data deliberately produced a different image: that was a negative control proving the test could detect a wrong stride, not evidence that the correctly configured interleave failed. The [guest](../tests/z64k/vdc.asm), [renderer probe](../tests/z64k/VdcProbe.java) and [host checks](../tests/z64k/vdc.py) remain in the repository.

Historical measurements in `057b7a8` compared **equally batched raw copies**, using mean CIA2 cycles over 32 calls:

| Copy of 23 retained user rows | 16 KiB VDC | 64 KiB VDC |
| --- | ---: | ---: |
| Planar: two spans of 1,840 bytes | 9,472 | 9,414 |
| Interleaved: one span of 3,680 bytes | 8,818 | 8,848 |
| Reduction for this copy only | 6.9% | 6.0% |

The planar operation issues 16 transfer counts; the interleaved operation needs 15 and only one source/destination setup. These historical figures exclude BDOS, cursor handling and final-row clearing. They are not stock-system printout or complete-scroll speedups; current benchmark results are separately recorded in [performance.md](performance.md).

The obstacle was the software contract. Changing R27 does not translate CPU-supplied VDC addresses. The unchanged ROM still calculates `row*80`, derives attributes with `+$0800`, and uses planar byte ranges for erase, insertion and scrolling. Under an interleaved scanout those operations would address the wrong cells. The disk BIOS also saves, restores and writes status characters at `24*80 + column`; its printer dump reads a linear 2,000-character region. Public absolute-VRAM services and direct-port programs can expose these physical addresses too. Using BDOS console output does not hide the fixed addresses inside its BIOS implementation.

A complete interleaved implementation would therefore need new ROM address calculations and block/fill paths, a changed status-line implementation in [CX80](../archive/callers/CX80.ASM), a changed printer-dump path in [CXKEY](../archive/callers/CXKEY.ASM), and a defined treatment of absolute VRAM access. The committed prototype established display correctness and raw-copy timing; it did **not** establish that an unchanged stock CP/M BIOS could use an interleaved replacement ROM. The release instead takes most of the available setup savings by batching transfers in the original planar layout.

### Moving the display origin: promising design, no timed implementation

Advancing display R12/R13 and attribute R20/R21 by 80 could avoid copying the retained rows on most full-screen scrolls. It still needs to clear the new last user row, reproduce the status row at its new physical address, update the cursor, and compact the window when a plane fills. Deleting a line in the middle still needs a copy.

The proposed two 8 KiB planes consume **all 16 KiB VRAM**, overlapping the CP/M font region `$2000–$3FFF`. The recorded alternative uses two 4 KiB planes below the font and relocates insert scratch to their ends. With 2,000 visible bytes and 80 bytes reserved for scratch per plane, 25 origin increments fit before compaction; a 64 KiB VDC has more room. Those are capacity calculations, not measured performance.

As with interleaving, hardware scanout registers do not update the ROM's absolute addresses, BIOS status operations or printer dump. Both ROM and BIOS would need a shared origin convention and compatible absolute-access semantics. The history contains this design analysis, not a completed failing or successful full-system prototype. The standalone ROM's existing-disk compatibility goal favors the measured planar-copy implementation. [Original analysis and required BIOS changes](z80-rom.md#scrolling-by-moving-the-display-origin)

### One-copy right insertion: forward overlap destroys unread source bytes

For a suffix `ABCDE`, a forward copy from its first byte to the next byte writes A over B before B is read. Continuing repeats the overwritten byte instead of shifting the original suffix. The source and destination overlap whenever more than one cell is shifted. This was an overlap argument recorded with the implementation, not a measured failed prototype with its own commit.

The shipped [insert routine](../patches/insert.asm) copies into offscreen scratch, then back to the destination. A one-byte suffix is disjoint and can use one copy; the rightmost column only needs a blank. The 80-column regression also exposed the original ROM's premature attribute blanking and checks that the replacement preserves the shifted attributes. [Insert history and column-by-column results](z80-rom.md#inserting-a-character-with-vdc-block-copy)

### Short fills: an emulator's normal success did not validate the fallback

Commodore's source has a `fixed$8563` switch, archived as false, to bypass fill-end verification on hardware assumed not to need it. Removing that check would discard support for incomplete fills. Successful ordinary fills cannot exercise this fallback.

The historical regression instead forces each plane's update pointer three bytes short and poisons those missing cells. The earlier display ROM left `$5A` at `$036D` instead of a space in the VICE probe; a Z64K injected-short-fill probe also left `$52` there. The fallback existed but did not repair the cells: after selecting `$D601` in BC, it executed POP BC, replacing the port address with saved fill/attribute values. Its OUT therefore went to the wrong port.

The release retains verification and restores the fill byte into A while BC continues to address the VDC data port. Tests verify all missing cells and surrounding memory. This was a reproduced correctness failure, not a reason to remove the early-VDC workaround. The code comparison is in [section 5](#5-fill-completion-cheaper-readback-and-correct-repair-port-088f); the original test record is [preserved here](z80-rom.md#block-copy-and-fill-in-the-80-column-console).

### GCR translation: a faster routine was not a useful file-I/O improvement

The retained [GCR overlay](../patches/gcr.asm) selects the zone's skew table during track classification and switches division from 16-bit subtraction to 8-bit subtraction when possible. The regression checks all 1,360 logical sector translations, caller-visible registers, track/sector values and side offsets. It was not rejected for incorrect translation.

In the original PAL VICE 3.8 r44935 experiment, 1,360 calls took **480,611 → 419,971 cycles**, a **12.62%** reduction including identical loop overhead. Yet the first measured file read saved only **78 cycles**, and the repeated read differed by **one cycle**. The baseline, integrated BIOS and true-drive 1571 workload were identical within each pair. The isolated arithmetic improvement did not translate into a meaningful file-read gain in that workload.

The experiment remains reproducible through `make test-runtime`, but `make public` includes only the VDC, insert and block overlays. No file-I/O speedup is advertised for this unshipped patch. [Original measurements and complete-path comparison](z80-rom.md#two-further-in-place-experiments)

### Swiss revision 02: repairing the Z80 window was insufficient

The standalone import commit `1ec573f` records the quarantine decision. The archived Swiss `325172-02` contains four one-bit errors in its Z80 window, including `CPM+.SYS` becoming `BPM+.SYS` and an OUT becoming IN. Replacing the complete window with canonical **unoptimized** code still failed to reach the BIOS entry, as did the optimized window. Thus the surrounding native ROM could not be certified by correcting those four bytes alone. The raw input and a diagnostic reconstruction are retained, but this container is excluded from release. Valid Swiss revision 01 is supplied. [Negative-control outcome and compatibility limits](compatibility.md#excluded-swiss-dump)


## Preserved interface and provenance

These are local project optimizations of Commodore's implementation, migrated from c128-cpm revision `2ee0723`. FastCPM and ZPM provide independent compatibility fixtures, rather than the origin of these ROM patches. Build assertions retain the original reset/loader, public entries and the CPU-switch template at `$0EE5–$0F03` and its RAM destinations. Original source reconstruction, authorship and archive URLs are documented in [provenance.md](provenance.md); compatibility and test coverage are in [compatibility.md](compatibility.md).
