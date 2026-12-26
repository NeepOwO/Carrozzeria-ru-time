from pathlib import Path
import json,csv,hashlib,struct,collections,re
exec(Path('layout_ru.py').read_text(encoding='utf8').split('import sys,math')[0])
for p,n,w,k,c,r,f,q in tables(src):
 if n==b'CONST_ImageID':ids=[original[struct.unpack_from('<I',src,q+i*w)[0]] for i in range(r)]
 if n==b'CONST_ImageDB_Alignment':al=[struct.unpack_from('<4H',src,q+i*w) for i in range(r)]

pack=Path('ice02')
meta=json.loads((pack/'changes.json').read_text())
arc='NAVIVUP/AVICRZ09/APL/Resource/Mame/image.iarc'
srcA=(Path('original')/arc).read_bytes()
mod=(pack/arc).read_bytes()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(srcA)==meta['original'] and sha(mod)==meta['ice']
data=struct.unpack_from('<I',mod,36)[0]
assert len(srcA)==len(mod) and srcA[:data]==mod[:data]
pos=data
changed=set()
for r in sorted(meta['files'],key=lambda x:x['pos']):
 i=r['pos'];e=i+r['len']
 assert i>=pos and mod[pos:i]==srcA[pos:i]
 assert sha(mod[i:e])==r['ice'] and sha(srcA[i:e])==r['original']
 if r['path'].endswith('.gif'):
  assert srcA[i:i+13]==mod[i:i+13]
  assert srcA[i+13+3*(2**((mod[i+10]&7)+1)):e]==mod[i+13+3*(2**((mod[i+10]&7)+1)):e]
 else:assert mod[i:i+54]==srcA[i:i+54]
 changed.add(r['path']);pos=e
assert mod[pos:]==srcA[pos:]
def canon(s):return re.sub(r'_+0?8x0?1','',Path(s).stem).lower()
files={canon(path):path for path in changed}
direct=collections.defaultdict(set);child=collections.defaultdict(set)
for n,v in layouts.items():
 for i,x in enumerate(v):
  key=nm(x)
  if key in layouts:child[n].add(key)
  if key.startswith(('P08_','P16_','P24_','P32_')) and canon(key) in files:direct[n].add(files[canon(key)])
  if x in (0x750800,0x750a00) and i>1 and i+1<len(v):
   ix=v[i+1]
   if nm(v[i-1])=='CONST_ImageDB_Alignment' and ix<len(al):direct[n].update(original.get(y) for y in al[ix] if original.get(y) in changed)
   if nm(v[i-1])=='CONST_ImageID' and ix<len(ids) and ids[ix] in changed:direct[n].add(ids[ix])
def allrefs(n,seen):
 if n in seen:return set()
 seen.add(n)
 return direct[n].union(*(allrefs(x,seen) for x in child[n]))
rows=[]
for n in sorted(layouts):
 paths=sorted(allrefs(n,set()))
 rows.append([n,len(direct[n]),len(paths),paths])
(pack/'coverage.js').write_text('const screenData='+json.dumps(rows)+';',encoding='utf8')
with (pack/'coverage.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Макет','Прямые ссылки','Всего с шаблонами','Ресурсы'])
 for n,x,y,paths in rows:w.writerow([n,x,y,' | '.join(paths)])
print(len(rows),sum(bool(r[2]) for r in rows),collections.Counter(n.split('/')[0] for n,x,y,z in rows if not y))
print(collections.Counter(p.split('/')[0] for p in changed))
print([(r[0],r[2]) for r in rows if r[0].startswith('AV/BTAudio')])


