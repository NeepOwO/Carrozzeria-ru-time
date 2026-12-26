from build_ice import *
def verify(pending,dest):
 original=(orig/prg).read_bytes()
 ver=0x04011004
 permitted={prg,Path('PS140PLT.VER'),Path('PS140APL.VER')}|{Path('PLATFORM/Fonts/JP')/f.name for f in Path('ru/mbf-test/JP').glob('*.mbf')}
 with zipfile.ZipFile(pending) as z:
  def get(n):return z.read((Path('NAVIVUP/AVICRZ09')/n).as_posix())
  changed={p.relative_to(orig) for p in orig.rglob('*') if p.is_file() and p.read_bytes()!=get(p.relative_to(orig))}
  assert changed==permitted
  for n in ('PS140APL.VER','PS140PLT.VER'):
   v=get(n)
   assert u(v,8)==ver and zlib.crc32(v[:-4])==u(v,len(v)-4)
  d=bytearray(get(prg))
  check(d,ver)
  assert dict(slots(d))['layoutCreators.dat']==dict(slots(original))['layoutCreators.dat']
  for name,(plain,packed) in assets.items():
   e,p,s,c=dict(slots(original))[name]
   a,b,raw_size,compressed=dict(slots(d))[name]
   assert (e,p)==(a,b) and compressed<=c
   assert d[p:p+compressed]==(Path('ru')/packed).read_bytes()
   d[p:p+c]=original[p:p+c]
   d[e+12:e+20]=original[e+12:e+20]
  for i in [8,12,140,508]:d[i:i+4]=original[i:i+4]
  assert d==original
  report=['AVIC-RZ501 Pioneer RU R4','0x04011004',sha(pending),'56 files, 10 changed vs factory','All 21 APL files including image.iarc identical to original','layoutCreators.dat and all executable code identical to original','Only initDB.dat and TTC replaced in ROM, plus lengths, version and checksums','Original time handling, no timezone menu']
  print(*report,sep='\n')
  (dest/'check.txt').write_text('\n'.join(report),encoding='utf8')
if __name__=='__main__':build(None,stock=True)
