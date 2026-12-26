from r7c import *
import r7ctest
import tempfile
def build_test():
 r4=Path('build/AVIC-RZ501-Pioneer-RU-R4.zip')
 assert sha(r4)=='ef87cb0ea145f90bfcacf7fd44eb7ee677b8a9f76e5d3f505c8eb5aadc8bd968'
 dest=Path('build/AVIC-RZ501-Pioneer-RU-R7C-ZONES-TEST')
 dest.mkdir(exist_ok=True)
 d=firmware()
 check(rom,0x04011004)
 ver=0x04011010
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
   assert raw==d
   r7ctest.verify(raw)
   from resource_gate import readarc,verify_db,art
   for name in ['initDB.dat','layoutCreators.dat']:
    e,p,r,c=dict(slots(raw))[name]
    payload=unpack(raw[p:p+c],16)
    assert payload==(layout7c() if name=='layoutCreators.dat' else Path('ru/r6',name).read_bytes()) and r==len(payload)
    if name=='initDB.dat':verify_db(payload,readarc((out/art).read_bytes()),dest/'images.csv')
   for k,(e,p,s,c) in slots(rom):
    if k not in ('initDB.dat','layoutCreators.dat'):
     assert dict(slots(raw))[k]==(e,p,s,c) and raw[p:p+c]==rom[p:p+c]
   for a,b in [(8,16),(140,144),(508,512),(4706636,4706652),(53843814,53843816),(53843846,53843852),(56250484,56250760),(56250900,56250904),(57507872,57507890),(57507908,57507924),(59777660,59777664),(58445496,58445500),(58682840,58682844),(58682308,58682330),(0x37f6d64,0x37f6d68),(64361964,64361968),(64802720,64803196),(page,page+4096),(92217196,92998864),(93012892,93012908),(93012920,93012936)]:
    raw[a:b]=rom[a:b]
   for a,b,c,*rest in sites:
    raw[a:b]=rom[a:b];raw[c:c+10]=rom[c:c+10]
   assert raw==rom,next(i for i,(a,b) in enumerate(zip(raw,rom)) if a!=b)
  report='AVIC-RZ501 R7C ClockDisp UTC+2..12 TEST. Pioneer graphics.\nSH4 simulation with mocked NFile, GetUTC and GUI, no device test. Display only.\n56 files checked. R4 graphics unchanged.\n'+sha(pending)
  (dest/'check.txt').write_text(report)
  (dest/'sha256.txt').write_text('\n'.join(manifest)+'\n')
  pending.replace(dest.with_suffix('.zip'))
  print(report)
if __name__=='__main__':build_test()
