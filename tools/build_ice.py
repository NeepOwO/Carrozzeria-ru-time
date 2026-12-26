from pathlib import Path
import struct,hashlib,shutil,zlib,zipfile,sys,argparse
from unpack import unpack
if not __debug__ or sys.byteorder!='little': raise RuntimeError()
root=Path(__file__).resolve().parent
import os
os.chdir(root)
orig=Path('original/NAVIVUP/AVICRZ09')
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
u=lambda d,i:struct.unpack_from('<I',d,i)[0]
def put(d,i,x):struct.pack_into('<I',d,i,x)
def total(d):return sum(memoryview(d).cast('I'))&0xffffffff
def slots(d):
 h=512+u(d,584)
 base=u(d,h+8)-512
 for j in range(u(d,h+48)):
  e=h+84+32*u(d,h+16)+28*j
  s,c,n,p=struct.unpack_from('<4I',d,e+12)
  yield d[n-base:d.index(b'\0',n-base)].decode('ascii'),(e,p-base,s,c)
assets={'initDB.dat':('initDB.ice3.dat','initDB.ice3.dat.compressed'),'HiraUDSansPIZhJaKo-W4.ttc':('HiraUDSansPIZhJaKo-W4.RU.ttc','HiraUDSansPIZhJaKo-W4.RU.dat.compressed')}
prg=Path('PLATFORM/PS140PLT.PRG')
def check(d,ver):
 assert u(d,4)==u(d,136)==len(d)-512
 assert u(d,8)==u(d,140)==total(memoryview(d)[512:])
 assert u(d,508)==total(d[:508]) and u(d,12)==ver
def record(p):
 b=p.read_bytes()
 return struct.pack('<II',len(b),zlib.crc32(b))
def versions(out,ver,d,write):
 for folder,key in [('APL','APL'),('PLATFORM','PLT')]:
  name='PS140'+key+'.VER'
  old=(orig/name).read_bytes()
  assert zlib.crc32(old[:-4])==u(old,len(old)-4) and u(old,8)==0x04011000
  v=bytearray(old)
  put(v,8,ver)
  if key=='PLT':
   put(v,24,len(d)-512)
   put(v,28,u(d,8))
   put(v,32,ver)
  files=[p for p in (orig/folder).rglob('*') if p.is_file()]
  assert len(files)==u(old,44)
  for p in files:
   rec=record(p)
   assert old.count(rec)==1
   i=old.index(rec)
   assert p.name.lower() in old[i-56:i].decode('utf-16le').lower(),p
   v[i:i+8]=record(out/p.relative_to(orig))
  put(v,len(v)-4,zlib.crc32(v[:-4]))
  if write:(out/name).write_bytes(v)
  assert (out/name).read_bytes()==v
