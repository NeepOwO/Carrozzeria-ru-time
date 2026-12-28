# Offline SH-4 interpreter for the R9 changes. Native OS calls are mocked.
import struct,sys,zipfile
from pathlib import Path
from capstone import Cs,CS_ARCH_SH,CS_MODE_SH4
from sh4_slots import check_slots
cs=Cs(CS_ARCH_SH,CS_MODE_SH4)
def u(buf,i):return struct.unpack_from('<I',buf,i)[0]
def encode(k,z):return struct.pack('<4s4B',b'RZ5A',k,z,255-k,255-z)
base=0x88470e00
origin=0x855b44
slot=0xe51c58
cb=rb=53416448
start=56250492
setter=start+44
sites=[(59777288,0,0,12),(58445136,0,0,13)]
paths=[chr(92)+'NAND'+chr(92)+'RW'+chr(92)+'RZ501TZ'+s+'.DAT' for s in 'AB']
calls={'error': 14748776, 'ctor': 14748792, 'open': 14748596, 'read': 14748764, 'write': 14748788, 'flush': 14748676, 'close': 14748584, 'dtor': 14748796}
mask=0xffffffff
def verify(d):
 L={'tap':0x855ec4,'io':0x855d7c}
 p=u(d,4706648)-base
 assert d[p:p+0xb44]==rom[62153216:62156100]
 block=d[p+0xb44:p+u(d,4706636)]
 from sh9 import L as labels,segments,ids,order,caption,OFFSETS
 from datetime import datetime,timedelta
 for t,body in segments:
  assert (block[t-origin:t-origin+len(body)] if t>=origin else d[cb+t:cb+t+len(body)])==body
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
 decode(block[:labels['shortEnd']-origin],origin)
 decode(block[0x855c72-origin:L['io']-origin+196],0x855c72)
 decode(d[cb+labels['clock']:cb+labels['end']],labels['clock'])
 decode(d[start:setter+6],start-cb)
 for a,*_ in sites:decode(d[a:a+12],a-cb)
 decode(d[57507872:57507890],57507872-cb)
 decode(d[57507908:57507912],57507908-cb)
 tap=u(d,59777660)-origin
 assert block[tap:tap+84]==rom[rb+0xc89310:rb+0xc89364]
 assert block[tap+112:tap+140]==bytes(28)
 pc=u(block,tap+100)
 assert pc==L['tap']
 decode(block[pc-origin:pc-origin+10],pc)
 assert u(d,58445496)==u(d,59777660)
 mt=u(d,58682840)-origin
 assert block[mt:mt+84]==rom[rb+0xbfc070:rb+0xbfc070+84]
 assert block[mt+84:mt+140]==block[tap+84:tap+140]
 decode(d[56250604:56250612],56250604-cb)
 decode(d[58682308:58682330],58682308-cb)
 events=[u(d,64802832+28*j+16)for j in range(11)]
 imports={v:k for k,v in calls.items()}
 imports.update({0xe10068:123456,0xe1093c:'instance',0xe1004c:'check',0xe10030:'lookup',0xe10038:'redraw'})
 memui={64802836+28*j-rb:u(d,64802836+28*j) for j in range(11)}
 buttons=list(memui.values())
 for j,a in enumerate(buttons):
  assert d[rb+a:rb+a+20].decode("utf-16le").split(chr(0))[0]=="DayBtn"+str(j+2)
 imports[0xe1007c]='text'
 imports[0xe10074]='minute'
 import ui_zip as ui,engine as e
 t,x,n=e.Platform(d).files[e.LAYOUT]
 raw=ui.unpack(d[x:x+n],16)
 _,_,end,k,v=ui.parse(raw)
 keys=k;w=v[ui.screen]
 assert w[2]==18*256 and 0x734a00 not in w
 def string(i):return raw[end+4*i:end+4*i+70].decode('utf-16le',errors='ignore').split(chr(0))[0]
 pages={};visible=set()
 for j in range(5):
  name='TZPage'+str(j)
  pos=w.index(k[name])
  assert w[pos+3]==0x650009
  pages[j]={}
  for a in range(9):
   i=pos+4+12*a
   assert w[i]==0x3fc8004 and w[i+4]==0x764800
   num=a if a<8 else 10
   assert w[i+2]==w[w.index(k['DayBtn'+str(num+2)])+1]+17
   pages[j][num]=string(w[i+5])
 for j in range(11):
  i=w.index(k['DayBtn'+str(j+2)])
  assert string(w[i+5])==('<' if j==8 else '>' if j==9 else '')
 imports[0xe10098]='visible'
 texts={}
 assert u(d,64361964)==labels['activate']
 def byt(v):return (block[v-origin] if v>=origin else d[v+cb])
 checked={};draw=[]
 utc=None;binding=0x417f80dc
 disk={};log=[];fail=None
 mem={slot:1000,1012:0,1016:0}
 def run(pc,hour=0,stop=-1,initial=None):
  reg={'r'+str(i):i for i in range(16)}
  reg.update(r0=hour&mask,r15=0x10000,pr=-1)
  if initial:reg.update(initial)
  mem.update(memui);mem[0xe108d8]=binding
  origreg=reg.copy()
  later=None;opened=None
  for step in range(7000):
   if pc==stop:break
   now=later;later=None
   op,args=ops[pc];pc+=2
   f,k=args[0],args[-1]
   def val(z):return int(z[1:])&mask if z.startswith('#') else reg[z]
   if op=='mov.b':
    ptr=f[1:].rstrip('+')
    v=byt(reg[ptr]);reg[k]=(v if v<128 else v-256)&mask
    if f.endswith('+'):reg[ptr]+=1
   elif op=='mov.w':
    mem[reg[k[1:]]]=reg[f]&65535
   elif op=='mul.l':macl=reg[f]*reg[k]&mask
   elif op=='sts' and f=='macl':reg[k]=macl
   elif op=='dmuls.l':mach=reg[f]*reg[k]>>32
   elif op=='sts' and f=='mach':reg[k]=mach
   elif op=='shar':reg[k]>>=1
   elif op=='movt':reg[k]=int(t)
   elif op=='mov':reg[k]=val(f)
   elif op=='mov.l' or op in ['sts.l','lds.l']:
    if k=='@-r15':reg['r15']-=4;mem[reg['r15']]=reg[f]
    elif f=='@r15+':reg[k]=mem[reg['r15']];reg['r15']+=4
    elif f=='@r13+':reg[k]=mem[reg['r13']];reg['r13']+=4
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
   if now==0x417fa11c:now='calc'
   if now==0x1727d4:now='full'
   if type(now)==int:pc=now;continue
   if now in ('full','calc','visible','text','minute','instance','UTC','check','lookup','redraw'):
    a,b=reg.get('r4'),reg.get('r5')
    out=0
    if now=='instance':out=700
    if now=='UTC':
     assert a==700 and b==reg['r15']+16
     if utc is None:out=0xfffffff
     else:
      assert utc
      mem[b]=utc.year+65536*utc.month;mem[b+4]=utc.day*65536
      mem[b+8]=utc.minute*65536+utc.hour
    if now=='full':out=1
    if now=='minute':
     assert a==4 and b==0x9463a8
     out=52
    if now=='calc':
     assert a==700 and reg['r6']==reg['r15']+16 and b==reg['r15']+40
     off=reg['r7'];off-=2**32 if off>>31 else 0
     tm=utc+timedelta(minutes=off)
     mem[b]=tm.year+65536*tm.month;mem[b+4]=tm.day*65536
     mem[b+8]=tm.minute*65536+tm.hour
    if now=='text':
     assert a==4 and b==0xaa3b90
     ptr=reg['r7'];txt=''
     for j in range(16):
      char=mem[ptr] if ptr<0x10000 else byt(ptr)
      if not char:break
      txt+=chr(char);ptr+=2
     texts[buttons.index(reg['r6'])]=txt
    if now=='check':
     assert a==4 and b==0xac4250 and reg['r6'] in buttons
     checked[reg['r6']]=reg['r7']
    if now=='lookup':
     assert b==4
     if a in buttons:out=buttons.index(a)+100
     else:
      name=bytes(byt(a+j) for j in range(16)).decode('utf-16le').strip(chr(0))
      assert name in keys and name.startswith('TZPage'),name
      out=int(name[-1])+200
    if now=='visible':
     assert 200<=a<=204 and b in (0,1)
     if b:visible.add(a-200)
     else:visible.discard(a-200)
     if a==204:
      assert len(visible)==1
      texts.update(pages[next(iter(visible))])
    if now=='redraw':
     assert b==0xaa396c and 100<=a<=110
     draw.append(a)
    for i in range(8):reg.pop('r'+str(i),None)
    reg['r0']=out
    continue
   log.append(now)
   assert reg['r4']==reg['r15']+16
   status=int(now!=fail)
   if now=='open':
    path=reg['r5']-origin
    key=(d[56250560:56250604] if path+origin==56250560-cb else block[path:path+44]).decode('utf-16le').split(chr(0))[0]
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
   if stop==57507890-cb and n==11:continue
   if stop==58682330-cb and n in (9,10,11,12):continue
   assert reg['r'+str(n)]==origreg['r'+str(n)]
  return reg

 ret=run(pc,0,123456)
 assert [ret['r4'],ret['r5'],ret['r6'],ret['pr']]==[4,1,22,-1]
 run(labels['activate'])
 assert mem[1016]==24 and texts[10]=='4/5'
 assert mem[1012]==7
 print('default',texts)
 utc=datetime(2026,12,26,17,51)
 for key9,hh in [(5,2),(2,0)]:
  run(events[key9])
  mem[1012]=0
  run(labels['activate'])
  tm=run(58682308-cb,0,58682330-cb,{'r9':2,'r10':51})
  assert (tm['r9'],tm['r10'])==(hh,51)
  mem[0x9010]=2;mem[0x9014]=51
  run(labels['full'],0,-1,{'r5':0x9000})
  assert [mem[0x9000+4*j]for j in range(1,6)]==[2026,12,27,hh,51]
  print(texts[key9],hh,51)
 for step in (8,9):
  for _ in range(5):
   pg=(mem[1016]//8+(1 if step==9 else -1))%5
   run(events[step])
   assert visible=={pg} and texts[10]==f'{pg+1}/5' and mem[1016]==pg*8
   assert sum(checked.values())==int(pg==3)
   run(events[10])
   assert visible=={3} and mem[1016]==24
   for __ in range((_+1)%5):run(events[step])
  assert mem[1016]==24
 for j in range(3):run(events[8])
 for index,offset in enumerate(OFFSETS):
  btn=index%8
  if index and not btn:run(events[9])
  assert mem[1016]==index//8*8 and texts[btn]==__import__('sh9').labels[index],(index,texts)
  import re
  match=re.fullmatch(r'UTC([+-])(\d+)(?::(\d\d))? (.+)',texts[btn])
  assert match and (60*int(match[2])+int(match[3] or 0))*(1 if match[1]=='+' else -1)==offset
  assert visible=={index//8}
  run(events[btn])
  assert mem[1012]==ids[offset] and checked[buttons[btn]]==1
  mem[1012]=0
  run(labels['activate'])
  assert mem[1012]==ids[offset] and mem[1016]==index//8*8
  assert sum(checked.values())==1 and checked[buttons[btn]] and visible=={index//8}
  for utc in [datetime(2026,12,27,8,45),datetime(2028,2,29,23,55),datetime(2027,1,1,0,2),datetime(2026,12,31,23,30)]:
   tm=utc+timedelta(minutes=offset)
   for site in sites:
    a,_,_,n,*_=site
    reg=run(a-cb,17,a+16-cb,{'r4':4,'r8':4})
    assert reg['r'+str(n)]==tm.hour and reg['r'+str(25-n)]==tm.minute
   reg=run(58682308-cb,0,58682330-cb,{'r9':17,'r10':52})
   assert (reg['r9'],reg['r10'])==(tm.hour,tm.minute)
   assert reg['r12']==0x66666667 and reg['r5']==10
   obj=0x9000
   mem[obj+16]=17;mem[obj+20]=52
   r=run(labels['full'],0,-1,{'r5':obj})
   assert r['r0']==1 and [mem[obj+4*k] for k in range(1,6)]==list(tm.timetuple()[:5])
   rr=run(57507872-cb,0,57507890-cb,{'r9':obj})
   assert rr['r4']==tm.hour
 assert texts[7]=='--'
 run(events[7]);assert mem[1012]==ids[840]
 for i in range(265):
  j=i%7
  run(events[j]);mem[1012]=0
  run(labels['activate'])
  assert mem[1012]==order[32+j]
 for key,z in enumerate([2,7,12]):
  disk={paths[0]:encode(key,z)};mem[1012]=0
  run(labels['activate']);assert mem[1012]==z
 utc=None
 reg=run(labels['clock'],17,-1,{'r1':55,'r2':0})
 assert reg['r0']==17 and reg['r1']==55
 print('SH4 OK: pages, 39 offsets, dates, map, menus, full screen, R8 migration, save, fallback')



if __name__=='__main__':
 if not __debug__:raise SystemExit('Run without -O')
 name='NAVIVUP/AVICRZ09/PLATFORM/PS140PLT.PRG'
 with zipfile.ZipFile(sys.argv[1]) as old,zipfile.ZipFile(sys.argv[2]) as new:
  rom=old.read(name)
  verify(new.read(name))
