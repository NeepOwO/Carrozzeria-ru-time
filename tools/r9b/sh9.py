from calendar_lab import OFFSETS,caption
import struct
# Zone IDs 2..12 are identical to the previous on-disk format.
ids={i*60:i for i in range(2,13)}
for x in OFFSETS:
 if x not in ids:ids[x]=len(ids)+2
assert sorted(ids.values())==list(range(2,41))
order=[ids[x] for x in OFFSETS]+[0]
byid=[0]*41
for x,i in ids.items():byid[i]=x//15
L={}
fix=[];chunks=[];pools={};segments=[];buf=bytearray()
def mark(k):
 assert k not in L
 L[k]=pc()
def pc():return start+len(buf)
def seg(addr):
 global start,buf
 start=addr;buf=bytearray();segments.append((start,buf))
def w(*a):buf.extend(struct.pack('<%dH'%len(a),*a))
def pad():
 if pc()%4:w(9)
def mov(a,b):return 0x6003+b*256+a*16
def imm(n,v):return 0xe000+n*256+(v&255)
def add(n,v):return 0x7000+n*256+(v&255)
def ref(op,k):fix.append((buf,len(buf),pc(),op,k));w(op)
def lit(n,v):
 key=('lit',start,v);pools[key]=v;ref(0xd000+n*256,key)
def pool():
 pad()
 for key,v in list(pools.items()):
  mark(key);fix.append((buf,len(buf),pc(),0,v));w(0,0)
 pools.clear()
def go(k,delay=9):ref(0xa000,k);w(delay)
def call(k,delay=9):ref(0xb000,k);w(delay)
def bt(k):ref(0x8900,k)
def bf(k):ref(0x8b00,k)
def external(v,delay=9,ind=False):
 lit(3,v)
 if ind:w(0x6332)
 w(0x430b,delay)
def enter(n,sz):
 for j in range(8,n+1):w(0x2f06+j*16)
 w(0x4f22,add(15,-sz))
def leave(n,sz):
 w(add(15,sz),0x4f26)
 for j in range(n,8,-1):w(0x60f6+j*256)
 w(11,0x68f6)
