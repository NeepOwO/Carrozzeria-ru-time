from r6 import *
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
 events=[u(d,64802832+28*j+16)for j in range(11)]
 imports={v:k for k,v in nf.calls.items()}
 disk={};log=[];fail=None
 mem={slot:1000,1012:0}
 def run(pc,hour=0,stop=-1):
  reg={'r'+str(i):i for i in range(16)}
  reg.update(r0=hour&mask,r15=0x10000,pr=-1)
  origreg=reg.copy()
  later=None;opened=None
  for step in range(1400):
   if pc==stop:break
   now=later;later=None
   op,args=ops[pc];pc+=2
   f,k=args[0],args[-1]
   def val(z):return int(z[1:])&mask if z.startswith('#') else reg[z]
   if op=='mov':reg[k]=val(f)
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
   if type(now)==int:pc=now;continue
   log.append(now)
   assert reg['r4']==reg['r15']+16
   status=int(now!=fail)
   if now=='open':
    path=reg['r5']-origin
    key=block[path:path+44].decode('utf-16le').split(chr(0))[0]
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
   assert reg['r'+str(n)]==origreg['r'+str(n)]
  return reg
 def hour(site,h):
  a,b,c,n,*_=site
  return run(a-cb,h,a+16-cb)['r'+str(n)]
 # Reported 07:55 at Novosibirsk 00:55. Synthetic 09:55 source for fallback case.
 for s in sites:
  for ptr in (1000,0):
   disk={};mem={slot:ptr,1012:0}
   values=[]
   for zone in [7,3,12,2,7]:
    run(events[zone-2])
    values.append(hour(s,9))
   print("site",s[0],"ptr",ptr,"hours",values)
   assert values==([7,3,12,2,7] if ptr else [7]*5)
  disk={};mem={slot:1000,1012:0}
  assert hour(s,2)==0
  assert 7 not in [(2+z-9)%24 for z in range(2,13)]
 log.clear()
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
