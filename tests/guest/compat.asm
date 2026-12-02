; Injected as an ordinary transient at $0100 after the OS enters its CCP.
; All operating-system calls use BDOS; no modified disk BIOS is required.
        org $100
        include "fixture.inc"
        ld sp,$7ff0
        ld hl,$c9c9
        ld ($5f01),hl
        ld ($5f03),hl
        ; CCP normally resets the multi-sector count after loading itself.
        ld de,1
        ld c,44
        call 5
        ld de,$8000
        ld c,26
        call 5
        ld de,fcb
        ld c,15
        call 5
        inc a
        jp z,$5f04
        ld bc,records
record:
        push bc
        ld de,fcb
        ld c,20
        call 5
        or a
        jp nz,$5f04
        ld hl,$8000
        ld de,(sum)
        ld b,128
bytes:
        ld a,(hl)
        add a,e
        ld e,a
        jr nc,no_carry
        inc d
no_carry:
        inc hl
        djnz bytes
        ld (sum),de
        pop bc
        dec bc
        ld a,b
        or c
        jr nz,record
        ld hl,(sum)
        ld de,checksum
        or a
        sbc hl,de
        jp nz,$5f04
        ld de,fcb
        ld c,16
        call 5
        call $5f01
        ld bc,1024
chars:
        push bc
        ld e,'X'
        ld c,2
        call 5
        pop bc
        dec bc
        ld a,b
        or c
        jr nz,chars
        call $5f02
        ld de,commands
        ld c,9
        call 5
        call $5f03
        jp $5f05
sum:    dw 0
fcb:    db 1,"PIP     COM"
        defs 24,0
commands:
        db 27,'=',42,39,27,'Q',27,'T',27,'E',27,'R'
        db 27,'=',55,32,10,27,'*','ROM ABI OK','$'
