from ru6build import *
from build_ice import slots,put,u
from resource_gate import readarc,verify_db,original_dir,art
import textwrap
sys.path.insert(0,'.deps')
from fontTools.ttLib import TTCollection
faces=TTCollection(out/'HiraUDSansPIZhJaKo-W4.RU.ttc').fonts
sizes={'P_FONT_18x22':'P_FONT_16x20','P_FONT_20x24':'P_FONT_18x22','P_FONT_22x26':'P_FONT_20x24','P_FONT_24x28':'P_FONT_22x26','P_FONT_28x32':'P_FONT_24x28','M_FONT_24x28':'M_FONT_22x26'}
for i,r in {1374:'Смена языка требует перезапуска. Продолжить?',1381:'Для смены настроек нужен перезапуск. Перезапустить?',1382:'Перезапустить для применения?',1383:'Перезапустить для активации?',837:'Спереди',950:'Приглушать ТВ при остановке у светофора',161:'Срок ограничения'}.items():fixed[other[i]]=r
def width(s,font):
 f=faces[int(font.startswith('M'))]
 size=int(font.split('_')[-1].split('x')[0])
 return max([sum(f['hmtx'][f.getBestCmap().get(ord(ch),'.notdef')][0]for ch in line)*size/2048 for line in s.splitlines()]+[0])
def layout6():
 fonts={key[a]:key[b]for a,b in sizes.items()}
 buf=bytearray(lyt);repl={};fontcount=0;edits=0;used=set()
 ns={v:k for k,v in key.items()}
 for index,(name,v) in enumerate(data.items()):
  pos=lo+u(lyt,20+8*index)
  assert list(struct.unpack_from('<%dI'%len(v),lyt,pos))==v
  for i,x in enumerate(v):
   if i and v[i-1] in (0x800002b2,0x8000027d) and x in fonts:
    put(buf,pos+i*4,fonts[x]);fontcount+=1
   if i and (v[i-1]&65535 in (0x4800,0x4a00) or (name=='Maintenance/ContentsDebug/ContentsDebug.lyt' and i in (6,7,8))):
    if x not in labels or not jp.search(labels[x]):continue
    used.add(x);txt=fixed[labels[x]]
    if txt not in repl:
     repl[txt]=(len(buf)-end)//4
     buf+=pack_text(txt)
    put(buf,pos+4*i,repl[txt]);edits+=1
 assert {x for x,t in labels.items() if jp.search(t)}-used=={4859,4948,4964}
 assert len(universal.parse(buf)[4])==1306
 print('layout',len(used),edits,'font changes',fontcount)
 return bytes(buf)
def compile_ru():
 out6=Path('ru/r6');out6.mkdir(exist_ok=True)
 db=database();lt=layout6()
 verify_db(db,readarc((original_dir/art).read_bytes()),out6/'image-refs.csv')
 for name,b in [('initDB.dat',db),('layoutCreators.dat',lt)]:
  z=universal.compress(b)
  assert universal.unpack(z,16)==b
  (out6/name).write_bytes(b);(out6/(name+'.lz')).write_bytes(z)
  print(name,len(b),len(z))
 missing={c for s in todo if not kana(s) for c in fixed[s] if ord(c)>=32 and any(ord(c)not in f.getBestCmap()for f in faces)}
 print('missing',missing)
 with (out6/'translations.csv').open('w',encoding='utf-8-sig',newline='')as f:
  wr=csv.writer(f,delimiter=';');wr.writerow(['Исходная строка','Перевод'])
  for s in todo:
   if s in fixed:wr.writerow([s,fixed[s]])
 with open('ru/layout.csv',encoding='utf-8-sig',newline='')as f:
  rows=list(csv.reader(f,delimiter=';'))[1:]
 risks=[(r[2],r[3],r[5]) for r in rows if width(r[2],sizes.get(r[5],r[5]))>int(r[3])-4]
 print('boxes',len(rows),'risks',risks[:10])
if __name__=='__main__':compile_ru()
