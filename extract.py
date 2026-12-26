from pathlib import Path
root=Path("original/NAVIVUP/AVICRZ09")
import re,struct
d=(root/'PLATFORM/PS140PLT.PRG').read_bytes()
def u(i,n=1):return struct.unpack_from('<%dI'%n,d,i)
h=0x200+u(0x248)[0];base=u(h+8)[0]-512
files=[]
for j in range(u(h+48)[0]):
 attr,t1,t2,size,csize,name,pos=u(h+84+32*u(h+16)[0]+28*j,7)
 name=d[name-base:d.index(b'\0',name-base)].decode('ascii'); pos-=base
 files.append((name,size,csize,pos))
out=Path('analysis');out.mkdir(exist_ok=True)
with (out/'rom.tsv').open('w') as f:
 for name,size,csize,pos in files:
  print(name,size,csize,pos,sep='\t',file=f)
  if name in ['initDB.dat','layoutCreators.dat'] or name.startswith('Hira'):
   buf=d[pos:pos+csize];(out/(name+'.compressed')).write_bytes(buf)
   start=((size+4095)//4096+1)*3;print(name,start,buf[start:start+32])
a=(root/'APL/Resource/Mame/image.iarc').read_bytes()
_,_,n,_,_,table,span,names,_,data,_=struct.unpack_from('<11I',a)
from collections import Counter
cnt=Counter()
with (out/'images.tsv').open('w',encoding='utf-8-sig') as f:
 for i in range(span//16):
  flag,no,offset,size=struct.unpack_from('<4I',a,table+i*16)
  name=a[names+no:names+no+512].decode('utf-16le','replace').split('\0')[0]
  b=a[data+offset:data+offset+size]
  path=out/'graphics'/name
  assert name and path.resolve().is_relative_to((out/'graphics').resolve()) and len(b)==size
  cnt[(path.suffix,b[:3])]+=1
  path.parent.mkdir(parents=True,exist_ok=True)
  if path.exists() and path.read_bytes()!=b: path=path.with_name(str(i)+'_'+path.name)
  path.write_bytes(b)
  print(i,path,size,sep='\t',file=f)
print(span//16,Counter(k[0] for k,v in cnt.items() for _ in range(v)))

