from build_ice import *
import stat
drive=Path('D:/')
folder=drive/'NAVIVUP'
stage=drive/'RZ501_STAGE_R6'
retired=drive/'RZ501_RETIRED_R5'
assert not retired.exists() and (not stage.exists() or (stage.resolve()==stage and stage.is_dir() and not list(stage.iterdir())))
assert (drive/'RZ501_ORIGINAL_04011000').is_dir()
def manifest(name):
 return {Path(n):h for h,n in (s.split(None,1) for s in Path('build',name,'sha256.txt').read_text().splitlines())}
def files(base):
 assert base.resolve()==base and base.parent==drive
 items=list(base.rglob('*'))
 assert all(not (p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT) for p in items)
 return {p.relative_to(base):sha(p) for p in items if p.is_file()}
old=manifest('AVIC-RZ501-Pioneer-RU-R5-UTC7-TEST')
new=manifest('AVIC-RZ501-Pioneer-RU-R6-ZONES-TEST')
assert old.keys()==new.keys() and len(old)==56
archive=Path('build/AVIC-RZ501-Pioneer-RU-R6-ZONES-TEST.zip')
assert sha(archive)=='943fb4cf2b45e58ab9ec77237c9c96698e2bfbb86db08ecc6c4d555cbc8ebb5e'
assert files(folder)==old,'unexpected contents'
print('old confirmed',flush=True)
stage.mkdir(exist_ok=True)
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
import subprocess
subprocess.run(['powershell.exe','-NoProfile','-Command', '''$v=Get-Volume -DriveLetter D; if ($v.FileSystemLabel -ne 'PIONEER' -or $v.HealthStatus -ne 'Healthy' -or (Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='disk'} -MaxEvents 1).TimeCreated -gt [datetime]'2026-12-26T22:47:19'){exit 1}'''],check=True)
folder.rename(retired)
try:stage.rename(folder)
except Exception:
 retired.rename(folder)
 raise
assert files(folder)==new
assert retired.resolve()==Path('D:/RZ501_RETIRED_R5')
for n in old:
 path=retired/n
 assert path.resolve().is_relative_to(retired)
 path.unlink()
for p in sorted(retired.rglob('*'),key=lambda p:len(p.parts),reverse=True):
 if p.is_dir():p.rmdir()
retired.rmdir()
print('R6 verified and old removed')

