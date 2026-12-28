"""Regression controls against a missing page and a stale city caption."""
import sys, zipfile
from unittest.mock import patch
import engine as e, test_rom, ui_zip
if not __debug__:raise SystemExit('Run without -O')
def rom(path):
    with zipfile.ZipFile(path) as z:
        return z.read('NAVIVUP/AVICRZ09/'+e.PLT)
test_rom.rom=rom(sys.argv[1])
candidate=rom(sys.argv[2])
_,i,n=e.Platform(candidate).files[e.LAYOUT]
raw=ui_zip.unpack(candidate[i:i+n],16)
for before,after in [(b'TZPage4',b'XXPage4'),('UTC+7 Novosib'.encode('utf-16le'),'UTC+9 Novosib'.encode('utf-16le'))]:
    assert raw.count(before)==1
    with patch.object(ui_zip,'unpack',return_value=raw.replace(before,after)):
        try:test_rom.verify(candidate)
        except (AssertionError,KeyError):print('Rejected',before)
        else:raise RuntimeError('Invalid layout accepted')
