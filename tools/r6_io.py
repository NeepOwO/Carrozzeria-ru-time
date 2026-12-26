"""Position-independent SH4 lab fragment. No writes to ROM or device.
r4=UTF16 path, r5=8-byte buffer, r6=0 read/1 write. r0=1 success, 2 absent on read, 0 failure.
"""
from clock_imports import *
calls=dict(error=0xe10c68,ctor=0xe10c78,open=0xe10bb4,read=0xe10c5c,write=0xe10c74,flush=0xe10c04,close=0xe10ba8,dtor=0xe10c7c)
assert all('@NFile@@' in names[x] or 'NFile@@' in names[x] for x in calls.values())
def assemble():
 w=[];labels={};fix=[]
 def emit(*values):w.extend(values)
 def label(n):labels[n]=len(w)*2
 def link(op,n):fix.append((len(w),n));emit(op)
 def call(n):
  link(0xd300,n)
  emit(0x6332,0x430b,0x6483)
 def fail(n):emit(0x2008);link(0x8900,n)
 emit(0x2f86,0x2f96,0x2fa6,0x2fb6,0x2fc6,0x4f22,0x7fa0)
 emit(0x68f3,0x7810,0x6c43,0x6953,0x6a63,0xeb00)
 call('ctor')
 emit(0x65c3,0x2aa8)
 link(0x8900,'reading')
 emit(0xe677)
 link(0xa000,'mode');emit(9)
 label('reading');emit(0xe672)
 label('mode');emit(0x6263,0x66f3,0x7650,0x2622)
 call('open')
 emit(0x2008);link(0x8b00,'opened')
 emit(0x2aa8);link(0x8b00,'end')
 call('error')
 emit(0x8802);link(0x8b00,'end');emit(0xeb02)
 link(0xa000,'end');emit(9)
 label('opened')
 emit(0x6593,0xe608,0xe701,0x2aa8);link(0x8900,'input')
 call('write');fail('finish')
 call('flush')
 link(0xa000,'finish');emit(0x6b03)
 label('input');emit(0xe609,0x67f3,0x7754,0xe200,0x2722)
 call('read');fail('finish')
 emit(0x63f3,0x7354,0x6332,0xe208,0x3326);link(0x8900,'finish')
 emit(0xeb01)
 label('finish');call('close');emit(0x2b09)
 label('end');call('dtor')
 emit(0x60b3,0x7f60,0x4f26,0x6cf6,0x6bf6,0x6af6,0x69f6,0x000b,0x68f6)
 if len(w)%2:emit(9)
 end=len(w)*2
 for n,x in calls.items():
  label(n);emit(x&65535,x>>16)
 for i,n in fix:
  if w[i]>>12==13:
   delta=labels[n]-4-(i*2//4)*4
   assert delta%4==0
   value=delta//4
  else:value=(labels[n]-4-i*2)//2
  assert 0<=value<128
  w[i]|=value
 return struct.pack('<%dH'%len(w),*w),end
