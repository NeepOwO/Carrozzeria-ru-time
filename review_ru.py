from build_ru import *
import sys,html
sys.path.insert(0,str(base/'.deps'))
from fontTools.ttLib import TTCollection
from fontTools.pens.svgPathPen import SVGPathPen
fonts=TTCollection(out/'HiraUDSansPIZhJaKo-W4.RU.ttc').fonts
db=(out/'initDB.ru.draft.dat').read_bytes()
with (out/'catalog.csv').open(encoding='utf-8-sig',newline='') as f:
 rows=[r for r in list(csv.reader(f,delimiter=';'))[1:] if r[3]]
translations={r[2]:r[3] for r in rows}
assert len(translations)==len(rows)
records={x:t[:-1] for x,t in entries(db).items()}
# Read each referenced string independently of the rebuild mapping.
for i,x,n in pointers:
 ref=int.from_bytes(db[i:i+4],'little')
 assert records[ref]==translations.get(original[x],original[x])
for f in fonts:
 assert all(ord(ch) in f.getBestCmap() for t in translations.values() for ch in t)
f=fonts[0];cmap=f.getBestCmap();gs=f.getGlyphSet()
def draw(t):
 x=0;svg=''
 for ch in t:
  name=cmap[ord(ch)];p=SVGPathPen(gs);gs[name].draw(p)
  svg+=f'<path transform="translate({x} 0)" d="{p.getCommands()}"/>'
  x+=f['hmtx'][name][0]
 return x,svg
items=[]
for a,b,j,r,count,diff in rows:
 x,_=draw(j.replace("\n"," "));y,s=draw(r)
 items.append((y/x,j,r,x,y,s))
title='AVIC-RZ501 · Проверка надписей'
doc=f'''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>{title}</title>
<style>body{{margin:3vw auto;background:#101722;color:#e3ecff;font:16px system-ui;max-width:980px;padding:12px}}section{{padding:14px;border-bottom:1px solid #475261;overflow:auto}}svg{{display:block;fill:#fff;margin-top:8px}}b{{color:#f3be75}}header{{position:sticky;top:0;background:#101722;padding:12px 0}}input{{padding:9px;background:#23314c;color:white;border:0}}span{{color:#9df2d2}}</style>
<h1>{title}</h1>Показаны все переводы в пробном основном шрифте. Черта отмечает ширину японской надписи, а не границу кнопки. Сначала идут строки с наибольшим относительным ростом ширины.
<header><input id="query" placeholder="Поиск по тексту"> <label><input id="wide" type="checkbox"> Шире оригинала</label> <span id="total"></span></header>'''
for ratio,j,r,x,y,s in sorted(items,reverse=True):
 doc+=f'<section data-wide="{int(y>x)}">{html.escape(j)} · {html.escape(r)} <b>{ratio-1:+.0%}</b><svg width="{max(x,y)/80+4}" height="38" viewBox="0 0 {max(x,y)+320} 3040"><g transform="translate(0 2310) scale(1 -1)">{s}</g><path stroke="#f3be75" stroke-width="65" d="M{x} 0v3040"/></svg></section>'
doc+='''<script>function show(){let n=0;for(let el of document.querySelectorAll('section')){el.hidden=(wide.checked&&el.dataset.wide==='0')||!el.textContent.toLowerCase().includes(query.value.toLowerCase());if(!el.hidden)n++}total.textContent=n}query.oninput=wide.onchange=show;show()</script>'''
(out/'review.html').write_text(doc,encoding='utf8')
print(len(rows),sum(v[0]>1 for v in items),sum(v[0]>1.5 for v in items),len(doc))
print([(j,r,round(z,2)) for z,j,r,*_ in sorted(items,reverse=True)[:8]])
