from clock_trace import *
def keys():
 for p in range(53486080,62157312,2):
  if rom[p+1]==0x95:
   v=struct.unpack_from('<H',rom,p+4+2*rom[p])[0]
   if 720<=v<=734:
    for k in range(p-18,p+10,2):
     if rom[k+1]>>4==13:
      x=u(rom,k//4*4+4+4*rom[k])
      if x in (0xe0fae8,0xe0f9b4):yield p,v,'get' if x==0xe0fae8 else 'set'
if __name__=='__main__':
 for row in keys():print(*row)
