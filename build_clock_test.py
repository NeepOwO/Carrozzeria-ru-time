from clock_r5 import *
import tempfile
def build_test():
 r4=Path('build/AVIC-RZ501-Pioneer-RU-R4.zip')
 assert sha(r4)=='ef87cb0ea145f90bfcacf7fd44eb7ee677b8a9f76e5d3f505c8eb5aadc8bd968'
 dest=Path('build/AVIC-RZ501-Pioneer-RU-R5-UTC7-TEST')
 dest.mkdir(exist_ok=True)
 d=patch()
 check(rom,0x04011004)
 ver=0x04011005
 put(d,12,ver)
 val=total(memoryview(d)[512:])
 for p in (8,140):put(d,p,val)
 put(d,508,total(d[:508]))
 check(d,ver)
 with tempfile.TemporaryDirectory(dir=dest) as tmp, zipfile.ZipFile(r4) as z:
  out=Path(tmp)/'NAVIVUP/AVICRZ09'
  z.extractall(tmp)
  (out/prg).write_bytes(d)
  versions(out,ver,d,True)
  versions(out,ver,d,False)
  pending=Path(tmp)/'candidate.zip'
  with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as w:
   for name in z.namelist():w.write(Path(tmp)/name,name)
  with zipfile.ZipFile(pending) as w:
   assert w.namelist()==z.namelist() and len(w.namelist())==56
   changed=set();manifest=[]
   for name in w.namelist():
    data=w.read(name)
    rel=Path(name).relative_to('NAVIVUP')
    assert data==(out.parent/rel).read_bytes()
    if data!=z.read(name):changed.add(Path(name).name)
    manifest.append(hashlib.sha256(data).hexdigest()+'  '+str(rel))
   assert changed=={'PS140PLT.PRG','PS140PLT.VER','PS140APL.VER'}
   raw=bytearray(w.read((Path('NAVIVUP/AVICRZ09')/prg).as_posix()))
   check(raw,ver)
   test(raw)
   for a,b,c,*rest in sites:
    raw[a:b]=rom[a:b];raw[c:c+10]=rom[c:c+10]
   for i in [8,12,140,508]:raw[i:i+4]=rom[i:i+4]
   assert raw==rom
  report='AVIC-RZ501 R5 UTC+7 TEST. MenuClock and MenuClock1 only. No device test. System clock and date unchanged.\n6960 simulated cases passed with mocked UI and modulo calls.\n56 files checked. R4 graphics and layout unchanged.\n'+sha(pending)
  (dest/'check.txt').write_text(report)
  (dest/'sha256.txt').write_text('\n'.join(manifest)+'\n')
  pending.replace(dest.with_suffix('.zip'))
  print(report)
if __name__=='__main__':build_test()
