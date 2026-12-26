from clock_session_lab import *
from clock_storage import base
import r6_io as nf
from clock_persist import FILES
from clock_imports import names
page=92205568
vpage=0x855000
origin=vpage+0xb44
paths=['\\NAND\\RW\\'+f for f in FILES]
def native():
 w=[];fix=[];labels={};pool={}
 def here():return origin+2*len(w)
 def emit(*values):w.extend(values)
 def mark(k):
  assert k not in labels
  labels[k]=here()
 def ref(op,k):
  fix.append((len(w),k));emit(op)
 def lit(n,x):
  pool[x]=None;ref(0xd000|(n<<8),('lit',x))
 def br(k,delay=9):ref(0xa000,k);emit(delay)
 def call(k,delay=9):ref(0xb000,k);emit(delay)
 def bt(k):ref(0x8900,k)
 def bf(k):ref(0x8b00,k)
 def enter(last,size):
  for i in range(8,last+1):emit(0x2f06|(i<<4))
  emit(0x4f22,0x7f00|(256-size))
 def leave(last,size):
  emit(0x7f00|size,0x4f26)
  for i in range(last,8,-1):emit(0x60f6|(i<<8))
  emit(0x000b,0x68f6)
 # Input R0=JST hour. UTC+7 until the first valid load.
 mark('get')
 enter(9,20)
 emit(0x6803,0xe907)
 lit(2,slot);emit(0x6222,0x2228);bt('apply')
 emit(0x5923,0x2998);bf('apply')
 call('select',0xe400)
 emit(0x6903)
 lit(2,slot);emit(0x6222,0x2228);bt('apply')
 emit(0x5323,0x2338);bt('cache')
 br('apply',0x6933)
 mark('cache');emit(0x1293)
 mark('apply')
 emit(0x6083,0xe317,0x3036);bt('returned')
 emit(0x309c,0x70f7,0x4011);bt('positive')
 br('returned',0x7018)
 mark('positive');emit(0x3036);bf('returned');emit(0x70e8)
 mark('returned');leave(9,20)
 mark('put')
 # R5=zone-7 supplied by click dispatcher. Update UI even if storage is unavailable.
 emit(0x7507)
 lit(2,slot);emit(0x6222,0x2228);bt('putdone')
 emit(0x1253)
 br('select',0x6453)
 mark('putdone');emit(11,9)
 # Select the newest record. Low byte = sequence, high byte = UTC hour.
 mark('select')
 enter(13,36)
 emit(0x6843,0xec01)
 lit(4,'a');call('readslot');emit(0x6903)
 lit(4,'b');call('readslot');emit(0x6a03)
 emit(0x4911);bt('aok');emit(0xec00,0xe900)
 mark('aok');emit(0x4a11);bt('bok');emit(0xec00,0xea00)
 mark('bok');emit(0x2998);bf('hasA')
 emit(0x2aa8);bf('useB')
 lit(11,'a');emit(0xedff);br('save',0xe007)
 mark('hasA');emit(0x2aa8);bt('useA')
 emit(0x6093,0x30a8,0x600c,0x8801);bt('useA')
 emit(0x7001,0x600c,0x8800);bt('useB')
 br('exit',0xe007)
 mark('useB');lit(11,'a');br('current',0x6da3)
 mark('useA');lit(11,'b');emit(0x6d93)
 mark('current');emit(0x60d3,0x4019,0x3080);bt('exit')
 mark('save');emit(0x2888);bt('exit')
 emit(0x6083,0x2cc8);bt('exit')
 emit(0x7d01,0x6ddc,0x6283,0x4218,0x2d2b,0x62d7,0x4228,0x2d2b)
 lit(2,0x41355a52);emit(0x1f24,0x1fd5,0x64b3,0x65f3,0x7510)
 call('io',0xe601)
 emit(0x2008);bt('failed')
 call('readslot',0x64b3)
 emit(0x62dd,0x3020);bf('failed')
 br('exit',0x6083)
 mark('failed');emit(0xe000)
 mark('exit');leave(13,36)
 # 12-byte scratch area. Reject unknown magic, malformed count and I/O errors.
 mark('readslot')
 enter(8,32)
 lit(8,0x41355a52)
 emit(0x1f84,0xe200,0x1f25,0x65f3,0x7510)
 call('io',0xe600)
 emit(0x8802);bt('invalid')
 emit(0x8801);bf('error')
 emit(0x52f4,0x3280);bf('error')
 emit(0x52f5,0x602d,0x6327,0x4329,0x3030);bf('invalid')
 emit(0x6203,0x4219,0x72fe,0xe30a,0x3236);bf('readend')
 mark('invalid');br('readend',0xe000)
 mark('error');emit(0xe0ff)
 mark('readend');leave(8,32)
 if here()%4:emit(9)
 mark('io')
 blob,end=nf.assemble()
 emit(*struct.unpack('<%dH'%(len(blob)//2),blob))
 mark('pool')
 for x in pool:
  mark(('lit',x));emit(0,0)
 for k,path in zip(['a','b'],paths):
  mark(k);s=(path+chr(0)).encode('utf-16le');emit(*struct.unpack('<%dH'%(len(s)//2),s))
 for x in pool:
  i=(labels[('lit',x)]-origin)//2
  v=labels[x] if isinstance(x,str) else x
  w[i:i+2]=[v&65535,v>>16]
 for i,k in fix:
  p=origin+i*2;v=labels[k]
  if w[i]>>12==13:
   delta=v-(p//4*4+4);assert delta%4==0 and 0<=delta<1024
   w[i]|=delta//4
  else:
   length=12 if w[i]>>12 in (10,11) else 8
   dist=(v-p-4)//2;assert -(1<<(length-1))<=dist<(1<<(length-1))
   w[i]|=dist&((1<<length)-1)
 assert labels['io']%4==0 and here()<=vpage+4096
 return struct.pack('<%dH'%len(w),*w),labels
if __name__=='__main__':
 b,l=native();print(len(b),l)

def firmware():
 d=build_lab()
 from r6fit import adapt,layout6,database
 db=database();lt=adapt(layout6())
 for name,payload in [('initDB.dat',db),('layoutCreators.dat',lt)]:
  e,p,_,_=dict(slots(d))[name]
  z=universal.compress(payload)
  pos=92217196 if name=='initDB.dat' else 92998864-((len(z)+3)//4)*4
  if name=='initDB.dat':end_db=pos+len(z)
  else:assert end_db<=pos
  put(d,e+24,pos+base);put(d,e+12,len(payload));put(d,e+16,len(z))
  d[pos:pos+len(z)]=z
  assert universal.unpack(z,16)==payload
  Path('ru/r6',name).write_bytes(payload)
  print(name,pos,len(z))
 b,L=native()
 assert page%4096==512 and not any(rom[page:page+4096])
 _,font,_,length=dict(slots(d))['HiraUDSansPIZhJaKo-W4.ttc']
 assert font+length<=page and page+4096<min(p for _,(_,p,_,_) in slots(d) if p>font)
 entry=4706636
 assert struct.unpack_from('<6I',d,entry)==(0xb44,0x845000,3072,62153216+base,vpage,0x60000020)
 assert u(d,entry+24+4)==0x846000
 d[page:page+0xb44]=rom[62153216:62156100]
 d[page+0xb44:page+0xb44+len(b)]=b
 put(d,entry,0xb44+len(b));put(d,entry+8,4096);put(d,entry+12,page+base)
 # The button dispatcher tail-calls the persistent setter.
 struct.pack_into('<4HI',d,setter,0xd301,0x432b,9,9,L['put'])
 # The two clock renderers call the common load/adjust routine.
 for a,*_ in sites:put(d,a+12,L['get'])
 d[adjust:lit+4]=bytes(lit+4-adjust)
 return d
