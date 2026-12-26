from r7b import *
import r7b

compact='Prts/Menu/MenuClock1.lyt'
def layout7d():
 raw=layout7b()
 lo,st,end,k,d=universal.parse(raw)
 v=d[compact]
 assert v[2]==0x600 and v[0]==0x6a0026
 v[2]+=256
 v[5:5]=[0x6a8001,k['TouchPanel'],0,v[0],0x712900]
 buf=bytearray(raw[:lo])
 for n,w in enumerate(d.values()):
  put(buf,20+8*n,len(buf)-lo)
  buf+=struct.pack('<%dI'%len(w),*w)
 put(buf,8,st+20);put(buf,12,end+20)
 buf+=raw[st:]
 assert universal.parse(buf)[3:]==(k,d)
 return bytes(buf)

def firmware():
 d=r7b.firmware(layout7d)
 for i in range(0,84,28):
  a,c=[rb+x+i for x in (0xbe18d0,0xc89310)]
  assert d[a:a+16]==d[c:c+16] and d[a+20:a+28]==d[c+20:c+28]
  p,q=[cb+u(d,t+16) for t in (a,c)]
  assert d[p:p+12]==d[q:q+12]==bytes.fromhex('426002933e032b4309001802')
 assert u(d,58445496)==0xbe18d0 and list(loads(58445496))==[58445468]
 put(d,58445496,u(d,59777660))
 return d

def verify_map(d,raw):
 factory=(orig/prg).read_bytes()
 for a,b in [(58681500,58682860),(rb+0xbfc070,rb+0xbfc0e0)]:
  assert d[a:b]==factory[a:b]
 lo,st,end,k,data=universal.parse(raw)
 _,_,_,keys,prev=universal.parse(Path('ru/r6/layoutCreators.dat').read_bytes())
 _,_,_,_,stock=universal.parse(Path('analysis/layoutCreators.dat').read_bytes())
 assert k==keys and list(data)==list(prev) and len(data)==1306
 assert {n for n in data if data[n]!=prev[n]}=={clock,compact}
 assert 'Map/OverMap/TapClock.lyt' not in k
 for n in ['Map/OverMap/MapClock.lyt','Map/Operation/Navigation.lyt','Map/Operation/MapScroll.lyt']:
  assert data[n]==stock[n]
 assert u(d,58445496)==u(d,59777660)
 print('Factory map code, events, navigation, scroll and MapClock layouts OK')
