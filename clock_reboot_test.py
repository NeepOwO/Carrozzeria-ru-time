from clock_nfile_lab import *
from clock_persist import *
from clock_session_lab import build_lab,execute,compile_block,start,setter,adjust,slot,cb,sites
from clock_storage import root_path
def io_test(writing,fail='',error=5):
 b,end=assemble()
 ops={i.address:(i.mnemonic,i.op_str.split(',')) for i in cs.disasm(b[:end],0)}
 r={'r'+str(i):i for i in range(16)}
 r.update(r15=4096,r4=200,r5=400,r6=int(writing),pr=-1)
 old=r.copy()
 stack={};log=[];pc=0;later=None
 for _ in range(100):
  action=later;later=None
  op,x=ops[pc];pc+=2
  f=x[0];dst=x[-1]
  if op=='mov':r[dst]=int(f[1:]) if f.startswith('#') else r[f]
  elif op=='add':r[dst]+=int(f[1:])
  elif op=='and':r[dst]&=r[f]
  elif op=='tst':t=(r[f]&r[dst])==0
  elif op=='cmp/eq':t=(r[dst]==int(f[1:]))
  elif op=='bf':
   if not t:pc=int(f,16)
  elif op=='bt':
   if t:pc=int(f,16)
  elif op=='bra':later=int(f,16)
  elif op=='jsr':later=r[f[1:]];r['pr']=pc+2
  elif op=='rts':later=r['pr']
  elif op in ('mov.l','sts.l','lds.l'):
   if dst=='@-r15':r['r15']-=4;stack[r['r15']]=r[f]
   elif f=='@r15+':r[dst]=stack[r['r15']];r['r15']+=4
   elif f.startswith('0x'):r[dst]=u(b,int(f,16))
   elif f=='@r3':r[dst]=next(n for n,v in calls.items() if v==r['r3'])
   elif x[1]=='@(60':stack[r['r15']+60]=r[f]
   else:raise ValueError(x)
  elif op!='nop':raise ValueError(op)
  if action is None:continue
  if action==-1:break
  if isinstance(action,int):pc=action;continue
  log.append(action)
  assert r['r4']==r['r15']+16
  if action=='open':
   assert r['r5']==200 and stack[r['r6']]==ord('w' if writing else 'r')
  if action in ('read','write'):assert (r['r5'],r['r6'],r['r7'])==(400,8,1)
  for j in range(8):r.pop('r'+str(j),None)
  r['r0']=error if action=='error' else int(action!=fail)
 else:raise AssertionError()
 for k in [*['r'+str(i) for i in range(8,16)],'pr']:assert r[k]==old[k]
 assert r['r0']==(2 if not writing and fail=='open' and error==2 else int(not fail))
 seq=['ctor','open']
 if fail=='open' and not writing:seq.append('error')
 if fail!='open':
  seq+=['write' if writing else 'read']
  if writing and fail!='write':seq+=['flush']
  seq+=['close']
 assert log==seq+['dtor']
def integrated():
 report=tests()
 for writing in (True,False):
  for fail in ['','open','close']+(['write','flush'] if writing else ['read']):io_test(writing,fail)
 for err in (2,3,21,32,1117):
  for writing in (True,False):io_test(writing,'open',err)
 report+=['19 SH4 file call traces with mocked NFile OK', 'Default mount '+root_path()]
 d=build_lab()
 ops=compile_block(d,start,setter+14)|compile_block(d,adjust,adjust+38)
 for a,*_ in sites:ops.update(compile_block(d,a,a+12))
 with TemporaryDirectory() as tmp:
  folder=Path(tmp)
  for z in range(2,13):
   memory={slot:1000,1012:0}
   execute(ops,u(d,64802832+28*(z-2)+16)+cb,{},memory)
   assert persist(folder,memory[1012]+7)
   del memory
   restored=int(subprocess.check_output([sys.executable,'-B','clock_persist.py','read',tmp]))
   memory={slot:2000,2012:restored-7}
   for a,b,c,n,*_ in sites:
    for h in range(24):
     r={'r0':h};execute(ops,a,r,memory,a+16)
     assert r['r'+str(n)]==(h+z-9)%24
 report+=['528 restored hours checked, 11 cities and two clocks','Host storage and simulated UI. No target startup/shutdown or flash test. No package.']
 Path('analysis/clock-storage-tests.txt').write_text('\n'.join(report))
 print(*report,sep='\n')
if __name__=='__main__':integrated()
