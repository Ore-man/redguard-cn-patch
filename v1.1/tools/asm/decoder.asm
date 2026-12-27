BITS 32
org 0x13DF00

; Redguard v1.1 full-text DBCS decoder.
; Every lead byte 0x01..0x08 introduces a three-byte glyph code:
;   lead + continuation + continuation
;   glyph = 224 + (lead-1)*324 + c1*18 + c2
; Continuation alphabet: 0x0E..0x19, 0x1B..0x1F, 0x7F.  Ctrl-Z (0x1A) is
; deliberately not used because movie subtitles are stored in text-mode
; MENU.INI.  Capacity is 8*18*18 = 2,592 new glyphs (IDs 224..2815).

decoder:
    push ebx
    push ecx
    push edx
    mov ebx, eax
    movzx ecx, byte [ebx]
    cmp cl, 8
    ja .normal_or_cont
    cmp cl, 1
    jb .normal_or_cont

    ; all lead bytes 0x01..0x08 are three-byte codes
    movzx edx, byte [ebx+1]
    cmp dl, 0x7F
    je .t1_7f
    cmp dl, 0x0E
    jb .fallback
    cmp dl, 0x1A
    je .fallback
    cmp dl, 0x1F
    ja .fallback
    cmp dl, 0x1B
    jb .t1_low
    sub edx, 0x0F
    jmp .t1_ok
.t1_low:
    sub edx, 0x0E
    jmp .t1_ok
.t1_7f:
    mov edx, 17
.t1_ok:
    movzx ecx, byte [ebx+2]
    cmp cl, 0x7F
    je .t2_7f
    cmp cl, 0x0E
    jb .fallback
    cmp cl, 0x1A
    je .fallback
    cmp cl, 0x1F
    ja .fallback
    cmp cl, 0x1B
    jb .t2_low
    sub ecx, 0x0F
    jmp .t2_ok
.t2_low:
    sub ecx, 0x0E
    jmp .t2_ok
.t2_7f:
    mov ecx, 17
.t2_ok:
    movzx eax, byte [ebx]
    dec eax
    imul eax, eax, 324
    imul edx, edx, 18
    add eax, edx
    add eax, ecx
    add eax, 224
    jmp .done

.normal_or_cont:
    cmp cl, 0x7F
    je .disabled
    cmp cl, 0x0E
    jb .normal
    cmp cl, 0x1F
    jbe .disabled
    jmp .normal
.fallback:
    movzx eax, byte [ebx]
    sub eax, 32
    jmp .done
.normal:
    movzx eax, byte [ebx]
    sub eax, 32
    jmp .done
.disabled:
    ; patcher rewrites this immediate to charset disabled_id.
    mov eax, 859
.done:
    pop edx
    pop ecx
    pop ebx
    ret
