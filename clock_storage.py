from clock_lib import *
def dll_exports(libname):
 secs=list(sections(libname))
 def pos(x):
  for p,r,s,v in secs:
   if r<=x<r+s:return p+x-r
  raise ValueError(hex(x))
 for j in range(h+84,h+84+32*u(rom,h+16),32):
  n=u(rom,j+16)-base
  if rom[n:rom.index(bytes(1),n)].lower()==libname.lower().encode():break
 else:raise KeyError(libname)
 a=pos(u(rom,u(rom,j+20)-base+36))
 f,n,o=[pos(u(rom,a+i)) for i in [28,32,36]]
 for i in range(u(rom,a+24)):
  b=pos(u(rom,n+4*i))
  idx=struct.unpack_from('<H',rom,o+2*i)[0]
  yield rom[b:rom.index(bytes(1),b)].decode(),idx+u(rom,a+16),u(rom,f+idx*4)
def core():
 syms={i:s for s,i,_ in dll_exports('coredll.dll')}
 a=rb+65536+0xddd1cc
 v=0xe0fe3c
 while u(rom,a):
  yield v,syms.get(u(rom,a)&0xffff,'?')
  v+=4;a+=4
if __name__=='__main__':
 print([(hex(v),s) for v,s in core() if any(x in s.lower() for x in ('file','reg','handle','flush','fopen','fread','fwrite','fclose'))])
def addr(lib,v):
 for p,r,s,va in sections(lib):
  if va<=v<va+s:return p+v-va
 raise ValueError(hex(v))
def ap(v):return addr('AplLib.dll',v)
def ns(v):return 25780736+v-4096
def root_path():
 # AL_FilePath::Instance -> vtable +96. Argument 1 at 53908078.
 assert rom[53908078:53908080]==bytes.fromhex('01e5')
 assert ap(u(rom,ap(0x41ff1408)+96))==31305660
 assert u(rom,0x1ddb038)==0x4208671c
 p,r,s,va=list(sections('AplLib.dll'))[2]
 size=int.from_bytes(rom[p:p+3],'little')
 j=p+3*((size+4095)//4096)
 count=int.from_bytes(rom[j:j+3],'little')
 mem=unpack(rom[p:p+count],16)
 q=ap(u(mem,0x4208671c-va))
 result=rom[q:q+12].decode('utf-16le').rstrip(chr(0))
 assert result==chr(92)+'NAND'
 return result
