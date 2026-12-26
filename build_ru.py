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
assert len(original)==21891 and len(list(tables(src)))==1543
pointers=list(refs(src))
assert len(pointers)==268531 and len(set(i for i,_,_ in pointers))==len(pointers)
assert all(x in original for _,x,_ in pointers)
def build(trans):
 buf=bytearray(src[:start])
 mapping={}
 for x,t in original.items():
  mapping[x]=(len(buf)-start)//4
  buf+=pack_text(trans.get(t,t))
 for i,x,n in pointers:
  struct.pack_into('<I',buf,i,mapping[x])
 return bytes(buf)
assert build({})==src
print('Original round trip OK')
def third(n):
 import json
 a=json.loads((out/'pending715.json').read_text(encoding='utf8'))
 items=(out/n).read_text(encoding='utf-8-sig').strip().split('|')
 result={a[int(i)]:r for i,r in (x.split(' ',1) for x in items)}
 assert len(result)==len(items)
 return result
def main():
 with (out/'strings.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.reader(f,delimiter=';'))[1:]
 tr={a:r for _,a,r,*_ in rows if r}
 for pair in (out/'additional.txt').read_text(encoding='utf-8-sig').strip().split('|'):
  a,r=pair.strip().split('=',1)
  assert a not in tr and r and a in original.values(),a
  tr[a]=r
 for pair in (out/'short.txt').read_text(encoding='utf-8-sig').strip().split('|'):
  a,r=pair.split('=',1)
  assert a in tr and r
  tr[a]=r
 for pair in '|'.join((out/n).read_text(encoding='utf-8-sig').strip() for n in ('more.txt','batch2.txt')).split('|'):
  a,r=pair.split('=',1)
  assert a not in tr and r and a in original.values(),a
  tr[a]=r
 for a,r in (third('manual3.txt')|third('bt.txt')).items():
  assert a not in tr and a in original.values()
  tr[a]=r
 fmt=lambda t: re.findall(r'%[-+0-9.]*[a-zA-Z%]',t)
 for a,r in tr.items():
  assert fmt(a)==fmt(r) and not set(r)&{'\0','\uffff'},a
 dest=build(tr)
 new={x:t[:-1] for x,t in entries(dest).items()}
 assert list(new.values())==[tr.get(v,v) for v in original.values()]
 counts=collections.Counter()
 for (i,x,n),(ii,y,nn) in zip(pointers,refs(dest),strict=True):
  assert (i,n)==(ii,nn) and new[y]==tr.get(original[x],original[x]),i
  counts[original[x]]+=1
 assert all(counts[t] for t in tr)
 pos=dict(zip(original,new))
 with (out/'catalog.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';')
  w.writerow(['Адрес JP','Адрес RU','Японский','Русский','Ссылки','Разница, байт с выравниванием'])
  for addr,a,*_ in rows:
   x=(int(addr,16)-start)//4
   assert original[x]==a
   w.writerow([addr,hex(start+4*pos[x]),a,tr.get(a,''),counts[a],len(pack_text(tr.get(a,a)))-len(pack_text(a))])
 (out/'initDB.ru.draft.dat').write_bytes(dest)
 print(len(src),len(dest),len(tr),sum(counts[t] for t in tr),sum(len(t)<len(r) for t,r in tr.items()),'verified')
if __name__=='__main__':main()

