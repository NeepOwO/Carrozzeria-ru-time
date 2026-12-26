from r7c import *
from sh4_slots import check_slots
import struct
from clock_persist import encode,latest
mask=0xffffffff
def verify(d):
 b,L=native()
 p=u(d,4706648)-base
 assert d[p:p+0xb44]==rom[62153216:62156100]
 block=d[p+0xb44:p+u(d,4706636)]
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
 imports={v:k for k,v in nf.calls.items()}
 imports.update({0xe10068:123456,0xe1093c:'instance',0xe1004c:'check',0xe10030:'lookup',0xe10038:'redraw'})
 memui={64802836+28*j-rb:u(d,64802836+28*j) for j in range(11)}
 buttons=list(memui.values())
 raw=Path('ru/r6/layoutCreators.dat').read_bytes()
 _,_,_,key,data=universal.parse(raw)
 for j,ptr in enumerate(buttons):
  name=d[rb+ptr:rb+ptr+40].decode('utf-16le',errors='ignore').split(chr(0))[0]
  assert name=='DayBtn'+str(j+2) and key[name]==data[universal.screen][7+j*11]
 assert u(d,64361964)==L['activate']
 checked={};draw=[]
 utc=None;binding=0x417f80dc
 disk={};log=[];fail=None
 mem={slot:1000,1012:0}
 def run(pc,hour=0,stop=-1,initial=None):
  reg={'r'+str(i):i for i in range(16)}
  reg.update(r0=hour&mask,r15=0x10000,pr=-1)
  if initial:reg.update(initial)
  mem.update(memui);mem[0xe108d8]=binding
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
     assert a==4 and b==0xac4250 and reg['r6'] in buttons
     checked[reg['r6']]=reg['r7']
    if now=='lookup':
     assert b==4 and a in buttons
     out=buttons.index(a)+100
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
   if stop==58682330-cb and n in (9,11,12):continue
   assert reg['r'+str(n)]==origreg['r'+str(n)]
  return reg
 def hour(site,h):
  a,b,c,n,*_=site
  return run(a-cb,h,a+16-cb)['r'+str(n)]
 ret=run(pc,0,123456)
 assert [ret['r4'],ret['r5'],ret['r6'],ret['pr']]==[4,1,22,-1]
 print('tap -> appStart(this,1,22) OK')
 def onmap(source):
  r=run(58682308-cb,0,58682330-cb,{'r9':source,'r10':55})
  assert r['r12']==0x66666667 and r['r5']==10 and r['r11']==r['r9']//10 and r['r10']==55
  return r['r9']
 def fullscreen(source):
  mem[0x9010]=source
  r=run(57507872-cb,0,57507890-cb,{'r9':0x9000})
  assert mem[0x9010]==source
  t=run(57507908-cb,0,57507924-cb,{'r11':r['r11']})
  assert t['r2']==r['r4']
  return 10*((t['r2']*0x66666667)>>34)+r['r4']%10
 run(57507872-cb,0,57508024-cb,{'r9':0})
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
if __name__=='__main__':verify(firmware())
