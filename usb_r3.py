from build_ice import *
import stat
drive=Path('D:/')
folder=drive/'NAVIVUP'
stage=drive/'RZ501_STAGE_R3'
retired=drive/'RZ501_RETIRED_LAB'
assert not stage.exists() and not retired.exists()
assert (drive/'RZ501_ORIGINAL_04011000').is_dir()
def manifest(name):
 return {Path(n):h for h,n in (s.split(None,1) for s in Path('build',name,'sha256.txt').read_text().splitlines())}
def files(base):
 assert base.resolve()==base and base.parent==drive
 items=list(base.rglob('*'))
 assert all(not (p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT) for p in items)
 return {p.relative_to(base):sha(p) for p in items if p.is_file()}
old=manifest('Ice02-RU-Universal-lab')
new=manifest('Ice02-RU-R3')
assert old.keys()==new.keys() and len(old)==56
archive=Path('build/Ice02-RU-R3.zip')
assert sha(archive)=='0b017e55f2540d1bf08c9fef9a249ebc29a742df524eb30bd5818034140e5005'
assert files(folder)==old,'unexpected contents'
print('old confirmed',flush=True)
stage.mkdir()
with zipfile.ZipFile(archive) as z:
 for n,h in new.items():
  assert n.parts[0]=='AVICRZ09' and '..' not in n.parts
  raw=z.read((Path('NAVIVUP')/n).as_posix())
  assert hashlib.sha256(raw).hexdigest()==h
  dest=stage/n
  dest.parent.mkdir(parents=True,exist_ok=True)
  with dest.open('xb') as f:
   f.write(raw)
   f.flush()
   os.fsync(f.fileno())
assert files(stage)==new
print('stage verified',flush=True)
folder.rename(retired)
try:stage.rename(folder)
except Exception:
 retired.rename(folder)
 raise
assert files(folder)==new
assert retired.resolve()==Path('D:/RZ501_RETIRED_LAB')
for n in old:
 path=retired/n
 assert path.resolve().is_relative_to(retired)
 path.unlink()
for p in sorted(retired.rglob('*'),key=lambda p:len(p.parts),reverse=True):
 if p.is_dir():p.rmdir()
retired.rmdir()
print('R3 verified and old removed')
