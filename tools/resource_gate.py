from pathlib import Path
import struct,hashlib,subprocess,sys,json,collections
from unpack import unpack
if not __debug__:raise RuntimeError('No optimized execution')
art=Path('APL/Resource/Mame/image.iarc')
original_dir=Path('original/NAVIVUP/AVICRZ09')
def readarc(a):
 t,c,n,ns,b,sz=struct.unpack_from('<6I',a,20)
 assert b+sz==len(a) and c==5768*16
 out={}
 for i in range(t,t+c,16):
  f,k,p,s=struct.unpack_from('<4I',a,i)
  nm=a[n+k:n+k+300].decode('utf-16le','replace').split(chr(0))[0].replace(chr(92),'/')
  assert nm not in out and b+p+s<=len(a)
  out[nm]=(b+p,s)
 return out
def txt(d,offset):
 p=struct.unpack_from('<I',d,8)[0]+offset*4
 assert p<len(d)
 return d[p:p+256].decode('utf-16le','replace').split(chr(0))[0]
def verify_db(db,files,report=None):
 src=Path('analysis/initDB.dat').read_bytes()
 assert db[1272:1296]==src[1272:1296] and db[:12]==src[:12]
 remaps={'n/P32_bmp/P32_MN_1011.bmp':'mn/P32_bmp/P32_MN_1011.bmp','mn/P08_gif/Common/P08_MN_4021__8x1.gif':'mn/P08_gif/P08_MN_4021__8x1.gif'}
 errors=[];paths=set();rows=[];counts=collections.Counter()
 for kind,lo,count,w in [('Alignment',1296,14720,2),('ImageID',30760,16422,4),('keyTable',1389820,184,2)]:
  for i in range(count):
   p=lo+i*w if kind!='keyTable' else lo+(i//2)*8+4+i%2*2
   x,y=[int.from_bytes(b[p:p+w],'little') for b in [src,db]]
   if not x and not y:continue
   a=txt(src,x);b=txt(db,y)
   if remaps.get(a,a)!=b or (kind=='Alignment' and b not in files) or (a in files and b not in files):errors.append((kind,i,a,b))
   counts[kind]+=1
   if kind=='Alignment':paths.add(b)
   if report:rows.append(f'{kind};{i};{x};{y};{a};{b}')
 if errors:raise ValueError(f'{len(errors)} mismatched references; examples {errors[:2]}')
 assert counts['Alignment']==6509 and len(paths)==1250
 if report:Path(report).write_text('Table;Index;Old;New;Original;Result\n'+'\n'.join(rows),encoding='utf-8-sig')
 print('DB OK',counts,len(paths))
def icon_check(nm,x,y,o):
 allowed={'mn/P32_bmp/P32_MN_%04d.bmp'%i for i in [*range(521,530),570,571,572,*range(811,826,2),*range(1001,1018,2)]}
 allowed.update(['av/P32_bmp/P32_AV_0011.bmp','av/P32_bmp/P32_AV_0038.bmp'])
 assert nm in allowed,nm
 old,new=x[o+3::4],y[o+3::4]
 assert set(new)<=set(old) and 255 in new and 0 in new,nm
 w,h=struct.unpack_from('<ii',x,18)
 assert 0.015<sum(i>0 for i in new)/(w*h)<0.85,nm
 assert not any(new[:w]+new[-w:]),nm
 assert not any(new[::w]+new[w-1::w]),nm
def verify_art(path):
 a=(original_dir/art).read_bytes();b=path.read_bytes()
 files=readarc(a);assert files==readarc(b)
 off=struct.unpack_from('<I',a,36)[0]
 assert a[:off]==b[:off] and len(a)==len(b)
 stats=collections.Counter()
 for nm,(p,s) in files.items():
  x,y=a[p:p+s],b[p:p+s]
  if x==y:continue
  if x[:3]==b'GIF':stats['gif']+=1;continue
  o=struct.unpack_from('<I',x,10)[0]
  assert x[:o]==y[:o] and x[:2]==b'BM',nm
  bits=x[28]
  if bits==32:
   if x[o+3::4]!=y[o+3::4]:
    icon_check(nm,x,y,o)
    stats['icons']+=1
  elif bits==16:assert x[o+1::2].translate(HIGH)==y[o+1::2].translate(HIGH),nm
  else:assert bits==24,nm
  stats[bits]+=1
 subprocess.run(['node','ice02/check_gifs.cjs',str(original_dir/art),str(path)],check=True)
 if stats['icons']:
  assert stats['icons']==31
  subprocess.run(['node','ice02/check_edges.cjs',str(path)],check=True)
 print('BMP/GIF OK',stats)
 return files
HIGH=bytes(i&128 for i in range(256))
def validate(out,report=None):
 from build_ice import slots,prg
 d=(out/prg).read_bytes()
 _,p,s,c=dict(slots(d))['initDB.dat']
 db=unpack(d[p:p+c],16)
 assert len(db)==s
 files=readarc((out/art).read_bytes())
 verify_db(db,files,report)
 verify_art(out/art)


