from optimize import *
from pathlib import Path
import collections
dr=(out/'initDB.ru.layout.draft.dat').read_bytes()
d=entries(dr)
names={t[:-1]:x for x,t in d.items()}
shorts=[1296+2*i for i in range(14720)]+[1389820+i*8+j for i in range(92) for j in (4,6)]
fix={'n/P32_bmp/P32_MN_1011.bmp':'mn/P32_bmp/P32_MN_1011.bmp','mn/P08_gif/Common/P08_MN_4021__8x1.gif':'mn/P08_gif/P08_MN_4021__8x1.gif'}
def remap(t):return fix.get(t,t)
def old(i):return original[struct.unpack_from('<H',src,i)[0]]
early={names[remap(old(i))] for i in shorts}
def make():
 buf=bytearray(dr[:start]);idx={}
 for x in sorted(d,key=lambda x:(x not in early,d[x])):
  idx[x]=(len(buf)-start)//4
  buf+=pack_text(d[x][:-1])
 for i,x,n in refs(dr):
  y=names[remap(d[x][:-1])] if n==b'CONST_ImageID' else x
  struct.pack_into('<I',buf,i,idx[y])
 for i in shorts:struct.pack_into('<H',buf,i,idx[names[remap(old(i))]])
 assert idx[0]==0 and max(idx[x] for x in early)<65536
 return bytes(buf)
if __name__=='__main__':
 raw=make()
 z=compress(raw)
 print(len(z),len(early))
 assert len(z)<=438297 and unpack(z,16)==raw
 (out/'initDB.ice3.dat').write_bytes(raw)
 (out/'initDB.ice3.dat.compressed').write_bytes(z)
