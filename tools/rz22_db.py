from pathlib import Path
import struct,re,csv,hashlib,collections
base=Path(__file__).resolve().parent
src=(base/'analysis/initDB.dat').read_bytes()
out=base/'ru'
start=struct.unpack_from('<I',src,8)[0]
if not __debug__: raise RuntimeError('Enable validation')
def tables(b):
 end,st=struct.unpack_from('<II',b,4)
 p=12
 while p<end:
  n,w,k,c,r,flag=struct.unpack_from('<I4HI',b,p)
  name=b[end+n*16:end+n*16+120].split(b'\0')[0]
  q=p+12+4*((c+7)//8)+4*((c+1)//2+((r+1)//2 if k&2 else 0))
  yield p,name,w,k,c,r,flag,q
  p=q+w*r
 assert p==end
def refs(b):
 for p,n,w,k,c,r,f,q in tables(b):
  types=''.join('%08x'%v for v in struct.unpack_from('<%dI'%((c+7)//8),b,p+12))[:c]
  off=0
  for t in types:
   if t in '023':off=(off+3)//4*4
   if t=='2':
    for i in range(q+off,q+off+w*r,w):
     yield i,struct.unpack_from('<I',b,i)[0],n
   off+=dict(zip('0123456789',[4,1,4,4,2,1,2,1,4,4]))[t]
  assert (off+3)//4*4==w,(n,types,w,off)

def entries(b):
 text=b[start:].decode('utf-16le')
 return {m.start()//2:m.group() for m in re.finditer('[^\0\uffff]*\0',text) for _ in [None]}
def pack_text(t):
 raw=t.encode('utf-16le')+b'\0\0'
 return raw+b'\xff'*(-len(raw)%4)
original={x:t[:-1] for x,t in entries(src).items()}
