from pathlib import Path
import struct,subprocess,tempfile
pack=struct.pack
def cab(chunks,w):
 n=len(chunks)
 files=bytearray(); folders=bytearray();data=bytearray()
 for i,(b,size) in enumerate(chunks):
  files+=pack('<IIHHHH',size,0,i,0x5021,0,32)+f'{i:04}.bin\0'.encode()
 start=36+8*n+len(files)
 for b,size in chunks:
  folders+=pack('<IHH',start+len(data),1,3+(w<<8))
  data+=pack('<IHH',0,len(b),size)+b
 return pack('<4s5IBB5H',b'MSCF',0,start+len(data),0,36+8*n,0,3,1,n,n,0,1,0)+folders+files+data
def unpack(buf,w):
 size=int.from_bytes(buf[:3],'little')
 count=(size+4095)//4096
 offsets=[3*(count+1)]+[int.from_bytes(buf[i:i+3],'little') for i in range(3,3*count+1,3)]
 assert offsets[-1]==len(buf)
 chunks=[]
 for i,(s,e) in enumerate(zip(offsets,offsets[1:])):
  x=buf[s:e]
  chunks.append((x[16:],min(4096,size-4096*i)))
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp)
  (t/'a.cab').write_bytes(cab(chunks,w))
  p=subprocess.run(['expand.exe','a.cab','-F:*','.'],cwd=t,capture_output=True)
  print(w,p.returncode,len(list(t.glob('*.bin'))),p.stdout[-120:])
  if p.returncode==0:
   d=b''.join((t/f'{i:04}.bin').read_bytes() for i in range(count))
   assert len(d)==size
   return d
if __name__=='__main__':
 for w in range(15,22):
  d=unpack(Path('analysis/initDB.dat.compressed').read_bytes(),w)
  if d:
   print(d[:72]);Path('analysis/initDB.dat').write_bytes(d);break
