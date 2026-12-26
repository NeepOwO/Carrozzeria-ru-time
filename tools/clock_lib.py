from lab_sh import *
h=512+u(rom,584)
base=u(rom,h+8)-512
def sections(name):
 for j in range(u(rom,h+16)):
  e=h+84+32*j;n=u(rom,e+16)-base
  if rom[n:rom.index(bytes(1),n)].lower()==name.lower().encode():
   for k in range(struct.unpack_from('<H',rom,u(rom,e+20)-base)[0]):
    a,r,s,p,v,f=struct.unpack_from('<6I',rom,u(rom,e+24)-base+24*k)
    yield p-base,r,a,v
for j in range(u(rom,h+16)):
 e=h+84+32*j;n=u(rom,e+16)-base
 name=rom[n:rom.index(bytes(1),n)].decode()
 a=u(rom,e+24)-base
 for k in range(struct.unpack_from('<H',rom,u(rom,e+20)-base)[0]):
  p=u(rom,a+12)-base
  if p<=26160367<p+u(rom,a+8):lib=name
  a+=24
sects=list(sections(lib))
def filepos(x):
 for p,r,s,v in sects:
  if r<=x<r+s:return p+x-r
def exports():
 for p,r,s,v in sects:
  if p<26160367<p+s:
   for a in range(p,26160367,4):
    if u(rom,a+12)==0 or filepos(u(rom,a+12))==None:continue
    q=filepos(u(rom,a+12))
    if rom[q:q+len(lib)].lower()!=lib.lower().encode():continue
    f,n,o=[filepos(u(rom,a+i)) for i in [28,32,36]]
    for i in range(u(rom,a+24)):
     b=filepos(u(rom,n+4*i))
     yield rom[b:rom.index(bytes(1),b)].decode(),filepos(u(rom,f+4*struct.unpack_from('<H',rom,o+2*i)[0]))
    return
ex=dict(exports())
if __name__=='__main__':
 print(lib,sects)
 for k,v in ex.items():
  if 'TimeOffset' in k or 'GetUserTime@' in k:print(k,v)
