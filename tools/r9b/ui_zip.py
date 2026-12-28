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

import re
screen='Settings/TimeSet/VideoTimeDispSet.lyt'
parent='Settings/SystemSet/OtherSetMenu.lyt'
def parse(raw):
 lo,st,end=struct.unpack_from('<III',raw,4)
 key={m.group().decode():m.start()//4 for m in re.finditer(rb'[ -~]+',raw[st:end])}
 names={i:s for s,i in key.items()}
 index=[(names[i],lo+p) for i,p in struct.iter_unpack('<II',raw[16:lo])]+[('',st)]
 data={n:list(struct.unpack_from('<%dI'%((q-p)//4),raw,p)) for (n,p),(_,q) in zip(index,index[1:])}
 return lo,st,end,key,data
