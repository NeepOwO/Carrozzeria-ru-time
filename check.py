from pathlib import Path
import hashlib,shutil,os
src=Path('D:/NAVIVUP')
dst=Path('original/NAVIVUP')
def sha(p):
 with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def walk(p):
 for a in p.iterdir():
  if a.is_dir(): yield from walk(a)
  else: yield a
files=list(walk(src))
print(len(files),sum(p.stat().st_size for p in files))
assert files
with open('verification.txt','w') as log:
 for a in sorted(files,key=lambda p:p.stat().st_size):
  b=dst/a.relative_to(src)
  b.parent.mkdir(exist_ok=True,parents=True)
  if not b.exists() or a.stat().st_size!=b.stat().st_size: shutil.copyfile(a,b)
  h=sha(a)
  if sha(b)!=h:
   shutil.copyfile(a,b)
   assert sha(b)==h
  print(h,b.stat().st_size,b,file=log,flush=True)
  print(b,b.stat().st_size)
print('Verified')
