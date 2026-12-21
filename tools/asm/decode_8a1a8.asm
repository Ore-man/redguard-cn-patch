BITS 32
org 0x8a3b7
mov eax,[ebp-8]
call 0x13DF00
mov [ebp-0x24],eax
times 26-($-$$) nop

