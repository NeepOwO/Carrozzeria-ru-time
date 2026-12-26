from pathlib import Path
p=Path('analysis/compare.html')
v=Path('analysis/compare-v1.html')
if not v.exists():v.write_bytes(p.read_bytes())
s=v.read_text(encoding='utf8')
css="""
body{background:#080e17;color:#edf6ff}
button.on{color:#061422;background:#a5ddff}
#fresh{--a:#9adeff;--t:#1559aa}
#fresh.ice{isolation:isolate;background:radial-gradient(ellipse at 93% 60%,var(--t),transparent 54%),linear-gradient(125deg,#06162a,#0c213b 46%,#081422);letter-spacing:-.03em}
.ice .wave{inset:0;width:100%;height:100%;z-index:-1;opacity:.65}
.ice .bar{left:4.2%;right:4%;font-size:3.4cqw;height:12.5%}
.ice .bar strong{font-weight:550;letter-spacing:-.04em}
.ice .bar .status{display:flex;align-items:center;gap:1.55cqw;margin-left:auto;margin-right:1.3cqw;font-size:1.66cqw;letter-spacing:.04em}
.ice .bar svg{width:2.55cqw;height:2.55cqw}
.ice .clock{font-size:3.3cqw;font-weight:550;letter-spacing:0;border-left:1px solid #ffffff3d;padding-left:2cqw}
.ice .tiles{gap:1cqw;inset:12.63% 3% 36.23% 13.22%}
.ice .tile,.ice .row>div,.ice .side{position:relative;background:linear-gradient(137deg,#213c5dd9,#0b2039de);box-shadow:inset 0 1px #ffffff20,0 .5cqw 1cqw #0002;border:1px solid #c1e6ff24;border-radius:1.85cqw;font-size:2.59cqw;font-weight:500;gap:1.12cqw;transition:background .15s,transform .15s}
.ice .tile svg{width:6.25cqw;height:6.25cqw;stroke-width:1.55;fill:color-mix(in srgb,var(--a) 10%,transparent);filter:drop-shadow(0 0 .8cqw #4abaff50)}
.ice .side{position:absolute;inset:12.63% 87.8% 18.63% 2.8%;background:linear-gradient(170deg,#d9f3ff12,#08172ba1);color:#e2f4ff;font-weight:600;gap:1.9cqw}
.ice .side svg{width:4cqw;height:4cqw}
.ice .row{gap:1cqw;top:65.45%}
.ice .row>div:first-child{background:linear-gradient(105deg,#ecfaff,var(--a));color:#082543;justify-content:flex-start;padding:0 2cqw;font-weight:600;gap:1.2cqw}
.ice .row>div:first-child svg{color:#0e436b}
.ice .row>div:first-child:after{content:'';margin-left:auto;width:5.2cqw;height:4cqw;background:repeating-linear-gradient(90deg,#145684 0 .32cqw,transparent .32cqw .72cqw);clip-path:polygon(0 39%,14% 29%,25% 44%,38% 0,52% 39%,67% 12%,81% 37%,100% 44%,100% 56%,81% 63%,67% 88%,52% 61%,38% 100%,25% 56%,14% 71%,0 61%)}
.ice .row>div:nth-child(2){background:#0b2036bf;font-weight:600;letter-spacing:.01em}
.ice footer{inset:84.7% 0 0;padding:0 2.5%;background:#030d1bd9;border-top:1px solid #b2d8ff35;gap:0}
.ice footer>div{background:transparent;flex-direction:column;gap:.45cqw;font-size:1.96cqw;color:#cee2f5;border:0;border-radius:0;font-weight:500}
.ice footer>div svg{height:3.25cqw;width:3.25cqw;color:#bbdaf4}
.ice footer>div:last-child,.ice footer>div:last-child svg{color:var(--a)}
.ice :is(.tile,.side,.row>div,footer>div):hover{box-shadow:inset 0 0 0 2px var(--a);background-color:var(--t);transform:translateY(-.18cqw)}
.ice :is(.tile,.side,.row>div,footer>div):active{transform:scale(.97)}
#versions{display:flex;gap:6px;flex-wrap:wrap;margin:15px 0}
#versions button{font-size:15px}
@media(max-width:700px){body{padding:3vw}button{font-size:14px;padding:9px 13px}}
"""
s=s.replace('</style>',css+'</style>').replace('<main>','<div id="versions"><button class="on">Лёд 02</button><button>Первый эскиз</button></div><main>').replace('Русское меню · эскиз','<span id="versionname">Лёд 02 · эскиз</span>').replace('class="on"><i style="background:#34c59f','><i style="background:#34c59f').replace('<button><i style="background:#63baff','<button class="on"><i style="background:#63baff')
s=s.replace("['#6df4cf','#79caff','#ffc467']","['#6df4cf','#9adeff','#ffc467']").replace("['#123f43','#133764','#48311f']","['#125951','#1559aa','#744321']")
js="""
const originalSketch=fresh.innerHTML
icons.push('M12 3v9M7 6a9 9 0 1 0 10 0','M2 12Q12 -3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0','M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v6M12 7v.3','M3 7h5m5 0h8M3 17h10m5 0h3M13 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0','M3 10L21 3l-7 18-3-8z','M6 6l12 12-6 4V2l6 4L6 18','M3 19v-3m5 3v-7m5 7V8m5 11V4')
function render(i){
fresh.innerHTML=originalSketch;fresh.classList.toggle('ice',!i)
versionname.textContent=i?'Первый эскиз':'Лёд 02 · эскиз'
if(i)return
let curves=''
for(let j=0;j<48;j++){let y=228+j*5;curves+='<path d="M-50 '+y+' C185 '+(y+120)+' 255 '+(y-210+j*4)+' 476 '+(y-90)+' S700 '+(y+55-j*7)+' 870 '+(y-220+j*5)+'" />'}
fresh.insertAdjacentHTML('afterbegin','<svg class="wave" viewBox="0 0 832 483" fill="none" stroke="currentColor" stroke-opacity=".3" stroke-width=".8">'+curves+'</svg>')
fresh.querySelector('.bar').innerHTML='<strong>Куда едем?</strong><span class="status">'+icon(16)+icon(17)+' GPS</span><div class="clock">14:32</div>'
fresh.querySelectorAll('footer>div').forEach((el,j)=>el.insertAdjacentHTML('afterbegin',icon([11,12,13,14,3,15][j])))
fresh.querySelectorAll('.tile')[5].lastChild.textContent='Часто бываю'
}
bind('versions',render);render(0);document.querySelectorAll('#palette button')[1].click()
"""
s=s.replace('</script></html>',js+'</script></html>')
p.write_text(s,encoding='utf8')
Path('analysis/ice.html').write_bytes(p.read_bytes())
