BITS 32
org 0x9adaf
mov eax,[ebp-0x10]
call 0x13DF00
mov [ebp-0xc],eax
times 26-($-$$) nop