def build(zone,*,stock=False):
 if stock:assert zone is None
 expected={Path(n):h for h,n in (s.split(None,1) for s in Path('sha256.txt').read_text().splitlines())}
 assert len(expected)==56 and expected=={p.relative_to(orig.parent):sha(p) for p in orig.rglob('*') if p.is_file()}
 d=bytearray((orig/prg).read_bytes())
 check(d,0x04011000)
 versions(orig,0x04011000,d,False)
 tag='Ice02-RU-R3' if zone=='menu' else 'Ice02-RU-R3-test'+('' if zone is None else f'-UTC{zone:+d}')
 if stock:tag='AVIC-RZ501-Pioneer-RU-R4'
 dest=Path('build')/tag
 dest.mkdir(parents=True,exist_ok=True)
 import tempfile
 scratch=tempfile.TemporaryDirectory(dir=dest)
 out=Path(scratch.name)/'NAVIVUP/AVICRZ09'
 ver=0x04011004 if stock else 0x04011003
 table=dict(slots(d))
 for name,(plain,packed) in assets.items():
  e,p,s,c=table[name]
  raw=(Path('ru')/plain).read_bytes()
  b=(Path('ru')/packed).read_bytes()
  assert len(b)<=c
  d[p:p+c]=b.ljust(c,b'\0')
  struct.pack_into('<II',d,e+12,len(raw),len(b))
 if zone is not None:timezone(d,zone)
 put(d,12,ver)
 val=total(memoryview(d)[512:])
 for i in [8,140]:put(d,i,val)
 put(d,508,total(d[:508]))
 shutil.copytree(orig,out,dirs_exist_ok=True)
 (out/prg).write_bytes(d)
 art=Path('APL/Resource/Mame/image.iarc')
 source=Path('ru/ice4/image.iarc')
 if not stock:shutil.copyfile(source,out/art)
 fonts=list(Path('ru/mbf-test/JP').glob('*.mbf'))
 assert len(fonts)==7
 for p in fonts:shutil.copyfile(p,out/'PLATFORM/Fonts/JP'/p.name)
 versions(out,ver,d,True)
 assert (out/prg).read_bytes()==d
 d=(out/prg).read_bytes()
 check(d,ver)
 versions(out,ver,d,False)
 for name,(plain,_) in assets.items():
  e,p,s,c=dict(slots(d))[name]
  raw=unpack(d[p:p+c],16)
  assert len(raw)==s and raw==(Path('ru')/plain).read_bytes()
 from resource_gate import validate
 validate(out,dest/'resources.csv')
 actual={p.relative_to(out.parent):sha(p) for p in out.parent.rglob('*') if p.is_file()}
 assert actual.keys()==expected.keys()
 changes=[str(n) for n,h in actual.items() if h!=expected[n]]
 assert len(changes)==(10 if stock else 11),changes
 (dest/'sha256.txt').write_text(''.join(f'{h}  {n}\n' for n,h in actual.items()))
 archive=dest.with_suffix('.zip')
 pending=Path(scratch.name)/'pending.zip'
 with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
  for n in actual:z.write(out.parent/n,Path('NAVIVUP')/n)
 with zipfile.ZipFile(pending) as z:
  assert len(z.namelist())==56
  for n,h in actual.items():assert hashlib.sha256(z.read((Path('NAVIVUP')/n).as_posix())).hexdigest()==h
 if zone=='menu':
  import subprocess
  subprocess.run([sys.executable,'-X','utf8','check_universal.py',str(pending),str(dest/'check.txt')],check=True)
 if stock:
  from check_pioneer import verify
  verify(pending,dest)
 pending.replace(archive)
 scratch.cleanup()
 print('OK',archive,sha(archive),flush=True)
def timezone(d,zone):
 assert 2<=zone<=12
 for table,start,idx in [(62307576,53871872,{h:2*(12-h) for h in range(2,13)}),(62321904,53902888,dict(zip(range(2,13),[22,21,19,17,14,12,11,9,7,5,3])))]:
  def entry(h):return table+2*idx[h]
  def seconds(h):
   a=start+struct.unpack_from('<H',d,entry(h))[0]
   if a in (53902974,53903026):
    assert d[a+2:a+4]==(bytes.fromhex('a368') if a==53902974 else bytes.fromhex('9368'))
    a=53902874 if a==53902974 else 53902876
   assert d[a+1]>>4 in (9,13)
   w=2 if d[a+1]>>4==9 else 4
   pos=a//w*w+4+w*d[a]
   return int.from_bytes(d[pos:pos+w],'little',signed=True)
  assert all(seconds(h)==h*3600 for h in idx)
  d[entry(9):entry(9)+2]=d[entry(zone):entry(zone)+2]
  assert seconds(9)==zone*3600
if __name__=='__main__':
 arg=argparse.ArgumentParser()
 arg.add_argument('zone',choices=['all','base']+list(map(str,range(2,13))))
 z=arg.parse_args().zone
 for zone in ([7,9,2,3,4,5,6,8,10,11,12] if z=='all' else [None if z=='base' else int(z)]):build(zone)



