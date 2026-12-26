from pathlib import Path
import struct,hashlib,json
a=Path('original/NAVIVUP/AVICRZ09/APL/Resource/Mame/image.iarc').read_bytes()
_,_,_,_,_,table,span,names,_,data,_=struct.unpack_from('<11I',a)
buf=bytearray(a[:data]);gallery=[]
for i,row in enumerate(Path('analysis/images.tsv').read_text(encoding='utf-8-sig').splitlines()):
 num,p,size=row.split('\t')
 flag,no,offset,sz=struct.unpack_from('<4I',a,table+i*16)
 assert int(num)==i and sz==int(size) and data+offset==len(buf)
 b=Path(p).read_bytes()
 assert len(b)==sz
 buf+=b
 buf+=a[len(buf):(len(buf)+3)//4*4]
 w,h=struct.unpack_from('<HH',b,6) if b[:3]==b'GIF' else struct.unpack_from('<ii',b,18)
 if (w>=790 and h>=370) or (w in (112,154,266,170,103) and 45<h<95 and 'mn' in p):gallery.append((w,h,Path(p).as_posix()))
assert i+1==span//16 and buf==a
print(len(gallery),len(buf),hashlib.sha256(buf).hexdigest())
Path('analysis/assets.js').write_text('const assets='+json.dumps(sorted(gallery,reverse=True))+';',encoding='utf8')
