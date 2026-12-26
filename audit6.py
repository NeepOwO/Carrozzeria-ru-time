from build_ru import *
import sys
sys.stdout.reconfigure(encoding='utf-8')
jp=re.compile('[ぁ-ヿ一-鿿ｦ-ﾟ]')
raw=Path('ru/initDB.ice3.dat').read_bytes()
d=entries(raw)
rem={x:s[:-1] for x,s in d.items() if jp.search(s)}
print('remaining',len(rem),list(rem.values())[:18])
print(collections.Counter(n for _,x,n in refs(raw) if x in rem).most_common(10))
def audit(b):
 texts=[s for s in re.split('[\0\uffff]',b[:len(b)//2*2].decode('utf-16le',errors='ignore')) if jp.search(s) and len(s)<80 and all(32<=ord(c)<127 or 0x3000<=ord(c)<=0x9fff or 0xff00<=ord(c)<=0xffef or c=='\n' for c in s)]
 print(len(texts),texts[:22])
 return texts
lyt=Path('analysis/layoutCreators.dat').read_bytes()
audit(lyt[struct.unpack_from('<I',lyt,12)[0]:])
from lab_sh import rom
ss=audit(rom[62157312:68155670])
Path('analysis/jp-hmi.txt').write_text('\n'.join(ss),encoding='utf8')
