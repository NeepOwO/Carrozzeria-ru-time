from r7a import *
import r7a
clock='Prts/Menu/MenuClock.lyt'
script='Prts/Menu/MenuClock.csc'
def layout7b():
 raw=Path('ru/r6/layoutCreators.dat').read_bytes()
 lo,st,end,k,d=universal.parse(raw)
 v=d[clock];assert v[:3]==[0x7a0026,0xff000000,0x600]
 t=d['AV/AVAUX/BaseOpe.lyt'];j=t.index(k['TouchPanel'])
 touch=t[j-1:j+4]
 assert touch==[0x6a8001,k['TouchPanel'],0,0x34001e3,0x712900]
 touch[3]=v[0]
 v[2]+=256
 v[5:5]=touch
 buf=bytearray(raw[:lo])
 for n,w in enumerate(d.values()):
  put(buf,20+8*n,len(buf)-lo)
  buf+=struct.pack('<%dI'%len(w),*w)
 put(buf,8,st+20);put(buf,12,end+20)
 buf+=raw[st:]
 assert universal.parse(buf)[3:]==(k,d)
 parents=[n for n,w in d.items() for i,j in enumerate(w) if j==k[clock] and w[i-1]>>16==0x64]
 assert all(k[script] in d[n] for n in parents)
 assert 'AV/BTAudio/BaseOpe.lyt' in parents
 print(len(parents),'clock instances with script')
 return bytes(buf)
def native():
 b,l=r7a.native()
 assert len(b)%4==0
 l['tap']=origin+len(b)
 # Same ABI as stock mode 22 launch at 56052974. Tail call preserves PR.
 assert u(rom,0x3574e24)==0xe10068 and rom[56052974:56052976]==bytes.fromhex('16e6')
 b+=struct.pack('<6HI',0xd302,0x6332,0xe501,0x432b,0xe616,9,0xe10068)
 l['events']=origin+len(b)
 b+=rom[rb+0xc89310:rb+0xc89364]
 row=list(struct.unpack_from('<7I',rom,rb+0xc340d4))
 assert row[:4]==[0xab27a8,0xa82b54,0,0] and row[5:]==[0,1]
 row[4]=l['tap']
 b+=struct.pack('<7I',*row)+bytes(28)
 assert origin+len(b)<=vpage+4096
 return b,l
def firmware(make_layout=layout7b):
 d=r7a.firmware()
 b,l=native()
 assert list(loads(59777660))==[59777632] and u(d,59777660)==0xc89310
 put(d,59777660,l['events'])
 put(d,4706636,0xb44+len(b))
 d[page+0xb44:page+0xb44+len(b)]=b
 raw=make_layout()
 z=universal.compress(raw)
 e,p,_,c=dict(slots(d))['layoutCreators.dat']
 _,q,_,sz=dict(slots(d))['initDB.dat']
 dst=92998864-((len(z)+3)//4)*4
 assert dst>=q+sz and p+c<=92998864
 d[min(dst,p):92998864]=bytes(92998864-min(dst,p))
 d[dst:dst+len(z)]=z
 put(d,e+24,dst+base);put(d,e+12,len(raw));put(d,e+16,len(z))
 assert universal.unpack(z,16)==raw
 return d
