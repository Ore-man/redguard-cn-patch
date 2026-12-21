BITS 32
org 0x89fdb
mov eax,[ebp-8]
call 0x13DF00
mov [ebp-0x2c],eax
times 26-($-$$) nop

