"""Offline R4 clock-renderer experiment. Does not write a ROM or a package."""
from build_ice import *
sys.path.insert(0,'.tools')
from capstone import Cs,CS_ARCH_SH,CS_MODE_SH4
cs=Cs(CS_ARCH_SH,CS_MODE_SH4)
with zipfile.ZipFile('build/AVIC-RZ501-Pioneer-RU-R4.zip') as archive:
 rom=archive.read((Path('NAVIVUP/AVICRZ09')/prg).as_posix())
assert hashlib.sha256(rom).hexdigest() in Path('build/AVIC-RZ501-Pioneer-RU-R4/sha256.txt').read_text()
def code(addr,end,reg,layer,lookup,visible):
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
 emit(0x6332,0x430b,0x6583,0xe30a,0x3032|reg<<8,0x0529)
 literal(3,visible)
 emit(0x6332,0x430b,0x6403)
 words.extend([9]*((end-addr)//2-len(words)-1))
 emit(0x6003|reg<<4)
 assert len(words)*2==end-addr
 return struct.pack('<%dH'%len(words),*words)
def sim(blob,addr,reg,hour):
 pc=addr
 ins={i.address:i for i in cs.disasm(blob,addr)}
 r={0:hour}
 while pc<addr+16:
  op=ins[pc];pc+=2
  if op.mnemonic=='mov' and op.op_str.startswith('r0,'):r[reg]=r[0]
  elif op.mnemonic=='mov':r[3]=int(op.op_str.split(',')[0][1:])
  elif op.mnemonic=='cmp/hi':t=(r[reg]&0xffffffff)>r[3]
  elif op.mnemonic=='cmp/pz':t=r[reg]>=0
  elif op.mnemonic=='bt':
   if t:pc=int(op.op_str,16)
  elif op.mnemonic=='add':r[reg]+=int(op.op_str.split(',')[0][1:])
  else:raise ValueError(op.mnemonic)
 assert pc==addr+16
 return r[reg]
lines=[]
for label,addr,end,units,reg,layer,lookup,visible in [('MenuClock',59777288,59777364,59777398,12,0x3902234,0x3902238,0x390223c),('MenuClock1',58445136,58445208,58445242,13,0x37bce74,0x37bce78,0x37bce7c)]:
 assert rom[units+10:units+12]!=bytes(2)
 assert rom[u(rom,layer)+62157312-0x856000:][:10]=='HourH'.encode('utf-16le')
 blob=code(addr,end,reg,layer,lookup,visible)
 ones=struct.pack('<5H',9,9,9,9,0x6003|reg<<4)
 for t in range(1440):
  hour=sim(blob,addr,reg,t//60)
  assert hour*60+t%60==(t-120)%1440
 for h in [-1,24,255]:assert sim(blob,addr,reg,h)==h
 lines.append(label+' : 1440/1440, JST 00:00 -> 22:00, 01:59 -> 23:59, 02:00 -> 00:00')
 for block,p in [(blob,addr),(ones,units)]:
  for i in cs.disasm(block,p):lines.append(f'{i.address} {i.mnemonic} {i.op_str}')
print(*lines[:25],sep='\n')
Path('analysis/R4-clock-simulation.txt').write_text('\n'.join(lines))

