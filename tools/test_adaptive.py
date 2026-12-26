"""Offline-only checks. The artificial input is never saved as an installable archive."""
from pathlib import Path
import tempfile,shutil,sys,struct,zlib,zipfile,json,importlib.util

def exercise(tool,folder):
    loader=importlib.util.spec_from_file_location('updater',tool)
    m=importlib.util.module_from_spec(loader)
    loader.loader.exec_module(m)
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        src=base/'NAVIVUP'/'TEST'
        shutil.copytree(folder/'AVICRZ09',src)
        path=src/m.PLT
        original=path.read_bytes()
        rom=m.Platform(original)
        h=rom.end
        row,p,n,_=rom.parts[m.HMI][1]
        new=bytearray(original[:h]+bytes(4096)+original[h:])
        # Move one section to an inserted physical page. Change header, length and directory.
        dest=h+((-(h+rom.base))%512)
        new[dest:dest+n]=original[p:p+n]
        m.set32(new,row+12,rom.base+dest)
        for i in [4,136,580,584,h+4096+12]:
            m.set32(new,i,m.word(new,i)+4096)
        def save(version):
            m.set32(new,12,version)
            check=m.checksum(memoryview(new)[512:])
            for off in (8,140):
                m.set32(new,off,check)
            m.set32(new,508,m.checksum(new[:508]))
            path.write_bytes(new)
            for key in ('PS140PLT.VER','PS140APL.VER'):
                data=bytearray((folder/'AVICRZ09'/key).read_bytes())
                m.set32(data,8,version)
                if key=='PS140PLT.VER':
                    i=data.index(m.crc_record(original))
                    data[i:i+8]=m.crc_record(new)
                    struct.pack_into('<III',data,24,len(new)-512,check,version)
                m.set32(data,len(data)-4,zlib.crc32(data[:-4]))
                (src/key).write_bytes(data)
        save(rom.ver+0x1000)
        out=base/'trial.zip'
        print(m.variant(base,out))
        with zipfile.ZipFile(out) as z:
            built=m.Platform(z.read('NAVIVUP/TEST/'+m.PLT))
            assert built.ver==rom.ver+0x1001
            changed=[f for f in src.rglob('*') if f.is_file() and f.read_bytes()!=z.read(f.relative_to(base).as_posix())]
            assert len(changed)==10 and all(f.suffix.lower() in ('.mbf','.ver','.prg') for f in changed)
        new[rom.parts[m.HMI][0][1]+120]^=1
        save(rom.ver+0x1000)
        report=json.loads(m.variant(base,report=True))
        assert 'blocked' in report and not report['matches']
        new[8]^=1
        try:m.Platform(new)
        except ValueError:pass
        else:raise AssertionError('Invalid checksum accepted')
        print('Relocated section, changed version, rejection of foreign code and broken CRC OK')

if __name__=='__main__':
    exercise(*map(Path,sys.argv[1:]))
