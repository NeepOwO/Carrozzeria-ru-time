import sys
from pathlib import Path
sys.path.insert(0,'.deps')
from fontTools.ttLib import TTCollection
from fontTools.pens.svgPathPen import SVGPathPen
src=next(Path('analysis').glob('*.ttc'))
out=Path('ru');out.mkdir(exist_ok=True)
orig=TTCollection(src)
new=TTCollection(src,shareTables=False)
codes=[1025,1105,*range(1040,1104)]
for f in new.fonts:
 cmap=f.getBestCmap()
 for code in codes:
  n=cmap[code];g=f['glyf'][n];w=g.xMax-g.xMin
  assert not g.isComposite()
  pad=min(155,max(70,(2048-w)//2))
  g.coordinates.translate((pad-g.xMin,0))
  g.recalcBounds(f['glyf'])
  f['hmtx'][n]=(w+pad*2,pad)
dest=out/'HiraUDSansPIZhJaKo-W4.RU.ttc'
new.save(dest)
check=TTCollection(dest)
def line(f,text):
 gs=f.getGlyphSet();c=f.getBestCmap();x=0;svg=''
 for ch in text:
  n=c[ord(ch)];p=SVGPathPen(gs);gs[n].draw(p)
  svg+=f'<path transform="translate({x} 0)" d="{p.getCommands()}"/>'
  x+=f['hmtx'][n][0]
 return svg,x
html='<meta charset=utf-8><title>AVIC-RZ501</title><style>body{background:#121822;color:#dce7f3;font:16px system-ui;max-width:850px;margin:4vw auto;padding:10px}svg{width:100%;fill:#fff}section{background:#202d40;padding:18px;margin:15px 0;border-radius:12px}b{color:#70e1d5}</style><h1>AVIC-RZ501 · Кириллица</h1>Верхняя строка — оригинал, нижняя — пробная версия. Размер букв одинаковый. Процент показывает сокращение ширины строки.'
for i,(a,b) in enumerate(zip(orig.fonts,check.fonts)):
 assert len(check.fonts)==2
 names={a.getBestCmap()[c] for c in codes}
 assert all(a['hmtx'][n]==b['hmtx'][n] for n in a.getGlyphOrder() if n not in names)
 for n in names:
  ga=a['glyf'][n];gb=b['glyf'][n]
  assert [(x-ga.xMin,y) for x,y in ga.coordinates]==[(x-gb.xMin,y) for x,y in gb.coordinates]
 html+='<h2>'+['Основной','Mono'][i]+'</h2>'
 for text in ['Настройки звука','Подключение Bluetooth','Громкость','Ёжик, Щука, Йошкар-Ола','Камера заднего вида']:
  p,x=line(a,text);q,y=line(b,text);print(i,text,round(100*(1-y/x)))
  html+=f'<section><b>−{1-y/x:.0%}</b><svg viewBox="0 0 48000 5800"><g transform="translate(0 2100) scale(1 -1)">{p}</g><g transform="translate(0 5050) scale(1 -1)">{q}</g></svg></section>'
(out/'preview.html').write_text(html,encoding='utf8')
