"""Regression controls against a missing page and a stale city caption."""
import sys, zipfile
from unittest.mock import patch
import engine as e, test_rom, ui_zip
if not __debug__:raise SystemExit('Run without -O')
def rom(path):
    with zipfile.ZipFile(path) as z:
        return z.read('NAVIVUP/AVICRZ09/'+e.PLT)
def verify(ref,path):
    test_rom.rom=rom(ref)
    candidate=rom(path)
    _,i,n=e.Platform(candidate).files[e.LAYOUT]
    raw=ui_zip.unpack(candidate[i:i+n],16)
    for before,after in [(b'TZPage4',b'XXPage4'),('UTC+7 Novosib'.encode('utf-16le'),'UTC+9 Novosib'.encode('utf-16le'))]:
        assert raw.count(before)==1
        with patch.object(ui_zip,'unpack',return_value=raw.replace(before,after)):
            try:test_rom.verify(candidate)
            except (AssertionError,KeyError):print('Rejected',before)
            else:raise RuntimeError('Invalid layout accepted')

    # A correct archive with a single bad event pointer must be rejected.
    for label,source,target in [('parent routes',64807344,64807260),
                                ('video OFF wired to ON',62152524+15*28+16,62152524+16*28+16)]:
        altered=bytearray(candidate)
        altered[target:target+4]=altered[source:source+4]
        checksum=e.checksum(memoryview(altered)[512:])
        for off in (8,140):e.set32(altered,off,checksum)
        e.set32(altered,508,e.checksum(altered[:508]))
        e.Platform(altered)
        with patch.object(ui_zip,'unpack',return_value=raw):
            try:test_rom.verify(bytes(altered))
            except (AssertionError,KeyError):print('Rejected',label)
            else:raise RuntimeError('Invalid event accepted')

if __name__=='__main__':verify(*sys.argv[1:])
