raise SystemExit('Universal-lab withdrawn: invalid image offsets. Do not stage.')
from build_ice import *
disk=Path('D:/')
folder=disk/'NAVIVUP'
backup=disk/'RZ501_ORIGINAL_04011000'
stage=disk/'RZ501_STAGE'
archive=Path('build/Ice02-RU-Universal-lab.zip')
assert sha(archive)=='285fb7bd68bf3018993b0cbbefdacc8fe849ab384d2ddd93c69f50f0e5b10e22'
assert folder.is_dir() and not backup.exists() and not stage.exists()
assert sha(folder/'AVICRZ09/PS140PLT.VER')==sha(orig/'PS140PLT.VER')
manifest={Path(n):h for h,n in (s.split(None,1) for s in archive.with_suffix('').joinpath('sha256.txt').read_text().splitlines())}
assert len(manifest)==56
stage.mkdir()
with zipfile.ZipFile(archive) as z:
 for n,h in manifest.items():
  assert n.parts[0]=='AVICRZ09' and '..' not in n.parts
  raw=z.read((Path('NAVIVUP')/n).as_posix())
  assert hashlib.sha256(raw).hexdigest()==h
  p=stage/n
  p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:
   f.write(raw)
   f.flush()
   os.fsync(f.fileno())
assert {p.relative_to(stage):sha(p) for p in stage.rglob('*') if p.is_file()}==manifest
folder.rename(backup)
try:stage.rename(folder)
except Exception:
 backup.rename(folder)
 raise
print('verified',len(manifest),folder,backup)