def assemble():
 for b,i,p,op,k in fix:
  t=k if type(k)==int else L[k]
  if not op:struct.pack_into('<I',b,i,t);continue
  if op>>12==13:
   delta=t-(p//4*4+4)
   assert not delta%4 and 0<=delta<1024,(p,k,t)
   val=delta//4
  else:
   length=12 if op>>12 in (10,11) else 8
   val=(t-p-4)//2
   assert -(1<<(length-1))<=val<1<<(length-1),(p,k,t)
   val&=(1<<length)-1
  struct.pack_into('<H',b,i,op|val)
slot=0xe51c58
get=0x855b44
select=0x855c72
# Replace old hour-only calculation. The preceding cache loader returns the selected ID.
seg(0x855b78)
mark('cached');w(mov(9,0));leave(9,20)
mark('menu')
enter(8,16);w(mov(0,8));lit(5,0x9463a8)
external(0xe10074,imm(6,0),True)
w(mov(0,1),mov(8,0));lit(3,'clock')
w(add(15,16),0x4f26,0x68f6,0x432b,imm(2,0))
mark('map');w(mov(10,1),imm(2,0));lit(3,'clock');w(0x432b,mov(9,0))
mark('full')
enter(9,16);w(mov(5,8));external(0x1727d4)
w(mov(0,9),0x620c,0x2228);bt('fullend')
w(0x2888);bt('fullend')
w(0x5084,0x5185);external('clock',mov(8,2))
mark('fullend');w(mov(9,0));leave(9,16)
mark('shortEnd');pool()
# Dynamic page numbers are stored as wide strings.
mark('pageNames')
for i in range(1,6):buf.extend((f'{i}/5'+chr(0)).encode('utf-16le'))
mark('arrows')
buf.extend(('<  '+chr(0)+'  >'+chr(0)).encode('utf-16le'))
mark('quarters');buf.extend(bytes(x&255 for x in byid));buf.extend(bytes(-len(buf)%4))
assert pc()<=select,(hex(pc()),hex(select))
seg(0x8549e4)
mark('clock')
# Inputs: r0=stock hour, r1=stock minutes, r2=optional ClockDisp object.
enter(13,64)
w(mov(0,8),mov(1,9),mov(2,10))
external(get);w(mov(0,12),imm(3,40),0x3c36);bt('fail')
lit(3,'quarters');w(0x33cc,0x6c30,imm(3,15),0x0c37,0x0c1a)
lit(3,0xe108d8);w(0x6332);lit(2,0x417f80dc);w(0x3320);bf('fail')
external(0xe1093c,9,True);w(mov(0,11),0x2bb8);bt('fail')
w(mov(15,5),add(5,16));external(0x417f7f2c,mov(11,4));w(0x2008);bf('fail')
# SYSTEMTIME input range. Hour zero is valid.
w(0x52f4,0x632d);lit(1,2000);w(0x3318,imm(1,99),0x3316);bt('fail')
w(0x4229,add(2,-1),imm(3,11),0x3236);bt('fail')
w(0x52f5,0x4229,add(2,-1),imm(3,30),0x3236);bt('fail')
w(0x52f6,0x632d,imm(1,23),0x3316);bt('fail')
w(0x4229,imm(3,59),0x3236);bt('fail')
w(mov(15,5),add(5,40),mov(15,6),add(6,16),mov(11,4))
external(0x417fa11c,mov(12,7))
w(0x52fc,0x632d,imm(1,23),0x3316);bt('fail')
w(0x4229,imm(1,59),0x3216);bt('fail')
w(mov(3,8),mov(2,9),0x2aa8);bt('return')
w(0x52fa,0x632d,0x1a31,0x4229,0x1a22,0x52fb,0x4229,0x1a23,0x1a84,0x1a95)
go('return')
mark('fail')
# If UTC is unavailable leave the factory value intact for every display.
mark('return');w(mov(8,0),mov(9,1));leave(13,64)
# The parent selects the mode before invoking the factory transition.
table=0x854d4c
storage=64802720-53416448
mark('openTZ');go('open',imm(2,1))
mark('openVideo');w(imm(2,0))
mark('open');lit(3,slot);w(0x6332,0x2338);bt('ignore')
w(0x1325);lit(3,56255448-53416448);w(0x432b,9)
mark('ignore');w(11,9)
# Ignore stale events when a hidden control still receives input.
for ident,target in [('on',56250256),('off',56250268)]:
 mark(ident);lit(3,slot);w(0x6332,0x2338);bt('ignore')
 w(0x5335,0x2338);bf('ignore')
 lit(3,target-53416448);w(0x432b,9)
mark('activate')
enter(12,16);w(mov(4,8));lit(3,slot);w(0x6332,0x2338);bt('finish')
w(0x5935,mov(9,10));lit(11,storage+120);w(imm(12,2))
mark('switch');w(mov(11,4));external(0xe10030,mov(8,5),True)
w(0x2008);bt('finish')
w(mov(0,4));external(0xe10098,mov(10,5),True)
w(imm(2,1),0x32a8,mov(2,10),add(11,16),add(12,-1),0x2cc8);bf('switch')
w(0x2998);bt('status')
call('locateStart',mov(8,4))
go('finish')
mark('status');external(0x718638,imm(4,0));external(0x1b2c20)
w(mov(0,9),imm(10,0));lit(11,table+15*28+4)
mark('refresh');w(0x66b2,0x39a0,0x0729);lit(5,0xac4250)
external(0xe1004c,mov(8,4),True)
w(0x64b2);external(0xe10030,mov(8,5),True);w(0x2008);bt('skip')
lit(5,0xaa396c);external(0xe10038,mov(0,4),True)
mark('skip');w(add(11,28),add(10,1),mov(10,0),0x8802);bf('refresh')
mark('finish');leave(12,16)
mark('locateStart');w(imm(5,10))
mark('tapzone')
enter(14,48)
w(mov(4,8),mov(5,9))
lit(3,slot);w(0x6a32,0x2aa8);bt('done')
w(0x52a5,0x2228);bt('done')
external(get);w(mov(0,11),0x5ca4,0x6093,0x880a);bt('locate')
w(0x8808);bt('prev')
w(0x8809);bt('next')
lit(3,'order');w(0x33cc,0x339c,0x6430,0x2448);bt('paint')
w(0x1a43,mov(4,11));external(select);go('paint')
mark('prev');w(add(12,-8),0x4c11);bt('paint')
go('paint',imm(12,32))
mark('next');w(add(12,8),imm(3,32),0x3c36);bf('paint')
go('paint',imm(12,0))
mark('locate');lit(3,'order');w(imm(12,0))
mark('find');w(0x6234,0x32b0);bt('found')
w(add(12,1),imm(2,38),0x3c26);bf('find')
w(imm(12,16))
mark('found');w(imm(2,-8),0x2c29)
mark('paint')
# Resolve all page groups before changing visibility.
w(imm(9,0));lit(13,'groups')
mark('findpage')
w(mov(13,4));external(0xe10030,mov(8,5),True)
w(0x2008);bt('done')
w(mov(15,2),add(2,16),0x329c,0x2202,add(13,16),add(9,4),mov(9,0),0x8814);bf('findpage')
w(imm(9,0),mov(15,13),add(13,16))
mark('visibility')
w(0x64d6,0x39c0,0x0529);external(0xe10098,9,True)
w(add(9,8),mov(9,0),0x8828);bf('visibility')
w(0x1ac4,imm(9,0))
lit(13,table+116)
mark('row');w(imm(14,0),imm(2,7),0x3926);bt('show')
w(mov(9,2),0x32cc)
lit(3,'order');w(0x332c,0x6e30)
mark('show')
w(0x66d2);lit(5,0xac4250);w(0x3eb0,0x0729);external(0xe1004c,mov(8,4),True)
w(0x64d2);external(0xe10030,mov(8,5),True);w(0x2008);bt('advance')
lit(5,0xaa396c);external(0xe10038,mov(0,4),True)
mark('advance');w(add(13,28),add(9,1),mov(9,0),0x880b);bf('row')
mark('done');leave(14,48)
mark('end');pool()
assert pc()<=table,(hex(pc()),hex(table))
seg(storage);mark('order');buf.extend(bytes(order))
mark('groups')
for j in range(5):buf.extend(('TZPage'+str(j)+chr(0)).encode('utf-16le'))
for name in ['TZMain','VidMain']:buf.extend((name+chr(0)).encode('utf-16le').ljust(16,bytes(1)))
mark('labels')
cities='Baker PagoPago Hawaii Marques Alaska LA Denver Chicago NewYork Caracas StJohns Rio Noronha Azores London Paris Kalin. Moscow Tehran Samara Kabul Eburg Delhi Nepal Omsk Yangon Novosib Irkutsk Eucla Yakutsk Adel. Vladiv. L.Howe Magadan Kamchat. Chath. Tonga Chath. Kiritim.'.split()
assert len(cities)==39
labels=[]
for i in range(40):
 if i<39:
  v=OFFSETS[i]
  hour,minute=divmod(abs(v),60)
  text='UTC'+('+' if v>=0 else '-')+str(hour)+(':%02d'%minute if minute else '')+' '+cities[i]
  text=text[:15]
 else:text='--'
 labels.append(text)

assemble()
if __name__=='__main__':print([(hex(p),len(v),hex(p+len(v))) for p,v in segments],{k:hex(v) for k,v in L.items() if isinstance(k,str)})
