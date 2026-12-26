from pathlib import Path
import struct,csv
jp=Path('original/NAVIVUP/AVICRZ09/PLATFORM/Fonts/JP')
alt=Path('analysis/forumJP')
codes=[1025,1105,*range(1040,1104)]
def glyphs(d):
 start=struct.unpack_from('<I',d,100)[0]
 res={}
 for i,(off,) in enumerate(struct.iter_unpack('<I',d[104:start])):
  if off==0xffffffff:continue
  p=start+off
  length=struct.unpack_from('<I',d,p+5)[0]
  assert p+9+length<=len(d)
  res[i]=(p,d[p:p+9+length])
 return res

def repack(d,donor):
 a=glyphs(d);start=int.from_bytes(d[100:104],'little')
 buf=bytearray(d[:start])
 for i,(p,g) in sorted(a.items(),key=lambda x:x[1][0]):
  struct.pack_into('<I',buf,104+4*i,len(buf)-start)
  buf.extend(donor[i][1] if i in codes else g)
 return bytes(buf)
out=Path('ru/mbf-test/JP');out.mkdir(exist_ok=True,parents=True)
metrics={}
for p in sorted(jp.glob('*.mbf')):
 d=p.read_bytes();s=(alt/p.name).read_bytes()
 if d[84:92]!=s[84:92]:
  print('SKIP size mismatch:',p.name);continue
 a=glyphs(d);b=glyphs(s)
 assert repack(d,a)==d
 new=repack(d,b);c=glyphs(new)
 assert a.keys()==c.keys() and all(c[i][1]==(b if i in codes else a)[i][1] for i in a)
 (out/p.name).write_bytes(new)
 metrics[p.name]=c
print(len(metrics),'verified')
with open('ru/layout.csv',encoding='utf-8-sig',newline='') as f,open('ru/mbf-test/width.csv','w',encoding='utf-8-sig',newline='') as g:
 w=csv.writer(g,delimiter=';');w.writerow(['Текст','Поле','Файл','Ширина MBF','Результат','Экран'])
 from collections import Counter
 counter=Counter()
 for row in list(csv.reader(f,delimiter=';'))[1:]:
  text,width,font=row[2],int(row[3]),row[5]
  nm='HRCJK'+font.split('_')[-1].upper()+('F' if font.startswith('M') else '')+'.mbf'
  m=metrics.get(nm);px=''
  if not m:status='Нет точного соответствия'
  elif any(ord(ch) not in m for ch in text if ch!="\n"):status='Нет символа'
  else:
   px=max(sum(m[ord(ch)][1][4] for ch in line) for line in text.splitlines())
   status='Риск' if px>width-4 else 'Проходит'
  w.writerow([text,width,nm,px,status,row[8]]);counter[status]+=1
 print(counter)
