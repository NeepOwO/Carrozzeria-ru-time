"""Offline R4 clock-renderer experiment. Does not write a ROM or a package."""
from build_ice import *
sys.path.insert(0,'.tools')
from capstone import Cs,CS_ARCH_SH,CS_MODE_SH4
cs=Cs(CS_ARCH_SH,CS_MODE_SH4)
with zipfile.ZipFile('build/AVIC-RZ501-Pioneer-RU-R4.zip') as archive:
 rom=archive.read((Path('NAVIVUP/AVICRZ09')/prg).as_posix())
assert hashlib.sha256(rom).hexdigest() in Path('build/AVIC-RZ501-Pioneer-RU-R4/sha256.txt').read_text()
def dump(a,b):
 for i in cs.disasm(rom[a:b],a):
  x=i.op_str
  if i.mnemonic=='mov.l' and i.bytes[1]>>4==13:x+=' = '+hex(u(rom,i.address//4*4+4+i.bytes[0]*4))
  print(i.address,i.mnemonic,x)
import re
cb=53486080-0x11000
rb=62157312-0x856000
def refs(v):
 return [m.start() for m in re.finditer(re.escape(struct.pack('<I',v)),rom) if m.start()%4==0]
def loads(p):
 for a in range(p-1024,p,2):
  if rom[a+1]>>4==13 and a//4*4+4+4*rom[a]==p:yield a
