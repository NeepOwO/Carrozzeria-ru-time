from unpack import *
import hashlib
def compress(raw):
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)
  cmds=['.Set CabinetNameTemplate=test.cab','.Set DiskDirectoryTemplate=.','.Set CompressionType=LZX','.Set CompressionMemory=16','.Set MaxDiskSize=0','.Set MaxCabinetSize=0','.Set Cabinet=on','.Set Compress=on','.Set FolderFileCountThreshold=1']
  chunks=[raw[i:i+4096] for i in range(0,len(raw),4096)]
  for i,x in enumerate(chunks):
   nm=f'{i:04}.bin';(p/nm).write_bytes(x);cmds.append(nm)
  (p/'job.ddf').write_text('\n'.join(cmds)+'\n')
  r=subprocess.run(['makecab.exe','/F','job.ddf'],cwd=p,capture_output=True)
  if r.returncode:raise ValueError(r.stdout[-500:])
  b=(p/'test.cab').read_bytes()
  assert struct.unpack_from('<HHH',b,26)==(len(chunks),len(chunks),0),b[:36]
  off=3*(len(chunks)+1)
  data=bytearray();head=bytearray(len(raw).to_bytes(3,'little'))
  for i,x in enumerate(chunks):
   pos,n,t=struct.unpack_from('<IHH',b,36+i*8)
   _,size,orig=struct.unpack_from('<IHH',b,pos)
   assert n==1 and orig==len(x) and t==0x1003,(n,orig,t)
   data+=pack('<4I',16,orig,size,orig)+b[pos+8:pos+8+size]
   head+=(off+len(data)).to_bytes(3,'little')
  return bytes(head+data)
if __name__=='__main__':
 import sys
 for file in sys.argv[1:]:
  p=Path(file);raw=p.read_bytes()
  packed=compress(raw)
  print(file,len(packed),len(packed)-438297,packed[3*((len(raw)+4095)//4096+1):][:24].hex())
  assert unpack(packed,16)==raw
  print('Verified',hashlib.sha256(raw).hexdigest())
  if p.parent.name=='ru':p.with_suffix('.dat.compressed').write_bytes(packed)

