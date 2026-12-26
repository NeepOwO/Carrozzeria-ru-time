from r7b import *
import r7b
mapname='Map/OverMap/MapClock.lyt'
clone='Map/OverMap/TapClock.lyt'
def layout7c():
 raw=layout7b()
 lo,st,end,k,d=universal.parse(raw)
 compact=d['Prts/Menu/MenuClock1.lyt']
 assert compact[2]==0x600 and compact[0]==0x6a0026
 compact[2]+=256
 compact[5:5]=[0x6a8001,k['TouchPanel'],0,compact[0],0x712900]
 mv=d[mapname].copy()
 assert mv[22]==k['ClockMark'] and mv[25]==0x650002 and mv[5]==364 and mv[91]==0x480000
 mv[25]+=1;mv[5]+=20
 mv[26:26]=[0x6a8001,k['TouchPanel'],0,0x7a0026,0x712900]
 assert clone not in k and u(raw,0)&65535==len(d)
 names=raw[st:end];key=len(names)//4
 extra=clone.encode()+bytes(1)
 names+=extra+bytes(-len(extra)%4)
 enabled=[]
 for n,w in d.items():
  if n.startswith(('DataUpdate/','Interrupt/')):continue
  for i,t in enumerate(w):
   if t==k[mapname] and w[i-1]==0x648001:
    assert w[i+5]==k['Map/OverMap/MapClock.csc']
    w[i]=key;enabled.append(n)
 assert 'Map/Operation/Navigation.lyt' in enabled and 'Map/Operation/MapScroll.lyt' in enabled
 d[clone]=mv
 head=bytearray(raw[:lo]+bytes(8))
 put(head,0,u(raw,0)+1);put(head,4,lo+8)
 body=bytearray()
 for n,(name,w) in enumerate(d.items()):
  put(head,20+8*n,len(body))
  if name==clone:put(head,16+8*n,key)
  body+=struct.pack('<%dI'%len(w),*w)
 put(head,8,len(head)+len(body));put(head,12,len(head)+len(body)+len(names))
 result=bytes(head+body+names+raw[end:])
 assert universal.parse(result)[4]==d
 print('map touch layouts',len(enabled))
 return result
def native():
 b,l=r7b.native()
 # Use space from the retired R5 hour adjustment for the second path.
 cut=l['b']-origin
 assert b[cut:cut+44]==(paths[1]+chr(0)).encode('utf-16le')
 b=bytearray(b[:cut]+b[cut+44:])
 l['b']=56250560-cb
 put(b,l['lit','b']-origin,l['b'])
 l['tap']-=44;l['events']-=44
 put(b,l['events']-origin+100,l['tap'])
 l['mapEvents']=origin+len(b)
 b+=rom[rb+0xbfc070:rb+0xbfc070+84]+b[-56:]
 assert origin+len(b)<=vpage+4096
 return bytes(b),l
def firmware():
 d=r7a.firmware()
 b,l=native()
 assert not any(d[56250560:56250628])
 d[56250560:56250604]=(paths[1]+chr(0)).encode('utf-16le')
 # The SH4 helper supplies the original multiplication constant in r12.
 struct.pack_into('<4HII',d,56250604,0xd301,0x432b,0xdc01,9,l['get'],0x66666667)
 assert list(loads(0x37f6d64))==[58682308]
 put(d,0x37f6d64,56250604-cb)
 assert d[58682308:58682330].hex()=='67dc0ae5cd390a0221422142236300432903236b3c3b'
 struct.pack_into('<11H',d,58682308,0xd367,0x430b,0x6093,0x6903,0x39cd,0x0b0a,0x4b21,0x4b21,0xe50a,9,9)
 # Identical virtual forwarding for both menu components.
 for i in range(0,84,28):
  a,c=[rb+x+i for x in (0xbe18d0,0xc89310)]
  assert d[a:a+16]==d[c:c+16] and d[a+20:a+28]==d[c+20:c+28]
  p,q=[cb+u(d,t+16) for t in (a,c)]
  assert d[p:p+12]==d[q:q+12]==bytes.fromhex('426002933e032b4309001802')
 for p,val,target in [(59777660,0xc89310,'events'),(58445496,0xbe18d0,'events'),(58682840,0xbfc070,'mapEvents')]:
  assert u(d,p)==val and len(list(loads(p)))==1
  put(d,p,l[target])
 put(d,4706636,0xb44+len(b))
 d[page+0xb44:page+0xb44+len(b)]=b
 raw=layout7c()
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
