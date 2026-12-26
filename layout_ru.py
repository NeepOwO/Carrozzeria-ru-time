from build_ru import *
b=(base/'analysis/layoutCreators.dat').read_bytes()
lo,st,end=struct.unpack_from('<III',b,4)
keys={m.start()//4:m.group().decode() for m in re.finditer(rb'[ -~]+',b[st:end])}
ls=[(keys[i],lo+v) for i,v in struct.iter_unpack('<II',b[16:lo])]+[('',st)]
layouts={n:struct.unpack_from('<%dI'%((e-p)//4),b,p) for (n,p),(_,e) in zip(ls,ls[1:])}
def dbn(i):
 a=struct.unpack_from('<I',src,4)[0]+16*i
 return src[a:a+140].split(b'\0')[0].decode('ascii','replace')
caps={};addresses={}
for p,n,w,k,c,r,f,q in tables(src):
 if not n.startswith(b'Caption__CONST_CaptionDB_'):continue
 z=p+12+4*((c+7)//8)
 for i in range(r):
  key=dbn(struct.unpack_from('<H',src,z+2*(i^1))[0])
  vals=[original[x] for x in struct.unpack_from('<%dI'%c,src,q+i*w)]
  caps[('#'+n.decode()+'.',key)]=vals
  assert key not in addresses
  addresses[key]=q+i*w
def nm(x):return keys.get(x,'') if x else ''
def labels():
 for n,v in layouts.items():
  for i in range(2,len(v)-1):
   if v[i]>>31 and (a:=nm(v[i]&0x7fffffff)).startswith('#Caption__CONST_CaptionDB_'):
    key=nm(v[i+1])
    for h in range(i-1,0,-1):
     if v[h]&32768 and v[h]>>16 in (100,101,1020,1010,104,105,106,102):break
    yield n,v,i,h,a,key

import sys,math
sys.path.insert(0,str(base/'.deps'))
from fontTools.ttLib import TTCollection
faces=TTCollection(out/'HiraUDSansPIZhJaKo-W4.RU.ttc').fonts
def measure(txt,font):
 f=faces[int(font.startswith('M'))]
 size=int(font.split('_')[-1].split('x')[0])
 return max(sum(f['hmtx'][f.getBestCmap().get(ord(ch),'.notdef')][0] for ch in line)*size/2048 for line in txt.split('\n'))
def boxes():
 for n,v,i,h,a,k in labels():
  typ=v[h]>>16
  if typ==100:
   prop=nm(v[i-1]>>16) or nm(v[i-2]>>16)
   template=nm(v[h+1])
   t=layouts.get(template,())
   if not prop or not t or t[0]!=v[h+4]:continue
   cand=[j for j,x in enumerate(t) if x>>16==1020 and x&32768 and any(y==0x8000009e and nm(t[l+1])==prop for l,y in enumerate(t[j+4:j+8],j+4) if l+1<len(t))]
   if len(cand)!=1:continue
   j=cand[0]
  elif typ==1020 and i-h in (5,6):
   j=h;t=v;template=n
  else:continue
  w,ht=t[j+3]>>16,t[j+3]&65535
  if not (10<=w<=832 and 10<=ht<=483):continue
  def fonts(words):return set(nm(y) for y in words if re.fullmatch('[PM]_FONT_[0-9]+x[0-9]+',nm(y)))
  choices=fonts(t[j+4:j+14])
  if not choices and typ==100:
   choices=fonts(t[:t[4]//4])
   overrides=fonts(v[h+5:i+10])
   if overrides:choices=overrides
  if len(choices)!=1:continue
  font=next(iter(choices))
  jp=caps[a,k][1]
  yield jp,w,ht,font,n,template,k
def readtr():
 with (out/'catalog.csv').open(encoding='utf-8-sig',newline='') as f:return {r[2]:r[3] for r in list(csv.reader(f,delimiter=';'))[1:]}
def limits(tr):
 m={}
 for jp,w,ht,font,*_ in boxes():
  if jp not in tr:continue
  txt=tr[jp] or jp
  val=(round(measure(txt,font)/(w-4),3),w,font,txt)
  m[jp]=max(m.get(jp,val),val)
 return m

import html
from fontTools.pens.svgPathPen import SVGPathPen
tr=readtr()
short=dict(pair.split('=',1) for pair in (out/'compact.txt').read_text(encoding='utf-8-sig').strip().split('|'))
short.update(third('tiny3.txt'))
short.update({k:v.replace('\\n','\n') for k,v in third('fix3.txt').items()})
base_db=(out/'initDB.ru.draft.dat').read_bytes()
db=bytearray(base_db)
allboxes=list(boxes())
groups=collections.defaultdict(list)
for row in allboxes:
 if tr.get(row[0]):groups[row[-1]].append(row)
def fits(txt,rows):
 return all(measure(txt,font)<=w-4 for _,w,h,font,*_ in rows)
edits={};pool={};result=[]
for key,rows in groups.items():
 jp=rows[0][0];full=tr[jp];txt=full
 if (not fits(full,rows) or jp in {'通常表示','放送局選択'}) and jp in short:
  candidate=short[jp]
  if all(measure(candidate,r[3])<measure(full,r[3]) for r in rows):
   txt=candidate
   assert txt.count('%')==full.count('%') and all(ord(c) in face.getBestCmap() for c in txt if c!='\n' for face in faces)
   if txt not in pool:
    pool[txt]=(len(db)-start)//4
    db.extend(pack_text(txt))
   addr=addresses[key]
   for i in range(addr+4,addr+132,4):
    if original[struct.unpack_from('<I',src,i)[0]]==jp:
     edits[i]=txt
     struct.pack_into('<I',db,i,pool[txt])
 for _,w,h,font,n,t,k in rows:
  result.append((jp,full,txt,w,h,font,round(measure(full,font),2),round(measure(txt,font),2),n,t,k))
old={x:t[:-1] for x,t in entries(base_db).items()}
new={x:t[:-1] for x,t in entries(db).items()}
seen=set()
for (i,x,n),(ii,y,nn) in zip(refs(base_db),refs(db),strict=True):
 assert (i,n)==(ii,nn) and new[y]==edits.get(i,old[x])
 if y!=x:seen.add(i)
assert seen==set(edits)
(out/'initDB.ru.layout.draft.dat').write_bytes(db)
with (out/'layout.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.writer(f,delimiter=';')
 wr.writerow(['JP','Полный перевод','На кнопке','Ширина','Высота','Шрифт','Было, px','Стало, px','Экран','Шаблон','Ключ','Статус'])
 for r in result:wr.writerow([*r,'Риск' if r[7]>r[3]-4 else 'По ширине проходит'])
print('boxes,keys,translations,shortkeys,edits,before,after',len(allboxes),len(groups),len(set(r[0] for r in result)),len(set(r[-1] for r in result if r[1]!=r[2])),len(edits),sum(r[6]>r[3]-4 for r in result),sum(r[7]>r[3]-4 for r in result),len(result))
print(sorted(set((r[0][:5],r[2],r[3]) for r in result if r[7]>r[3]-4)))
from fontTools.pens.svgPathPen import SVGPathPen
from functools import lru_cache
@lru_cache(None)
def outline(fi,ch):
 f=faces[fi];gs=f.getGlyphSet();g=f.getBestCmap()[ord(ch)];p=SVGPathPen(gs);gs[g].draw(p)
 return p.getCommands(),f['hmtx'][g][0]
def sample(text,w,h,font):
 size=int(font.split('_')[-1].split('x')[0]);scale=size/2048
 if '\n' in text:return '<div style="display:block;min-width:0">'+''.join(sample(line,w,h//len(text.splitlines()),font) for line in text.splitlines())+'</div>'
 paths='';x=0
 for ch in text:
  path,step=outline(int(font.startswith('M')),ch)
  paths+=f'<path transform="translate({x} 0)" d="{path}"/>'
  x+=step
 return f'<svg width="{max(w+4,math.ceil(x*scale)+6)}" height="{h+6}"><rect x="1" y="2" width="{w}" height="{h}" rx="3" fill="#192d3d" stroke="#52cbb5"/><g fill="#fff" transform="translate(3 {2+h/2+size*.36}) scale({scale} -{scale})">{paths}</g></svg>'
doc="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>AVIC-RZ501 · Макеты</title>
<style>body{background:#101820;color:#dbe7ee;font:16px system-ui;margin:3vw auto;max-width:1050px;padding:12px}header{position:sticky;top:0;background:#101820;padding:14px 0;z-index:2}input,select{background:#253846;color:white;border:1px solid #547182;padding:9px;border-radius:6px;margin:3px}article{padding:18px 0;border-top:1px solid #365163;overflow:auto}div{display:grid;grid-template-columns:1fr 1fr;gap:14px;min-width:600px}small{color:#a7bac7;display:block;margin:6px 0}strong{color:#64d9c4}article[data-state=risk] strong{color:#ffb579}svg{display:block;margin-top:8px}section{overflow:auto}p{line-height:1.55}</style>
<h1>AVIC-RZ501 · Подписи в макетах</h1><p>Рамка показывает расчётное поле текста с запасом в 2 пикселя по краям. Слева полный перевод, справа вариант для этого элемента. Контуры взяты из пробного шрифта. Высота, обрезка и масштабирование в самой магнитоле требуют проверки.</p>
<header><input id="q" placeholder="Текст, экран или ключ"><select id="mode"><option value="">Все размещения</option><option value="risk">Риск обрезки</option><option value="fit">Адаптированы</option><option value="same">Без сокращений</option></select> <strong id="num"></strong></header>"""
for jp,full,txt,w,h,font,a,z,n,t,key in sorted(result,key=lambda r:(r[7]<=r[3]-4,r[1]==r[2],r[8])):
 state='risk' if z>w-4 else 'fit' if txt!=full else 'same'
 label={'risk':'Проверить ширину','fit':'Сокращено','same':'Помещается по расчёту'}[state]
 doc+=f'<article data-state="{state}"><strong>{label}</strong> · {html.escape(jp)} · {w} × {h} · {font}<small>{html.escape(n)} · {html.escape(t)} · {key}</small><div>'
 for text,width in [(full,a),(txt,z)]:
  doc+=f'<section>{html.escape(text)} · {width:.1f} px{sample(text,w,h,font)}</section>'
 doc+='</div></article>'
doc+='<script>function update(){let count=0;for(let el of document.querySelectorAll("article")){el.hidden=!!(mode.value&&mode.value!==el.dataset.state)||!el.textContent.toLowerCase().includes(q.value.toLowerCase());if(!el.hidden)count++}num.textContent=count}mode.onchange=q.oninput=update;update()</script></html>'
(out/'layout.html').write_text(doc,encoding='utf8')

