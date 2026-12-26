from resource_gate import *
from build_ice import slots,prg,zipfile
with zipfile.ZipFile('build/Ice02-RU-Universal-lab.zip') as z:
 d=z.read('NAVIVUP/AVICRZ09/'+prg.as_posix())
 _,p,s,c=dict(slots(d))['initDB.dat']
 db=unpack(d[p:p+c],16)
 try:verify_db(db,readarc(z.read('NAVIVUP/AVICRZ09/'+art.as_posix())))
 except ValueError as ex:print('Expected rejection',str(ex)[:155])
 else:raise ValueError('missed known bug')
try:verify_art(Path('ice02/NAVIVUP/AVICRZ09')/art)
except AssertionError as ex:print('rejected changed alpha:',ex)
else:raise ValueError('missed changed alpha')
with zipfile.ZipFile('build/Ice02-RU-R2.zip') as z:
 assert z.read('NAVIVUP/AVICRZ09/'+art.as_posix())==Path('ru/ice3/image.iarc').read_bytes()
