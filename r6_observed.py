from r6test import *
if __name__=='__main__':
 with zipfile.ZipFile('build/AVIC-RZ501-Pioneer-RU-R6-ZONES-TEST.zip') as archive:
  verify(archive.read((Path('NAVIVUP/AVICRZ09')/prg).as_posix()))
