"""Archive modified NAVIVUP packages as deltas against a local factory extraction."""
from pathlib import Path
import hashlib,zipfile,struct,zlib,json,sys,os
root=Path(__file__).resolve().parent
folder=root/'patches'
def digest(data):return hashlib.sha256(data).hexdigest()
def pack():
 import base64
 folder.mkdir(exist_ok=True)
 chunks={};index={};known={};original={}
 for f in sorted(Path('build').glob('*.zip')):
  if 'Original' in f.name:continue
  rows=[]
  with zipfile.ZipFile(f) as z, f.open('rb') as fp:
   assert len(z.infolist())==56
   for info in z.infolist():
    n=info.filename
    assert n.startswith('NAVIVUP/AVICRZ09/') and '..' not in n and info.flag_bits==0 and info.compress_type==8
    if n not in original:original[n]=(Path('original')/n).read_bytes()
    base=original[n]
    fp.seek(info.header_offset);h=fp.read(30)
    header=h+fp.read(sum(struct.unpack_from('<HH',h,26)))
    data=fp.read(info.compress_size)
    key=digest(data)
    if key not in known:
     raw=z.read(info)
     diff=[]
     for i in range(0,len(raw),65536):
      b=raw[i:i+65536]
      if b!=base[i:i+len(b)]:
       k=digest(b);chunks[k]=b;diff.append((i,k))
     known[key]=[n,len(raw),diff,digest(base)]
    assert known[key][0]==n
    rows.append([header.hex(),key])
   fp.seek(z.start_dir)
   index[f.stem]=[digest(f.read_bytes()),rows,fp.read().hex()]
  print(f.stem,len(chunks),flush=True)
 with zipfile.ZipFile(folder/'blocks.rz','w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for k,b in chunks.items():z.writestr(k,b)
 (folder/'index.json').write_text(json.dumps([index,known],indent=1))
 (folder/'SHA256SUMS').write_text(''.join(v[0]+'  '+k+'.zip\n' for k,v in index.items()))
if __name__=='__main__':pack()
