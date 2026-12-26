"""Prepare the local R4 and R6 inputs for R7C without writing to USB."""
from restore import restore,root
import argparse,zipfile
from build_ice import slots,prg,unpack
def main():
 a=argparse.ArgumentParser()
 a.add_argument('--source',type=type(root),default=root/'original')
 args=a.parse_args()
 r4='AVIC-RZ501-Pioneer-RU-R4'
 r6='AVIC-RZ501-Pioneer-RU-R6-ZONES-TEST'
 restore(args.source,[r4,r6],False)
 with zipfile.ZipFile(root/'build'/(r6+'.zip')) as z:
  rom=z.read('NAVIVUP/AVICRZ09/'+prg.as_posix())
 for n in ('initDB.dat','layoutCreators.dat'):
  _,p,r,c=dict(slots(rom))[n]
  buf=unpack(rom[p:p+c],16)
  dest=root/'ru'/'r6'/n
  if len(buf)!=r or (dest.exists() and dest.read_bytes()!=buf):raise ValueError(n)
  if not dest.exists():dest.write_bytes(buf)
if __name__=='__main__':main()
