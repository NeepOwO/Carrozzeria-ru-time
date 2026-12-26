from pathlib import Path
import html,re
base=Path(__file__).parent/'build'
md=(base/'README-RU.md').read_text(encoding='utf-8-sig')
hashes={line.split()[1]:line.split()[0] for line in (base/'SHA256-ZIP.txt').read_text().splitlines()}
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Лёд 02 · Выбор пояса</title>
<style>body{background:#071526;color:#e4f3ff;font:17px/1.5 Segoe UI,sans-serif;max-width:860px;margin:6vh auto;padding:0 4vw}h1{font-size:clamp(28px,5vw,46px);margin:8px 0 16px}article{background:#10263b;border-radius:20px;padding:24px;margin:22px 0}select,a{color:#8ae5ff}select{font:inherit;background:#071526;max-width:100%;padding:10px;border:1px solid #47728f;border-radius:8px}small,code{color:#abc6db;overflow-wrap:anywhere}time{font-size:40px;font-variant-numeric:tabular-nums;display:block;margin:10px 0}strong{color:#ffd697}p{margin:12px 0}pre{overflow:auto}</style>
<small>PIONEER &nbsp; / &nbsp; AVIC-RZ501 &nbsp; / &nbsp; ЛЁД 02 · R3</small><h1>Выбор часового пояса</h1>
<strong>Тестовая сборка. Не устанавливайте в машину до проверки на стенде.</strong>
<p><a href="Ice02-RU-R3.zip" download>Универсальная R3 с выбором в магнитоле</a></p><article><label for="zone">Отдельная сборка с фиксированным поясом</label><br><select id="zone">"""
for row in md.splitlines():
 if not row.startswith('|') or 'UTC+' not in row:continue
 zone,city,name=[s.strip().replace('*','') for s in row.strip('|').split('|')]
 page+=f'<option value="{zone[4:]}" data-name="{name}" data-hash="{hashes[name]}" {"selected" if zone=="UTC+7" else ""}>{zone} · {city}</option>'
page+="""</select><time id="clock"></time><small>Расчётное местное время по часам компьютера</small><p><a id="file" download></a></p><small>SHA-256</small><br><code id="digest"></code></article>
<script>const z=document.querySelector('select');function refresh(){const o=z.selectedOptions[0].dataset;document.querySelector('#file').href=o.name;document.querySelector('#file').textContent=o.name;document.querySelector('#digest').textContent=o.hash;document.querySelector('time').textContent=new Date(Date.now()+3600000*Number(z.value)).toLocaleString('ru-RU',{timeZone:'UTC',hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'})}z.onchange=refresh;refresh();setInterval(refresh,1000)</script>"""
for s in md.splitlines()[2:]:
 if not s or s.startswith(('|','[','Для Новосибирска')):continue
 t='h2' if s.startswith('##') else 'pre' if s.startswith('    ') else 'p'
 page+=f'<{t}>'+html.escape(s.strip('# ').replace('**',''))+f'</{t}>'
(base/'zones.html').write_text(page+'</html>',encoding='utf8')
