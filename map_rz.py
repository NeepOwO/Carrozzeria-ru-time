from clock_lib import *
import re
def modules():
 for j in range(u(rom,h+16)):
  e=h+84+32*j;n=u(rom,e+16)-base
  yield rom[n:rom.index(bytes(1),n)].decode()
if __name__=='__main__':
 print([s for s in modules()if re.search('map|navi|geo|route|road|poi|tile|search|rout|gps|addr|ndb|draw',s,re.I)])
 print(list(sections('Navi.exe')))
 found=set()
 for pat,enc in [(rb'(?:[ -~]\x00){5,}','utf-16le'),(rb'[ -~]{6,}','ascii')]:
  for m in re.finditer(pat,rom):
   t=m.group().decode(enc)
   if len(t)<160 and (re.search(r'\\(map|navi|route|road|poi|geo|rdata|ndb|address|atlas)|L-format|MAPDATA|NAVI\.DAT|map\.dat',t,re.I) or re.match(r'^\\NAND',t,re.I)):found.add(t)
 Path('analysis/map-paths.txt').write_text('\n'.join(sorted(found)),encoding='utf8')
 print(len(found),sorted(found)[:30])
