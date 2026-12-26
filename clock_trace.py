from clock_imports import *
def scan(a,b):
 for p in range(a,b,2):
  if rom[p+1]>>4!=13:continue
  v=u(rom,p//4*4+4+4*rom[p])
  desc=names.get(v)
  if 0x856000<=v<0xdf0000:
   txt=rom[rb+v:rb+v+98]
   desc=txt.split(bytes(1))[0] if txt[1] else txt.decode('utf-16le',errors='ignore').split(chr(0))[0]
  if desc and 'NP_Printf' not in str(desc):print(p,hex(v),desc)
if __name__=='__main__':
 print([(p,list(loads(p))) for p in refs(53858744-cb)])
 scan(53907900,53908900)
def wrefs(value,a=53486080,b=62157312):
 for p in range(a,b,2):
  if rom[p+1]>>4==9 and struct.unpack_from('<H',rom,p+4+2*rom[p])[0]==value:yield p
