"""Reconstruct selected historical archives from a verified local NAVIVUP."""
from pathlib import Path
import argparse,hashlib,json,zipfile,zlib,tempfile
root=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def restore(source,names,verify):
 index,files=json.loads((root/'patches/index.json').read_text())
 if not names and not verify:
  print(*index,sep='\n');return
 cache={};bases={}
 with zipfile.ZipFile(root/'patches/blocks.rz') as blocks:
  for name in names or index:
   if name not in index or Path(name).name!=name:raise ValueError(name)
   expected,rows,end=index[name]
   dest=root/'build'/(name+'.zip')
   if not verify and dest.exists():
    if sha(dest.read_bytes())!=expected:raise ValueError('Different file already exists: '+str(dest))
    print(name,'already verified');continue
   h=hashlib.sha256()
   dest.parent.mkdir(exist_ok=True)
   with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
    path=Path(tmp)/'new.zip'
    with path.open('wb') as out:
     def emit(data):
      h.update(data)
      if not verify:out.write(data)
     for header,key in rows:
      emit(bytes.fromhex(header))
      if key not in cache:
       rel,length,changes,basehash=files[key]
       p=(source/rel).resolve()
       if not p.is_relative_to(source.resolve()):raise ValueError(rel)
       if rel not in bases:bases[rel]=p.read_bytes()
       if sha(bases[rel])!=basehash:raise ValueError('Wrong factory file: '+rel)
       raw=bytearray(bases[rel][:length]);raw.extend(bytes(length-len(raw)))
       for off,k in changes:
        part=blocks.read(k)
        if sha(part)!=k:raise ValueError(k)
        raw[off:off+len(part)]=part
       c=zlib.compressobj(1,zlib.DEFLATED,-15)
       data=b''.join(c.compress(raw[i:i+8192]) for i in range(0,length,8192))+c.flush()
       if sha(data)!=key:raise ValueError('Compression mismatch: '+name+' '+rel)
       cache[key]=data
      emit(cache[key])
     emit(bytes.fromhex(end))
    if h.hexdigest()!=expected:raise ValueError('ZIP mismatch: '+name)
    if not verify:path.rename(dest)
   print(name,'OK',flush=True)
   cache={k:v for k,v in cache.items() if len(v)<10000000 or len(v)>40000000 and 'image.iarc' in files[k][0]}
if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--source',type=Path,default=root/'original')
 a.add_argument('--verify-all',action='store_true')
 a.add_argument('names',nargs='*')
 args=a.parse_args()
 restore(args.source,args.names,args.verify_all)
