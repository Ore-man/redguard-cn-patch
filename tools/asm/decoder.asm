BITS 32
org 0x13DF00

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
    cmp cl, 6
    ja .triple
    ; two-byte form: 0x01..0x06 + one continuation byte
    movzx edx, byte [ebx+1]
    cmp dl, 0x7F
    je .two_7f
    cmp dl, 0x0E
    jb .fallback
    cmp dl, 0x1F
    ja .fallback
    sub edx, 0x0E
    jmp .two_ok
.two_7f:
    mov edx, 18
.two_ok:
    movzx eax, byte [ebx]
    dec eax
    imul eax, eax, 19
    add eax, edx
    add eax, 224
    jmp .done
.triple:
    ; three-byte form: 0x07..0x08 + two continuation bytes
    movzx edx, byte [ebx+1]
    cmp dl, 0x7F
    je .t1_7f
    cmp dl, 0x0E
    jb .fallback
    cmp dl, 0x1F
    ja .fallback
    sub edx, 0x0E
    jmp .t1_ok
.t1_7f:
    mov edx, 18
.t1_ok:
    movzx ecx, byte [ebx+2]
    cmp cl, 0x7F
    je .t2_7f
    cmp cl, 0x0E
    jb .fallback
    cmp cl, 0x1F
    ja .fallback
    sub ecx, 0x0E
    jmp .t2_ok
.t2_7f:
    mov ecx, 18
.t2_ok:
    movzx eax, byte [ebx]
    sub eax, 7
    imul eax, eax, 361
    imul edx, edx, 19
    add eax, edx
    add eax, ecx
    add eax, 338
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
    ; tools/patch_rgfx_dbc.py rewrites this immediate to charset disabled_id.
    mov eax, 859
.done:
    pop edx
    pop ecx
    pop ebx
    ret

