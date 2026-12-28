"""AVIC-RZ501 R9A. Input must be the verified, unbranded R8 build."""
import engine as e
from sh9 import L,segments,ids,order,mov
import struct,zipfile,zlib,hashlib
from pathlib import Path
C=53416448
VER=0x04011016
VER8=0x04011014
MARK='AVIC-RZ501-R9A-TEST.zip'
EXPECTED='8e3457e036d744a5e586b031f7403661a3204915991ebf024c511e02b40316d9'
def check(ok):
    if not ok:raise ValueError('R9A / AVIC-RZ501: input or ROM verification failed')
def transform(raw):
    old=e.Platform(raw)
    check(old.ver==VER8 and e.digest(raw)==prg8)
    d=bytearray(raw)
    def val(i):return e.word(d,i)
    def put(i,v):e.set32(d,i,v)
    def half(i,*v):struct.pack_into('<%dH'%len(v),d,i,*v)
    def nop(i,end):half(i,*([9]*((end-i)//2)))
    page=old.parts[e.HMI][1][1]
    check(page==84279808 and d[62153216:62156100]==d[page:page+2884])
    # Relocate three intact compressed sections into the redundant copy of
    # the original HMI page. Keep load addresses, sizes and flags identical.
    limit=62153064
    for i,j,sz in [(32590844,62151652,656),(32591716,62152308,280),(32591876,62152588,474)]:
        check(val(i+12)==j+old.base and val(i+8)==sz and val(i+20)&0x2000)
        dest=j+1564
        check(dest+sz<=62156100 and dest%4==0)
        d[dest:dest+sz]=raw[j:j+sz]
        put(i+12,dest+old.base)
    check(not any(x<62156100 and y>62153216 for x,y,_ in old.spans))
    check(val(4706612)==0x8439e4 and val(4706620)==0x843a00)
    for address,data in segments:
        if address==0x855b78:
            check(address+len(data)<=0x855c72)
            pos=page+address-0x855000
        else:
            pos=C+address
            check(pos==62151652 and pos+len(data)<=limit)
            d[pos:limit]=bytes(limit-pos)
            put(4706612,pos+len(data)-53486080)
            put(4706620,(val(4706612)+31)&~31)
            check(val(4706620)+53486080<=limit)
        d[pos:pos+len(data)]=data
    # Preserve the cached zone at +12. Page start at +16.
    check(d[53843814]==16 and d[53843850:53843852]==b'\x09\0')
    d[53843814]=20
    half(53843850,0x1834)
    check(d[page+0xd68]==10)
    d[page+0xd68]=38
    for i in range(11):
        check(val(64802848+28*i)==56250492+4*i-C)
        half(56250494+4*i,0xe500+i)
    put(56250544,L['tapzone'])
    put(64361964,L['activate'])
    # ClockDisp: adjust only its private 36-byte object, before day/time/weekday.
    check(val(57505884)==0x1727d4)
    put(57505884,L['full'])
    # The hour in this object is now local. Remove the second conversion.
    half(57507876,0x5b94,mov(11,4),9,9,9,9,9)
    put(57507912,0)
    # Map receives hours and minutes together in r0/r1.
    put(56250612,L['map'])
    half(58682326,mov(1,10))
    # Audio and menu: keep minute in the register previously holding getter.
    for i,h,m,b,t in [(59777288,12,13,59777432,59777478),(58445136,13,12,58445276,58445322)]:
        check(val(i+12)==0x855b44)
        half(i+4,mov(8,4),mov(1,m),0xa002,mov(0,h))
        put(i+12,L['menu'])
        nop(b,b+12);half(b,mov(m,0))
        nop(t,t+10);half(t,mov(m,0))
    packed=Path(__file__).with_name('pages.lzx').read_bytes()
    t,x,n=old.files[e.LAYOUT]
    check(x+max(n,len(packed))<=page and not any(d[x+n:x+len(packed)]))
    d[x:x+max(n,len(packed))]=packed.ljust(n,b'\0')
    put(t+12,int.from_bytes(packed[:3],'little'))
    put(t+16,len(packed))
    put(12,VER);s=e.checksum(memoryview(d)[512:])
    for off in (8,140):put(off,s)
    put(508,e.checksum(d[:508]))
    after=e.Platform(d)
    check(after.ver==VER and all(after.files[k]==v for k,v in old.files.items() if k!=e.LAYOUT) and len(d)==len(raw))
    for i,j,sz in [(32590844,62151652,656),(32591716,62152308,280),(32591876,62152588,474)]:
        q=val(i+12)-after.base
        check(raw[j:j+sz]==d[q:q+sz])
    return bytes(d)
def _convert(path,out):
    with e.package(path) as (root,platform,names,read):
        check(root=='NAVIVUP/AVICRZ09/' and platform==e.PLT and len(names)==56)
        raw=read(platform)
        rom=e.Platform(raw)
        rec={n:e.crc_record(read(n)) for n in names}
        check({n:e.digest(read(n))for n in names}==stock8)
        updated={e.PLT:transform(raw)}
        for name in ('PS140PLT.VER','PS140APL.VER'):
            v=e.version_table(name,read(name),rom,rec,updated)
            e.set32(v,8,VER)
            if name=='PS140PLT.VER':e.set32(v,32,VER)
            e.set32(v,len(v)-4,zlib.crc32(v[:-4]))
            updated[name]=v
        hashes={}
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=1)as z:
            for n in sorted(names):
                data=updated[n] if n in updated else read(n)
                hashes[n]=e.digest(data)
                info=zipfile.ZipInfo(root+n,(2026,1,1,0,0,0));info.create_system=0
                z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=1)
    with e.package(out) as (root,platform,names,read):
        check(hashes=={n:e.digest(read(n))for n in names})
        check(all(hashes[n]==stock8[n] for n in names if n not in updated))
        rom=e.Platform(read(platform));rec={n:e.crc_record(read(n))for n in names}
        for name in ('PS140PLT.VER','PS140APL.VER'):e.version_table(name,read(name),rom,rec,updated)
    return hashes
stock8={n.split('/',1)[1]:h for h,n in (s.split(None,1) for s in Path(__file__).with_name('501.out').read_text().splitlines())}
prg8=stock8[e.PLT]
def convert(path,out):
    import tempfile, gate
    if not __debug__:raise RuntimeError('Assertions required')
    path,out=Path(path),Path(out)
    report=out.with_suffix('.audit')
    if out.exists() or report.exists():raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        candidate=Path(tmp)/'candidate.zip'
        hashes=_convert(path,candidate)
        gate.verify(path,candidate,Path(tmp)/'audit')
        (Path(tmp)/'audit').rename(report)
        candidate.rename(out)
    return hashes

if __name__=='__main__':
    import sys
    convert(*sys.argv[1:])
