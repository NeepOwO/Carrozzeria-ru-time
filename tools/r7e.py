"""R7E keeps map tapping and local hours. Only the SH-4 jump stub changes."""
from r7c import *
import r7c
from sh4_slots import check_slots
helper=56250604

def verify_stub(data):
 p=helper
 check_slots(data[p:p+8],p-cb)
 assert struct.unpack_from('<4H',data,p)==(0xd301,0xdc02,0x432b,9)
 # Independently resolve both MOV.L constants with the aligned PC.
 assert u(data,(p&~3)+4+4*data[p])==native()[1]['get']
 assert u(data,((p+2)&~3)+4+4*data[p+2])==0x66666667
 assert u(data,0x37f6d64)==p-cb

def firmware():
 data=r7c.firmware()
 p=helper
 assert data[p:p+8]==bytes.fromhex('01d32b4301dc0900')
 try:check_slots(data[p:p+8],p-cb)
 except ValueError as exc:
  assert '0x002b3ef0: 432b dc01' in str(exc)
  print('R7C regression detected:',exc)
 else:raise AssertionError('R7C should fail the slot check')
 struct.pack_into('<2H',data,p+2,0xdc02,0x432b)
 verify_stub(data)
 return data
