from universal import *
path=Path('build/Ice02-RU-Universal-lab')
b=layout()
_,_,end,_,screens=parse(b)
def draw(name,old):
 v=screens[name]
 buttons=[]
 for i,a in enumerate(v):
  if a==0x648001 and v[i+1]==0x13f4:
   x,y=divmod(v[i+3],65536)
   label=b[end+4*v[i+7]:end+4*v[i+7]+100].decode('utf-16le','replace').split(chr(0))[0]
   buttons.append(f'<button style="left:{x}px;top:{y}px" data-zone="{label.split()[0].split("+")[1]}">{label}</button>')
 assert len(buttons)==11
 return ''.join(buttons)
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Лёд 02 • AVIC-RZ501</title>
<style>body{font:18px Segoe UI,sans-serif;background:#06111e;color:#dbf5ff;margin:3vw auto;width:min(95%,832px)}article{position:relative;width:832px;height:483px;background:linear-gradient(140deg,#142c40,#06101f);border-radius:8px;overflow:hidden;transform-origin:top left}header{font-size:26px;padding:12px 36px;background:#193549;border-bottom:1px solid #65d8ff}button{position:absolute;width:372px;height:62px;background:linear-gradient(#1b3c58,#112338);border:1px solid #48718c;border-radius:8px;color:white;font:22px Segoe UI;cursor:pointer}button:hover,button.active{background:#155879;border-color:#76edff}time{position:absolute;left:549px;top:409px;width:122px;text-align:center;font-size:30px;color:#88e8ff}small{color:#8fcee2}main{overflow:hidden}</style>
<small>AVIC-RZ501 &nbsp; / &nbsp; ЛЁД 02 &nbsp; / &nbsp; МАКЕТ</small>
<h2>Система → Другие настройки → Часовой пояс</h2>
<p>Раньше здесь была настройка «Часы на видео». Выберите город для проверки местного времени.</p>
<main><article><header>Часовой пояс</header>"""+draw(screen,False)+"""<time></time></article></main>
<p>Координаты кнопок взяты из разметки сборки. Оформление и подсветка выбора условные. Часы используют время компьютера. Страница не меняет настройки магнитолы.</p>
<script>const a=document.querySelector('article');function scale(){let k=a.parentElement.clientWidth/832;a.style.transform='scale('+k+')';a.parentElement.style.height=483*k+'px'}scale();onresize=scale;let zone=7;function tick(){document.querySelector('time').textContent=new Date(Date.now()+zone*3600000).toISOString().slice(11,16);document.querySelectorAll('button').forEach(b=>b.classList.toggle('active',Number(b.dataset.zone)===zone))}a.onclick=e=>{if(e.target.dataset.zone){zone=Number(e.target.dataset.zone);tick()}};tick();setInterval(tick,1000)</script></html>"""
(path/'preview.html').write_text(page,encoding='utf8')
