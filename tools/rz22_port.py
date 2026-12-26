# Inputs have already passed the factory and release checks in build_rz22.py.
from pathlib import Path
import sys,zipfile,collections,struct,hashlib,re,csv,shutil,zlib
from build_ice import u,put,slots,check,unpack,total,record
from prepare import extract
import universal
work=Path.cwd()
orig=Path(sys.argv[1]).parent
r7=zipfile.ZipFile(sys.argv[2])
factory=Path('original/NAVIVUP/AVICRZ09')
prefix='NAVIVUP/AVICRZ09/'
key=prefix+'PLATFORM/PS140PLT.PRG'
d=Path('original',key).read_bytes()
a=(orig/key).read_bytes()
e=r7.read(key)
s=dict(slots(d))
h=512+u(d,584);base=u(d,h+8)-512
cb=rb=53195264
ob=53416448
extract(d,Path('analysis'))
extract(a,Path('ref501'))
extract(e,Path('ref'))
import rz22_db as db
from rz22_db import pack_text
def texts(b):
 return {m.start()//2:m.group()[:-1] for m in re.finditer('[^\0\uffff]*\0',b[u(b,8):].decode('utf-16le'))}
stock=(work/'ref501/initDB.dat').read_bytes()
upd=Path('ref/initDB.dat').read_bytes()
so,up=texts(stock),texts(upd)
tr=dict(csv.reader(open(work/'ru/r6/translations.csv',encoding='utf-8-sig',newline=''),delimiter=';'))
for i,x,n in db.refs(stock):
 t=so[x];r=up[u(upd,i)]
 if t!=r:tr[t]=r
jp=re.compile('[ぁ-ヿ一-龯]')
def readarc(a):
 t,c,n,ns,b,sz=struct.unpack_from('<6I',a,20)
 assert b+sz==len(a) and c==c//16*16
 out={}
 for i in range(t,t+c,16):
  f,k,p,s=struct.unpack_from('<4I',a,i)
  nm=a[n+k:n+k+300].decode('utf-16le','replace').split(chr(0))[0].replace(chr(92),'/')
  assert nm not in out and b+p+s<=len(a)
  out[nm]=(b+p,s)
 return out
def txt(d,offset):
 p=struct.unpack_from('<I',d,8)[0]+offset*4
 assert p<len(d)
 return d[p:p+256].decode('utf-16le','replace').split(chr(0))[0]
def verify_db(db,files,report=None):
 src=Path('analysis/initDB.dat').read_bytes()
 assert db[1272:1296]==src[1272:1296] and db[:12]==src[:12]
 remaps={'n/P32_bmp/P32_MN_1011.bmp':'mn/P32_bmp/P32_MN_1011.bmp','mn/P08_gif/Common/P08_MN_4021__8x1.gif':'mn/P08_gif/P08_MN_4021__8x1.gif'}
 errors=[];paths=set();rows=[];counts=collections.Counter()
 for kind,lo,count,w in [('Alignment',1296,14120,2),('ImageID',29560,16131,4),('keyTable',1137976,184,2)]:
  for i in range(count):
   p=lo+i*w if kind!='keyTable' else lo+(i//2)*8+4+i%2*2
   x,y=[int.from_bytes(b[p:p+w],'little') for b in [src,db]]
   if not x and not y:continue
   a=txt(src,x);b=txt(db,y)
   if remaps.get(a,a)!=b or (kind=='Alignment' and b not in files) or (a in files and b not in files):errors.append((kind,i,a,b))
   counts[kind]+=1
   if kind=='Alignment':paths.add(b)
   if report:rows.append(f'{kind};{i};{x};{y};{a};{b}')
 if errors:raise ValueError(f'{len(errors)} mismatched references; examples {errors[:2]}')
 assert counts['Alignment']==6172 and len(paths)==1172
 if report:Path(report).write_text('Table;Index;Old;New;Original;Result\n'+'\n'.join(rows),encoding='utf-8-sig')
 print('DB OK',counts,len(paths))
tr.update({'n/P32_bmp/P32_MN_1011.bmp':'mn/P32_bmp/P32_MN_1011.bmp','mn/P08_gif/Common/P08_MN_4021__8x1.gif':'mn/P08_gif/P08_MN_4021__8x1.gif'})
for t in db.original.values():
 if t.startswith('ロードクリエイターにより'):tr[t]='Создана новая дорога.\r\nОна доступна при следующем поиске маршрута.'
 if t.startswith('ｵｰﾃﾞｨｵ設定ﾃﾞｰﾀをSDｶｰﾄﾞに書き出します。'):tr[t]='Записать настройки звука на SD-карту?\nСохранятся текущие задержки и эквалайзер CUSTOM2.\nПриглушение при остановке и уровни источников не сохранятся.\nПрежние настройки на карте будут заменены.'
 if re.search('[ぁ-ヿ一-龯ｦ-ﾟ]',t) and len(t)>3 and t not in tr:print('Unchanged keyboard sequence',t)
buf=bytearray(db.src[:db.start])
shorts=[1296+2*i for i in range(14120)]+[1137976+i*8+j for i in range(92) for j in (4,6)]
early={struct.unpack_from('<H',buf,i)[0]for i in shorts}
idx={};new={}
for x in sorted(db.original,key=lambda i:(i not in early,db.original[i])):
 t=db.original[x];r=tr.get(t,t)
 if r not in idx:
  idx[r]=(len(buf)-db.start)//4
  buf+=pack_text(r)
 new[x]=idx[r]
assert new[0]==0
for i in shorts:struct.pack_into('<H',buf,i,new[struct.unpack_from('<H',buf,i)[0]])
for i,x,n in db.refs(db.src):put(buf,i,new[x])
val=texts(buf)
assert all(val[u(buf,i)]==tr.get(db.original[x],db.original[x])for i,x,n in db.refs(db.src))
verify_db(buf,readarc((factory/'APL/Resource/Mame/image.iarc').read_bytes()))
out=Path('ru/r6');out.mkdir(parents=True,exist_ok=True)
(out/'initDB.dat').write_bytes(buf)
lyt=universal.layout()
lo,st,end,key,data=universal.parse(lyt)
labels={m.start()//2:m.group()[:-1]for m in re.finditer('[^\0\uffff]*\0',lyt[end:].decode('utf-16le'))}
fixed=tr
sizes={'P_FONT_18x22':'P_FONT_16x20','P_FONT_20x24':'P_FONT_18x22','P_FONT_22x26':'P_FONT_20x24','P_FONT_24x28':'P_FONT_22x26','P_FONT_28x32':'P_FONT_24x28','M_FONT_24x28':'M_FONT_22x26'}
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
 assert (fontcount,edits)==(1595,941)
 return bytes(buf)
(out/'layoutCreators.dat').write_bytes(layout6())
clock='Prts/Menu/MenuClock.lyt'
script='Prts/Menu/MenuClock.csc'
def layout7b():
 raw=Path('ru/r6/layoutCreators.dat').read_bytes()
 lo,st,end,k,d=universal.parse(raw)
 v=d[clock];assert v[:3]==[0x7a0026,0xff000000,0x600]
 t=d['AV/AVAUX/BaseOpe.lyt'];j=t.index(k['TouchPanel'])
 touch=t[j-1:j+4]
 assert touch==[0x6a8001,k['TouchPanel'],0,0x34001e3,0x712900]
 touch[3]=v[0]
 v[2]+=256
 v[5:5]=touch
 buf=bytearray(raw[:lo])
 for n,w in enumerate(d.values()):
  put(buf,20+8*n,len(buf)-lo)
  buf+=struct.pack('<%dI'%len(w),*w)
 put(buf,8,st+20);put(buf,12,end+20)
 buf+=raw[st:]
 assert universal.parse(buf)[3:]==(k,d)
 parents=[n for n,w in d.items() for i,j in enumerate(w) if j==k[clock] and w[i-1]>>16==0x64]
 assert all(k[script] in d[n] for n in parents)
 assert 'AV/BTAudio/BaseOpe.lyt' in parents
 print(len(parents),'clock instances with script')
 return bytes(buf)
mapname='Map/OverMap/MapClock.lyt'
clone='Map/OverMap/TapClock.lyt'
def layout7c():
 raw=layout7b()
 lo,st,end,k,d=universal.parse(raw)
 compact=d['Prts/Menu/MenuClock1.lyt']
 assert compact[2]==0x600 and compact[0]==0x6a0026
 compact[2]+=256
 compact[5:5]=[0x6a8001,k['TouchPanel'],0,compact[0],0x712900]
 mv=d[mapname].copy()
 assert mv[22]==k['ClockMark'] and mv[25]==0x650002 and mv[5]==364 and mv[91]==0x480000
 mv[25]+=1;mv[5]+=20
 mv[26:26]=[0x6a8001,k['TouchPanel'],0,0x7a0026,0x712900]
 assert clone not in k and u(raw,0)&65535==len(d)
 names=raw[st:end];key=len(names)//4
 extra=clone.encode()+bytes(1)
 names+=extra+bytes(-len(extra)%4)
 enabled=[]
 for n,w in d.items():
  if n.startswith(('DataUpdate/','Interrupt/')):continue
  for i,t in enumerate(w):
   if t==k[mapname] and w[i-1]==0x648001:
    assert w[i+5]==k['Map/OverMap/MapClock.csc']
    w[i]=key;enabled.append(n)
 assert 'Map/Operation/Navigation.lyt' in enabled and 'Map/Operation/MapScroll.lyt' in enabled
 d[clone]=mv
 head=bytearray(raw[:lo]+bytes(8))
 put(head,0,u(raw,0)+1);put(head,4,lo+8)
 body=bytearray()
 for n,(name,w) in enumerate(d.items()):
  put(head,20+8*n,len(body))
  if name==clone:put(head,16+8*n,key)
  body+=struct.pack('<%dI'%len(w),*w)
 put(head,8,len(head)+len(body));put(head,12,len(head)+len(body)+len(names))
 result=bytes(head+body+names+raw[end:])
 assert universal.parse(result)[4]==d
 print('map touch layouts',len(enabled))
 return result
(out/'layoutFinal.dat').write_bytes(layout7c())
for f in ['initDB.dat','layoutFinal.dat']:
 raw=(out/f).read_bytes();comp=universal.compress(raw)
 print(f,len(raw),len(comp))
 (out/(f+'.cmp')).write_bytes(comp)
def st(b,x):
 o=x+(rb if b is d else ob)
 return b[o:o+86].decode('utf-16le',errors='ignore').split(chr(0))[0]
def imports(rom,p,rb):
 while u(rom,p):
  j=u(rom,p)+rb+65536
  v=u(rom,p+16)+65536
  while u(rom,j):
   q=u(rom,j)+rb+65538
   if q<len(rom):yield v,rom[q:rom.index(b'\0',q)].decode('ascii')
   v+=4;j+=4
  p+=20
old=dict(imports(a,68015084,ob));cur=dict(imports(d,rb+65536+0xda77f4,rb))
O=92205568+0xb44
block=bytearray(e[O:O+1192])
import universal,types
from capstone import Cs,CS_ARCH_SH,CS_MODE_SH4
cs=Cs(CS_ARCH_SH,CS_MODE_SH4)
rom=d
raw=bytearray(d)
page=91369984
entry=35375460
origin=0x835b44
ev=rb+0xab3f08
v=56004240
slot=u(d,53622644)
start=v+4;setter=v+48
L={k:origin+i for k,i in dict(get=0,put=158,activate=192,io=568,tap=896,events=912,mapEvents=1052).items()}
def native():return block,L
def wide(t):return t.encode('utf-16le')
def string(t):
 p=next(i for i in (61805056+m.start() for m in re.finditer(re.escape(wide(t+'\0')),d[61805056:67718820])) if i%4==0 and d[i-2:i] in (bytes(2),bytes([255])*2))
 assert p%4==0 and d[p-2:p] in (bytes(2),bytes([255])*2),(t,p)
 return p-rb
repl={}
for i in [*range(764,796,4),800,808,824,828,836,908]:
 val=u(block,i)
 k,=[x for x in cur if cur[x]==old[val]]
 repl[hex(val)]=hex(k)
 put(block,i,k)
for i in [820,832,996,1000]:
 val=u(block,i);k=string(st(e,val))
 repl[hex(val)]=hex(k);put(block,i,k)
nf=types.SimpleNamespace(calls={n:u(block,764+4*j) for j,n in enumerate('error ctor open read write flush close dtor'.split())},assemble=lambda:(None,196))
for i,k in [(796,slot),(816,ev+116-rb),(840,origin+852),(844,v+72-cb),(1012,L['tap'])]:put(block,i,k)
for j,pos in [(912,59446208),(1052,58352352)]:
 p=u(d,pos)+rb
 assert not any(d[p+84:p+112])
 block[j:j+84]=d[p:p+84]
block[1136:]=block[996:1052]
paths=['\\NAND\\RW\\RZ022TZ'+i+'.DAT'for i in 'AB']
block[852:896]=wide(paths[0]+'\0')
assert len(block)==1192
raw[v:v+144]=e[56250488:56250632]
raw[v+72:v+116]=wide(paths[1]+'\0')
put(raw,v+56,L['put']);put(raw,v+124,origin)
for off,delta,ptr in [(360,144,-4),(424,208,412)]:
 x=ev+off;y=v+delta
 assert u(d,v+ptr)==x+8-rb and u(d,x+8)==0x19930522
 raw[y:y+64]=d[x:x+64]
 for j in (16,32):
  r=u(d,x+j)+rb-x;assert 0<=r<64
  put(raw,y+j,y-cb+r)
 put(raw,v+ptr,y-cb+8)
for j in range(11):
 x=ev+112+28*j
 raw[x:x+28]=d[ev+112:ev+140]
 put(raw,x+4,string('DayBtn'+str(j+2)));put(raw,x+16,start+4*j-cb)
raw[ev+420:ev+476]=d[ev+168:ev+224]
for x,y,n in [(53843814,53622506,2),(53843846,53622538,6),(57507872,57219532,18),(57507908,57219568,16),(58682308,58351820,22)]:
 assert d[y:y+n]==a[x:x+n]
 raw[y:y+n]=e[x:x+n]
for p,k in [(57219572,origin),(58352236,v+116-cb),(63989524,L['activate']),(59446208,L['events']),(58123288,L['events']),(58352352,L['mapEvents'])]:put(raw,p,k)
sites=[]
for x,y,n,m,r in [(59777288,59445836,76,110,12),(58445136,58122928,72,106,13)]:
 assert d[y:y+m+10]==a[x:x+m+10]
 raw[y:y+n]=e[x:x+n];raw[y+m:y+m+10]=e[x+m:x+m+10]
 put(raw,y+12,origin);sites.append((y,y+n,y+m,r))
font='HiraUDSansPIZhJaKo-W4.ttc'
t,f,sz,c=s[font];_,ff,ss,cc=dict(slots(e))[font]
assert d[f:f+c]==a[dict(slots(a))[font][1]:dict(slots(a))[font][1]+c]
assert f+cc<=page and page+4096<=f+c and (page+base)%4096==0
raw[f:f+c]=e[ff:ff+cc]+bytes(c-cc)
put(raw,t+12,ss);put(raw,t+16,cc)
assert u(d,entry+12)==base+61800960 and u(d,entry+16)==origin-0xb44
raw[page:page+0xb44]=d[61800960:61803844]
raw[page+0xb44:page+4076]=block
put(raw,entry,4076);put(raw,entry+8,4096);put(raw,entry+12,page+base)
p=s['initDB.dat'][1];raw[p:h]=bytes(h-p)
for name,file in [('initDB.dat','initDB.dat'),('layoutCreators.dat','layoutFinal.dat')]:
 t=s[name][0];file=Path('ru/r6')/file
 payload=file.read_bytes();comp=Path(str(file)+'.cmp').read_bytes()
 assert unpack(comp,16)==payload and p+len(comp)<=h
 struct.pack_into('<II',raw,t+12,len(payload),len(comp));put(raw,t+24,p+base)
 raw[p:p+len(comp)]=comp;p+=(len(comp)+3)//4*4
assert len(raw)==len(d)
for k,(t,p,r,c) in slots(raw):
 if k not in (font,'initDB.dat','layoutCreators.dat'):
  assert s[k]==(t,p,r,c) and raw[p:p+c]==d[p:p+c]
ver=0x02001001
put(raw,12,ver)
val=total(memoryview(raw)[512:])
for x in [8,140]:put(raw,x,val)
put(raw,508,total(raw[:508]));check(raw,ver)
def versions(out,ver,d,write):
 for folder,key in [('APL','APL'),('PLATFORM','PLT')]:
  name='PS140'+key+'.VER'
  old=(factory/name).read_bytes()
  assert zlib.crc32(old[:-4])==u(old,len(old)-4) and u(old,8)==0x02001000
  v=bytearray(old)
  put(v,8,ver)
  if key=='PLT':
   put(v,24,len(d)-512)
   put(v,28,u(d,8))
   put(v,32,ver)
  files=[p for p in (factory/folder).rglob('*') if p.is_file()]
  assert len(files)==u(old,44)
  for p in files:
   rec=record(p)
   assert old.count(rec)==1
   i=old.index(rec)
   assert p.name.lower() in old[i-56:i].decode('utf-16le').lower(),p
   v[i:i+8]=record(out/p.relative_to(factory))
  put(v,len(v)-4,zlib.crc32(v[:-4]))
  if write:(out/name).write_bytes(v)
  assert (out/name).read_bytes()==v

from sh4_slots import check_slots
import struct
from clock_persist import encode,latest
mask=0xffffffff
def verify(d):
 b,L=native()
 p=u(d,35375472)-base
 assert d[p:p+0xb44]==rom[61800960:61803844]
 block=d[p+0xb44:p+u(d,35375460)]
 assert block==b
 ops={}
 def decode(buf,addr):
  check_slots(buf,addr)
  for i in cs.disasm(bytes(buf),addr):
   op=i.mnemonic
   args=i.op_str.split(',')
   if op=='mov.l' and args[0].startswith('0x'):
    val=int(args[0],16);pos=val-origin if val>=origin else val+cb
    args[0]='#'+str(u(block if val>=origin else d,pos));op='mov'
   ops[i.address]=(op,args)
 decode(block[:L['io']-origin+nf.assemble()[1]],origin)
 decode(d[start:setter+6],start-cb)
 for a,*_ in sites:decode(d[a:a+12],a-cb)
 decode(d[57219532:57219550],57219532-cb)
 decode(d[57219568:57219572],57219568-cb)
 tap=u(d,59446208)-origin
 assert block[tap:tap+84]==rom[rb+0xc57fd0:rb+0xc58024]
 assert block[tap+112:tap+140]==bytes(28)
 pc=u(block,tap+100)
 assert pc==L['tap']
 decode(block[pc-origin:pc-origin+10],pc)
 assert u(d,58123288)==u(d,59446208)
 mt=u(d,58352352)-origin
 assert block[mt:mt+84]==rom[rb+0xbcacc8:rb+0xbcacc8+84]
 assert block[mt+84:mt+140]==block[tap+84:tap+140]
 decode(d[56004356:56004364],56004356-cb)
 decode(d[58351820:58351842],58351820-cb)
 events=[u(d,64418168+28*j+16)for j in range(11)]
 imports={v:k for k,v in nf.calls.items()}
 imports.update({0xddb05c:123456,0xddb930:'instance',0xddb040:'check',0xddb024:'lookup',0xddb02c:'redraw'})
 memui={64418172+28*j-rb:u(d,64418172+28*j) for j in range(11)}
 buttons=list(memui.values())
 raw=Path('ru/r6/layoutFinal.dat').read_bytes()
 _,_,_,key,data=universal.parse(raw)
 for j,ptr in enumerate(buttons):
  name=d[rb+ptr:rb+ptr+40].decode('utf-16le',errors='ignore').split(chr(0))[0]
  assert name=='DayBtn'+str(j+2) and key[name]==data[universal.screen][7+j*11]
 assert u(d,63989524)==L['activate']
 checked={};draw=[]
 utc=None;binding=0x417f80dc
 disk={};log=[];fail=None
 mem={slot:1000,1012:0}
 def run(pc,hour=0,stop=-1,initial=None):
  reg={'r'+str(i):i for i in range(16)}
  reg.update(r0=hour&mask,r15=0x10000,pr=-1)
  if initial:reg.update(initial)
  mem.update(memui);mem[0xddb8cc]=binding
  origreg=reg.copy()
  later=None;opened=None
  for step in range(3000):
   if pc==stop:break
   now=later;later=None
   op,args=ops[pc];pc+=2
   f,k=args[0],args[-1]
   def val(z):return int(z[1:])&mask if z.startswith('#') else reg[z]
   if op=='dmuls.l':mach=reg[f]*reg[k]>>32
   elif op=='sts' and f=='mach':reg[k]=mach
   elif op=='shar':reg[k]>>=1
   elif op=='movt':reg[k]=int(t)
   elif op=='mov':reg[k]=val(f)
   elif op=='mov.l' or op in ['sts.l','lds.l']:
    if k=='@-r15':reg['r15']-=4;mem[reg['r15']]=reg[f]
    elif f=='@r15+':reg[k]=mem[reg['r15']];reg['r15']+=4
    elif f.startswith('@('):reg[k]=mem[reg[args[1][:-1]]+int(f[2:])]
    elif f.startswith('@'):
     addr=reg[f[1:]];reg[k]=imports[addr] if addr in imports else mem[addr]
    elif k.startswith('@'):mem[reg[k[1:]]]=reg[f]
    else:mem[reg[k[:-1]]+int(args[1][2:])]=reg[f]
   elif op=='add':reg[k]=(reg[k]+val(f))&mask
   elif op=='sub':reg[k]=(reg[k]-val(f))&mask
   elif op=='not':reg[k]=mask^reg[f]
   elif op=='and':reg[k]&=reg[f]
   elif op=='or':reg[k]|=reg[f]
   elif op=='extu.b':reg[k]=reg[f]&255
   elif op=='extu.w':reg[k]=reg[f]&65535
   elif op.startswith('shll'):reg[k]=(reg[k]<<int(op[4:]))&mask
   elif op.startswith('shlr'):reg[k]>>=int(op[4:])
   elif op=='cmp/hi':t=reg[k]>val(f)
   elif op=='cmp/eq':t=reg[k]==val(f)
   elif op=='cmp/pz':t=reg[k]<0x80000000
   elif op=='tst':t=(reg[f]&reg[k])==0
   elif op in ['bt','bf']:
    if t==(op=='bt'):pc=int(f,16)
   elif op in ['bra','bsr','jsr','jmp']:
    later=reg[f[1:]] if f.startswith('@') else int(f,16)
    if op in ['bsr','jsr']:reg['pr']=pc+2
   elif op=='rts':later=reg['pr']
   elif op!='nop':raise Exception(op,args)
   if now is None:continue
   if now==0x417f7f2c:now='UTC'
   if type(now)==int:pc=now;continue
   if now in ('instance','UTC','check','lookup','redraw'):
    a,b=reg.get('r4'),reg.get('r5')
    out=0
    if now=='instance':out=700
    if now=='UTC':
     assert a==700 and b==reg['r15']+16
     if utc is None:out=0xfffffff
     else:mem[b+8]=55*65536+utc
    if now=='check':
     assert a==4 and b==0xa9cde0 and reg['r6'] in buttons
     checked[reg['r6']]=reg['r7']
    if now=='lookup':
     assert b==4 and a in buttons
     out=buttons.index(a)+100
    if now=='redraw':
     assert b==0xa7e0ac and 100<=a<=110
     draw.append(a)
    for i in range(8):reg.pop('r'+str(i),None)
    reg['r0']=out
    continue
   log.append(now)
   assert reg['r4']==reg['r15']+16
   status=int(now!=fail)
   if now=='open':
    path=reg['r5']-origin
    key=(d[56004312:56004356] if path+origin==56004312-cb else block[path:path+44]).decode('utf-16le').split(chr(0))[0]
    assert key in paths
    mode=mem[reg['r6']]
    assert mode in (114,119)
    if mode==114 and key not in disk:status=0
    if status:opened=key
   if now=='error':status=5 if fail=='open' else 2
   if now=='read':
    assert mode==114 and opened and reg['r6']==9
    data=disk[opened][:9];mem[reg['r7']]=len(data)
    for i,x in enumerate(data):
     a=reg['r5']+(i//4)*4;j=(i%4)*8
     mem[a]=(mem.get(a,0)&~(255<<j))|(x<<j)
   if now=='write':
    assert mode==119 and opened and reg['r6']==8 and reg['r7']==1
    a=reg['r5'];disk[opened]=struct.pack('<II',mem[a],mem[a+4])[:8 if status else 3]
   if now=='close':assert opened;opened=None
   for i in range(8):reg.pop('r'+str(i),None)
   reg['r0']=status
  else:raise AssertionError('timeout')
  assert opened is None and later is None
  for n in range(8,16):
   if stop!=-1 and n in (12,13):continue
   if stop==57219550-cb and n==11:continue
   if stop==58351842-cb and n in (9,11,12):continue
   assert reg['r'+str(n)]==origreg['r'+str(n)]
  return reg
 def hour(site,h):
  a,b,c,n,*_=site
  return run(a-cb,h,a+16-cb)['r'+str(n)]
 ret=run(pc,0,123456)
 assert [ret['r4'],ret['r5'],ret['r6'],ret['pr']]==[4,1,22,-1]
 print('tap -> appStart(this,1,22) OK')
 def onmap(source):
  r=run(58351820-cb,0,58351842-cb,{'r9':source,'r10':55})
  assert r['r12']==0x66666667 and r['r5']==10 and r['r11']==r['r9']//10 and r['r10']==55
  return r['r9']
 def fullscreen(source):
  mem[0x9010]=source
  r=run(57219532-cb,0,57219550-cb,{'r9':0x9000})
  assert mem[0x9010]==source
  t=run(57219568-cb,0,57219584-cb,{'r11':r['r11']})
  assert t['r2']==r['r4']
  return 10*((t['r2']*0x66666667)>>34)+r['r4']%10
 run(57219532-cb,0,57219684-cb,{'r9':0})
 for ptr in (1000,0):
  disk={};mem={slot:ptr,1012:0}
  utc=17
  for zone in [7,3,12,2,7]:
   draw.clear();checked.clear()
   run(events[zone-2])
   assert draw==list(range(100,111)) and [checked[p] for p in buttons]==[int(i==zone) for i in range(2,13)]
   assert fullscreen(2)==(17+zone)%24
   for site in sites:assert hour(site,9)==(17+zone)%24
   if ptr:
    mem[1012]=0;checked.clear()
    run(L['activate'])
    assert checked[buttons[zone-2]]==1
  print('09:55 input, UTC 17:55, NSK 00:55, Moscow 20:55; pointer',ptr)
 disk={};mem={slot:1000,1012:0}
 for zone in range(2,13):
  run(events[zone-2])
  for utc in range(24):
   assert onmap((utc+9)%24)==fullscreen((utc+9)%24)==(utc+zone)%24
   for site in sites:
    assert hour(site,(utc+16)%24)==(utc+zone)%24
  utc=None
  for h in range(24):assert onmap(h)==fullscreen(h)==(h+zone-9)%24
 print("ClockDisp both digits, all zones, all hours, UTC/fallback, null guard OK")
 utc=25
 assert hour(sites[0],9)==12
 binding=0;utc=17
 assert hour(sites[1],9)==12
 binding=0x417f80dc;utc=None
 disk={};mem={slot:1000,1012:0};log.clear()
 for cycle in range(263):
  z=cycle%11+2
  run(events[z-2])
  assert mem[1012]==z
  assert latest(*(disk.get(p,b'') for p in paths))[2]==z,(cycle,disk,log[-15:])
  mem[1012]=0
  for site in sites:
   for h in range(24) if cycle<11 else [0]:
    assert hour(site,h)==(h+z-9)%24
  log.clear();run(events[z-2]);assert 'write' not in log
 for z in range(2,13):
  for i in range(8):
   disk={paths[0]:encode(1,z),paths[1]:encode(2,3)[:i]}
   mem[1012]=0
   assert hour(sites[0],9)==z
 for fail in ['open','read','write','flush','close']:
  disk={paths[0]:encode(5,2)}
  log.clear();run(events[10]);assert mem[1012]==12
  if fail in ['open','read','close']:assert 'write' not in log
  assert disk[paths[0]]==encode(5,2)
 fail=None
 for invalid in [b'foreign!',b'RZ5Aother']:
  disk={paths[0]:invalid};log.clear();run(events[2]);assert 'write' not in log
 disk={};mem[1012]=0;log.clear()
 assert hour(sites[0],0)==22
 log.clear()
 for h in [-1,24,255]:assert hour(sites[1],h)==h&mask
 assert not log
 print('SH4 OK: 263 changes, 11 cities, both clocks, wrap, partial records, errors')

verify(raw)
out=Path('result')/prefix
check(d,0x02001000)
versions(factory,0x02001000,d,False)
shutil.copytree(factory,out,dirs_exist_ok=True)
(out/'PLATFORM/PS140PLT.PRG').write_bytes(raw)
for file in out.rglob('*.mbf'):
 n=file.relative_to('result').as_posix()
 if n in r7.namelist():
  assert file.read_bytes()==(orig/n).read_bytes()
  file.write_bytes(r7.read(n))
versions(out,ver,raw,True);versions(out,ver,raw,False)
names=Path('names.txt').read_text().splitlines()
assert len(names)==len(set(names))==65
diff=[n for n in names if Path('original',n).read_bytes()!=Path('result',n).read_bytes()]
print(diff)
assert len(diff)==10 and sum(n.endswith('.mbf')for n in diff)==7
with zipfile.ZipFile('candidate.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1)as w:
 for n in names:w.write(Path('result',n),n)
print(hashlib.sha256(Path('candidate.zip').read_bytes()).hexdigest())
