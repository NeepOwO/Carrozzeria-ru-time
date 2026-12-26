"""Offline-only. No package generation. Tests dispatcher with simulated HMI lifetime."""
from clock_r5 import *
import universal
slot=0xe51c58
start=56250492
setter=start+44
adjust=56250560
lit=56250624
def build_lab():
 d=patch()
 universal.patch(d)
 # Experiment: one new member of the HMI singleton. 0 = Novosibirsk.
 assert d[53843814:53843816]==bytes.fromhex('0ce4')
 assert d[53843846:53843852]==bytes.fromhex('01a0321800e8')
 d[53843814]=16
 # Allocation failure already leaves r8 null. Successful construction zeros both fields.
 struct.pack_into('<3H',d,53843846,0x1833,0x1832,9)
 def emit(p,*seq):
  struct.pack_into('<%dH'%len(seq),d,p,*seq)
 for j in range(11):
  p=start+4*j
  put(d,64802832+28*j+16,p-cb)
  emit(p,0xa000|((setter-p-4)//2),0xe500|((j-5)&255))
 emit(setter,0xd200|((lit-setter-4)//4),0x6222,0x2228,0x8900,0x1253,0x000b,0x0009)
 # r0 is the original hour. Invalid hours are forwarded unchanged.
 emit(adjust,0xe317,0x3036,0x890d,0xd200|((lit-adjust-8)//4),
      0x6222,0x2228,0x8901,0x5223,0x302c,0x70fe,
      0x4011,0x8901,0xa003,0x7018,0x3036,0x8b00,0x70e8,0x000b,9)
 put(d,lit,slot)
 for a,b,c,n,*_ in sites:
  emit(a,0xd302,0x430b,9,0xa003,0x6003|n<<8,9)
  put(d,a+12,adjust-cb)
 return d
def execute(ops,p,r,mem,stop=None):
 nextpc=None
 for _ in range(50):
  if p==stop:return
  dest=nextpc;nextpc=None
  op,x=ops[p];p+=2
  f=x[0];dst=x[-1]
  if op=='mov':r[dst]=r[f] if isinstance(f,str) else f
  elif op=='mov.l':
   if f=='@r2':r[dst]=mem[r['r2']]
   elif f=='@(12':r[dst]=mem[r['r2']+12]
   elif dst=='r2)':mem[r['r2']+12]=r[f]
   else:raise ValueError(x)
  elif op=='add':r[dst]+=r[f] if isinstance(f,str) else f
  elif op=='tst':t=(r[f]&r[dst])==0
  elif op=='cmp/hi':t=(r[dst]&0xffffffff)>r[f]
  elif op=='cmp/pz':t=r[f]>=0
  elif op=='bra':nextpc=f
  elif op=='bt':
   if t:p=f
  elif op=='bf':
   if not t:p=f
  elif op=='jsr':nextpc=r[f[1:]]+cb;r['pr']=p+2
  elif op=='rts':nextpc=r.get('pr',-1)
  elif op!='nop':raise Exception(op,x)
  if dest==-1:return
  if dest is not None:p=dest
 raise Exception('did not return')
def test_lab():
 d=build_lab()
 ops=compile_block(d,start,setter+14)|compile_block(d,adjust,adjust+38)
 mem={slot:1000,1012:0}
 results=[]
 raw=universal.layout()
 _,_,_,key,data=universal.parse(raw)
 for a,b,c,n,*_,end in sites:
  ops.update(compile_block(d,a,a+12))
  old=compile_block(rom,a,end);new=compile_block(d,a+16,end)
  for ptr in (0,1000):
   state={slot:ptr,1012:0}
   if not ptr:execute(ops,start,{},state)
   assert state[1012]==0
   for h in range(24):
    r={'r0':h}
    execute(ops,a,r,state,a+16)
    assert r['r'+str(n)]==(h-2)%24
  for j in [5,0,10,1,9,2,8,3,7,4,6,5]:
   row=64802832+28*j
   name=d[rb+u(d,row+4):][:40].decode('utf-16le',errors='ignore').split(chr(0))[0]
   assert name=='DayBtn'+str(j+2) and data[universal.screen][7+j*11]==key[name]
   pc=u(d,row+16)+cb
   execute(ops,pc,{},mem)
   assert mem[1012]==j-5
   for h in [*range(24),-1,24,255]:
    r={'r0':h}
    execute(ops,a,r,mem,a+16)
    local=(h+j-7)%24 if 0<=h<24 else h
    assert r['r'+str(n)]==local,(j,h,r,local)
    for m in range(60):
     for base in (0,13):
      assert run(old,a,end,local,m,base)==run(new,a+16,end,h,m,base,r)
   results.append(f'{a} {name} UTC+{j+2} OK')
 print(*results,sep='\n')
 Path('analysis/clock-session-test.txt').write_text('Offline only, simulated dispatch and memory. No persistence or hardware test.\n'+'\n'.join(results))
if __name__=='__main__':test_lab()


