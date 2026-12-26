"""Host-only persistence model. No device I/O. UTC+7 is the fallback."""
import os,struct
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,subprocess
FILES=('RZ501TZA.DAT','RZ501TZB.DAT')
def encode(sequence,zone):
 if not 2<=zone<=12:raise ValueError(zone)
 return struct.pack('<4s4B',b'RZ5A',sequence,zone,255-sequence,255-zone)
def decode(buf):
 if len(buf)!=8:return None
 seq,z=buf[4:6]
 if 2<=z<=12 and encode(seq,z)==buf:return seq,z
def latest(a,b):
 x,y=decode(a),decode(b)
 if x is None:return (1,*y) if y else (-1,255,7)
 if y is None:return (0,*x)
 if (y[0]-x[0])%256==1:return (1,*y)
 if (x[0]-y[0])%256==1:return (0,*x)
 raise ValueError('inconsistent sequence numbers')
def read_pair(folder):
 if not folder.is_dir():raise OSError('storage unavailable')
 def read(n):
  try:
   with (folder/n).open('rb') as f:return f.read(9)
  except FileNotFoundError:return b''
 return [read(n) for n in FILES]
def restore(folder):
 try:return latest(*read_pair(folder))[2]
 except (OSError,ValueError):return 7
def persist(folder,zone):
 data=read_pair(folder)
 i,seq,previous=latest(*data)
 if i>=0 and previous==zone:return False
 idx=0 if i<0 else i^1
 record=encode((seq+1)%256,zone)
 dest=folder/FILES[idx]
 if len(data[idx])>8:raise ValueError('oversized file')
 if dest.exists() and data[idx] and not (data[idx].startswith(b'RZ5A') or b'RZ5A'.startswith(data[idx])):
  raise ValueError('unrecognized file')
 with dest.open('wb') as f:
  if f.write(record)!=8:raise IOError('short write')
  f.flush()
  os.fsync(f.fileno())
 if read_pair(folder)[idx]!=record or restore(folder)!=zone:raise IOError('readback')
 return True
class Selection:
 def __init__(self):
  self.zone=7
  self.loaded=False
  self.manual=False
 def startup(self,folder):
  if self.loaded or self.manual:return
  try:self.zone=latest(*read_pair(folder))[2]
  except (OSError,ValueError):return
  self.loaded=True
 def choose(self,folder,zone):
  if zone not in range(2,13):raise ValueError(zone)
  self.zone=zone;self.manual=True
  try:persist(folder,zone)
  except (OSError,ValueError):return False
  return True

def tests():
 count=0
 for z in range(2,13):
  for nxt in range(2,13):
   for seq in (0,1,254,255):
    old=encode(seq,z);new=encode((seq+1)%256,nxt)
    for i in range(8):
     for pair in [(old,new[:i]),(new[:i],old)]:
      assert latest(*pair)[2]==z
      count+=1
    assert latest(old,new)[2]==latest(new,old)[2]==nxt
    for bit in range(64):
     bad=bytearray(new);bad[bit//8]^=1<<(bit%8)
     assert latest(old,bad)[2]==z and latest(bad,b'')[2]==7
 with TemporaryDirectory() as tmp:
  folder=Path(tmp)
  assert restore(folder)==7
  for zone in range(2,13):
   assert persist(folder,zone) and not persist(folder,zone)
   value=subprocess.check_output([sys.executable,'-B',__file__,'read',tmp])
   assert int(value)==zone
  for j in range(260):
   zone=2+j%11
   assert persist(folder,zone) and restore(folder)==zone
  missing=folder/'not-mounted'
  before=read_pair(folder)
  ui=Selection();ui.startup(missing)
  assert ui.zone==7 and not ui.loaded
  ui.startup(folder)
  assert ui.zone==zone and read_pair(folder)==before
  ui=Selection();ui.startup(missing)
  assert not ui.choose(missing,3)
  ui.startup(folder)
  assert ui.zone==3 and read_pair(folder)==before
  assert ui.choose(folder,3) and restore(folder)==3
  bad=folder/FILES[latest(*read_pair(folder))[0]^1]
  bad.write_bytes(b'RZ5Aother file')
  assert not ui.choose(folder,5) and restore(folder)==3
  assert bad.read_bytes()==b'RZ5Aother file'
  assert set(p.name for p in folder.iterdir())==set(FILES)
 return ['Late mount, unavailable storage, manual retry and oversized file OK',f'{count} interrupted writes OK', '30976 single-bit faults OK', '11 fresh reader processes OK', '260 changes including sequence wrap OK']
if __name__=='__main__':
 if len(sys.argv)==3 and sys.argv[1]=='read':print(restore(Path(sys.argv[2])))
 else:print(*tests(),sep='\n')
