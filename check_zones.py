from pathlib import Path
import hashlib,struct,zipfile,os
os.chdir(Path(__file__).resolve().parent/'build')
prg='NAVIVUP/AVICRZ09/PLATFORM/PS140PLT.PRG'
tag='Ice02-RU-R3'
with zipfile.ZipFile(tag+'-test.zip') as z:
 base=z.read(prg)
 common={n:hashlib.sha256(z.read(n)).digest() for n in z.namelist() if n not in [prg,'NAVIVUP/AVICRZ09/PS140PLT.VER']}
assert len(common)==54
result=[]
for h,branch in enumerate([142,138,126,114,96,86,80,68,56,44,32],2):
 path=Path(f'{tag}-test-UTC+{h}.zip')
 with zipfile.ZipFile(path) as z:
  assert len(z.infolist())==56
  d=z.read(prg)
  target=bytearray(base)
  struct.pack_into('<H',target,62307588,12*(12-h))
  struct.pack_into('<H',target,62321922,branch)
  assert d[512:]==target[512:],h
  assert (base==d)==(h==9)
  for n,s in common.items():assert hashlib.sha256(z.read(n)).digest()==s,n
 result.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name)
 print(h,'OK')
for n in [tag+'-test.zip',tag+'.zip']:
 result.append(hashlib.sha256(Path(n).read_bytes()).hexdigest()+'  '+n)
Path('SHA256-ZIP.txt').write_text('\n'.join(result)+'\n')
