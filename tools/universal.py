import re
from build_ice import *
from compress_ru import compress
cb=53486080-0x11000
rb=62157312-0x856000
zones=['Калининград','Москва','Самара','Екатеринбург','Омск','Новосибирск','Иркутск','Якутск','Владивосток','Магадан','Камчатка']
screen='Settings/TimeSet/VideoTimeDispSet.lyt'
parent='Settings/SystemSet/OtherSetMenu.lyt'
def parse(raw):
 lo,st,end=struct.unpack_from('<III',raw,4)
 key={m.group().decode():m.start()//4 for m in re.finditer(rb'[ -~]+',raw[st:end])}
 names={i:s for s,i in key.items()}
 index=[(names[i],lo+p) for i,p in struct.iter_unpack('<II',raw[16:lo])]+[('',st)]
 data={n:list(struct.unpack_from('<%dI'%((q-p)//4),raw,p)) for (n,p),(_,q) in zip(index,index[1:])}
 return lo,st,end,key,data
def layout():
 raw=Path('analysis/layoutCreators.dat').read_bytes()
 lo,st,end,key,data=parse(raw)
 tail=bytearray(raw[end:])
 def text(s):
  i=len(tail)//4
  b=s.encode('utf-16le')+bytes(2)
  tail.extend(b.ljust((len(b)+3)//4*4,b'\xff'))
  return i
 v=data[screen]
 assert len(v)==71 and v[2]==5<<8
 w=v[:5]
 w[2]=14<<8
 for h,city in enumerate(zones,2):
  x=36+(h%2)*388
  y=72+((h-2)//2)*65
  w+=v[17:19]+[key['DayBtn'+str(h)],x<<16|y,v[21],0x660003,0x734800,text(f'UTC+{h}  {city}')]+v[27:30]
 w+=[0x648001,key['Prts/Menu/MenuClock.lyt'],key['Clock'],549<<16|409,0x7a0026,0x670000,key['Prts/Menu/MenuClock.csc']]
 w+=v[43:56]+[0xfb54800,text('Часовой пояс')]+v[60:]
 data[screen]=w
 other=data[parent]
 label=text('Часовой\nпояс')
 for i in [101,48,19]:
  assert other[i]==key['STR_MM_07_05_88_RES_02']
  other[i-3:i+1]=[0x734800,label]
 header=bytearray(raw[:lo]);body=bytearray()
 for i,(name,values) in enumerate(data.items()):
  put(header,20+8*i,len(body))
  body+=struct.pack('<%dI'%len(values),*values)
 put(header,8,lo+len(body));put(header,12,lo+len(body)+end-st)
 result=bytes(header+body+raw[st:end]+tail)
 assert parse(result)[4]==data
 return result
def patch(d):
 # HMIManager SH4, exact RZ501 dump only. Reuse the video-clock screen.
 assert u(d,56251112)==64802720-rb and u(d,64361964)==56250488-cb
 assert u(d,62047380)==67994028-rb and u(d,62296232)==53842620-cb
 assert u(d,62297480)==53853792-cb
 ev=64802720
 orig_events=bytes(d[ev:ev+224])
 assert not any(orig_events[196:])
 # Preserve the two adjacent C++ unwind descriptors, including internal pointers.
 for old,new,ptr in [(64803080,56250632,56250484),(64803144,56250696,56250900)]:
  assert u(d,ptr)==old+8-rb and u(d,old+8)==0x19930522
  d[new:new+64]=d[old:old+64]
  for off in [16,32]:
   v=u(d,old+off)+rb
   assert old<=v<old+64
   put(d,new+off,new-cb+v-old)
  put(d,ptr,new-cb+8)
 # Keep the lifecycle callbacks but retire the old ON/OFF highlighting routine.
 d[56250488:56250492]=bytes.fromhex('0b000900')
 events=bytearray(orig_events[:112])
 for h,ident in enumerate(range(21,0,-2),2):
  pos=56250492+8*(h-2)
  target=56250584
  # mov.l literal,r3 / jmp @r3 / mov #ident,r5 (delay slot) / nop
  struct.pack_into('<4H',d,pos,0xd300+(target-pos-4)//4,0x432b,0xe500+ident,9)
  put(d,target,53871832-cb)
  nm=('DayBtn'+str(h)+'\0').encode('utf-16le')
  s=d.index(nm,62157312,68155670)
  assert d[s-2:s]==bytes(2) and s%4==0
  row=bytearray(orig_events[112:140]);put(row,4,s-rb);put(row,16,pos-cb)
  events+=row
 events+=orig_events[168:]
 assert len(events)==476
 d[ev:ev+len(events)]=events
def install(d,zone):
 assert zone=='menu'
 patch(d)
 raw=layout()
 b=compress(raw)
 e,p,s,c=dict(slots(d))['layoutCreators.dat']
 _,prev,_,used=dict(slots(d))['initDB.dat']
 assert p==92655496 and c==343365
 # Both files share a contiguous reserved area. Keep all other ROM offsets.
 delta=max(0,(len(b)-c+3)//4*4)
 assert p-delta>=prev+used and not any(d[p-delta:p])
 put(d,e+24,u(d,e+24)-delta)
 struct.pack_into('<II',d,e+12,len(raw),len(b))
 d[p-delta:p+c]=b.ljust(c+delta,b'\0')
 print('layout',len(raw),len(b),delta)
 assert unpack(b,16)==raw
if __name__=='__main__':
 import build_ice
 build_ice.timezone=install
 build('menu')

