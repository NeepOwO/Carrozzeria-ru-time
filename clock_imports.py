from lab_sh import *
def imports():
 p=68015084
 while u(rom,p):
  j=u(rom,p)+rb+65536
  v=u(rom,p+16)+65536
  while u(rom,j):
   q=u(rom,j)+rb+65538
   if q<len(rom):yield v,rom[q:rom.index(b'\0',q)].decode('ascii')
   v+=4;j+=4
  p+=20
names=dict(imports())
if __name__=='__main__':
 for k,v in names.items():
  if 0xe108cc<=k<=0xe108f4 or 'TimeZone' in v or 'LocalTime' in v or 'TimeOffset' in v or 'Clock' in v or k in (0xe10074,0xe1003c):print(hex(k),v)
