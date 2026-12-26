from lab_sh import *
def code(addr,end,reg,layer,lookup,visible,units):
 # Retain the adjusted hour in a callee-saved register until minute lookup.
 words=[]
 def emit(*values):words.extend(values)
 def literal(dst,pos):
  base=(addr+2*len(words))//4*4+4
  delta=pos-base
  assert 0<=delta<1024 and delta%4==0
  emit(0xd000|dst<<8|delta//4)
 emit(0x6003|reg<<8,0xe317,0x3036|reg<<8,0x8903,0x70fe|reg<<8,0x4011|reg<<8,0x8900,0x7018|reg<<8)
 if reg==12:
  literal(11,0x390222c)
  literal(10,0x3902230)
 literal(4,layer)
 literal(3,lookup)
 emit(0x6332,0x430b,0x6583,0x6203|reg<<4,0x7209,0xe313,0x3232,0x0529)
 literal(3,visible)
 emit(0x6332,0x430b,0x6403)
 emit(0x6203|reg<<4,0x7209,0xe313,0x3232)
 delta=(units+8-(addr+len(words)*2+4))//2
 assert 0<delta<128
 emit(0x8b00|delta)
 words.extend([9]*((end-addr)//2-len(words)-1))
 emit(0x6003|reg<<4)
 assert len(words)*2==end-addr
 return struct.pack('<%dH'%len(words),*words)
sites=[(59777288,59777364,59777398,12,0x3902234,0x3902238,0x390223c,59777512),(58445136,58445208,58445242,13,0x37bce74,0x37bce78,0x37bce7c,58445356)]
def patch():
 d=bytearray(rom)
 for a,b,c,n,l,g,v,end in sites:
  blob=code(a,b,n,l,g,v,c)
  assert len(blob)==b-a
  d[a:b]=blob
  d[c:c+10]=struct.pack('<5H',9,9,9,9,0x6003|n<<4)
 return d
def compile_block(d,a,end):
 ops={}
 for ins in cs.disasm(bytes(d[a:end]),a):
  x=ins.op_str.split(',')
  op=ins.mnemonic
  if op=='mov.l' and x[0].startswith('0x'):
   x[0]='#'+str(u(d,int(x[0],16)))
   op='mov'
  def val(s):
   if s.startswith('#'):return int(s[1:])
   if s.startswith('0x'):return int(s,16)
   return s
  ops[ins.address]=op,list(map(val,x))
 assert len(ops)*2==end-a
 return ops
def run(ops,a,end,h,m,base,initial=None):
 r={'r0':h,'r8':100,'r9':base,'r10':0xab218c,'r11':0xe1003c}
 r['r13' if a in (59777288,59777304) else 'r12']=0xe10074
 r['r12' if a in (59777288,59777304) else 'r13']=0x946388
 if initial:r.update(initial)
 pc=a;later=None;out=[]
 while pc!=end:
  action=later;later=None
  op,x=ops[pc];pc+=2
  f=x[0];dst=x[-1]
  if op=='mov':r[dst]=r[f] if isinstance(f,str) else f
  elif op=='mov.l':r[dst]=r[f[1:]]
  elif op=='movt':r[dst]=int(t)
  elif op=='add':r[dst]+=r[f] if isinstance(f,str) else f
  elif op=='cmp/hi':t=(r[dst]&0xffffffff)>r[f]
  elif op=='cmp/hs':t=(r[dst]&0xffffffff)>=r[f]
  elif op=='cmp/pz':t=r[f]>=0
  elif op=='bt':
   if t:pc=f
  elif op=='bf':
   if not t:pc=f
  elif op=='tst':t=(r[f]&r[dst])==0
  elif op=='bf/s':
   if not t:later=f
  elif op=='bra':later=f
  elif op=='dmuls.l':mach=(r[f]*r[dst])>>32
  elif op=='sts':r[dst]=mach
  elif op=='shar':r[f]>>=1
  elif op=='shll':t=r[f]<0;r[f]*=2
  elif op=='jsr':later=('call',r[f[1:]])
  elif op!='nop':raise Exception(op,x)
  if action is None:continue
  if type(action)==int:pc=action;continue
  fn=action[1];p,q=r['r4'],r['r5'];res=None
  if fn==0xe10074:
   assert p==100 and r['r6']==0
   res={0x946388:h,0x9463a8:m}[q]
  elif fn==0xe10030:assert (p,q)==(0xbe1980,100);res=200
  elif fn==0xe10098:assert p==200;out.append(q)
  elif fn==0xe1003c:
   assert p==100 and q==0xab218c
   out.append((r['r6'],r['r7']))
  elif fn==0x76e21c:assert q==10;res=p-int(p/q)*q
  else:raise Exception(hex(fn))
  for j in range(8):r.pop('r'+str(j),None)
  r['r0']=res
 assert len(out)==4+out[0] and later==None
 return out
def test(d):
 for a,b,c,n,l,g,v,end in sites:
  old,new=[compile_block(k,a,end) for k in (rom,d)]
  for base in (0,13):
   for h in [*range(24),-1,24,255,-10,99]:
    local=(h-2)%24 if 0<=h<24 else h
    for m in range(60):
     x=run(old,a,end,local,m,base)
     y=run(new,a,end,h,m,base)
     assert x==y,(h,m,x,y)
  print(a,'3480 cases matched original rendering at target hour')
if __name__=='__main__':test(patch())


