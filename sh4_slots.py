"""Check SH-4 delay slots before resolving PC-relative literal operands."""
def check_slots(code,pc):
    if len(code)%2 or pc%2:
        raise ValueError('Unaligned SH-4 code')
    words=[int.from_bytes(code[i:i+2],'little') for i in range(0,len(code),2)]
    def delayed(w):
        return (w>>12 in (10,11) or w>>8 in (0x8d,0x8f)
                or w&0xf0ff in (0x400b,0x402b,0x0003,0x0023)
                or w in (0x000b,0x002b))
    for i,w in enumerate(words):
        if not delayed(w):continue
        pos=pc+2*i+2
        if i+1==len(words):raise ValueError(f'Missing delay slot at {pos:#x}')
        x=words[i+1]
        if (x>>12 in (9,13) or x>>8 in (0xc7,0x89,0x8b,0xc3)
                or delayed(x) or x&0xf0ff in (0x400e,0x4007)):
            raise ValueError(f'Illegal SH-4 delay slot at {pos:#010x}: {w:04x} {x:04x}')
