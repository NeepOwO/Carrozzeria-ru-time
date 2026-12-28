import struct, sys, zipfile, base64, hashlib, zlib, json, tempfile, shutil
from pathlib import Path
def digest(data):
    return hashlib.sha256(data).hexdigest()
import re
from contextlib import contextmanager

FONT = 'HiraUDSansPIZhJaKo-W4.ttc'
DB = 'initDB.dat'
LAYOUT = 'layoutCreators.dat'
HMI = 'hmimanager.exe'
NP = 'npcommonlib.dll'
ART = 'APL/Resource/Mame/image.iarc'
PLT = 'PLATFORM/PS140PLT.PRG'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def word(data, p):
    require(0 <= p <= len(data)-4, 'Выход за границу таблицы')
    return struct.unpack_from('<I', data, p)[0]


def set32(data, p, value):
    struct.pack_into('<I', data, p, value)


def checksum(data):
    require(sys.byteorder == 'little' and len(data)%4 == 0, 'Формат PRG')
    return sum(memoryview(data).cast('I')) & 0xffffffff


class Platform:
    def __init__(self, data):
        self.data = data
        self.ver = word(data, 12)
        require(word(data, 0) == word(data, 128) == 0xa55a5aa5 and
                word(data, 4) == word(data, 136) == len(data)-512 and
                word(data, 508) == checksum(data[:508]) and
                word(data, 8) == word(data, 140) == checksum(memoryview(data)[512:]),
                'Неверная контрольная сумма или формат PRG')
        h = self.end = 512 + word(data, 584)
        base = self.base = word(data, h+8)-512
        modules, resources = word(data, h+16), word(data, h+48)
        require(word(data, 580) == h+base and h+84+32*modules+28*resources <= len(data)
                and modules < 5000 and resources < 10000, 'Таблица ROM')
        self.parts, self.files, self.spans = {}, {}, []

        def name(offset):
            p = word(data, offset)-base
            require(512 <= p < len(data), 'Адрес имени')
            return data[p:data.index(b'\0', p, p+512)].decode('ascii')

        for j in range(modules):
            row = h+84+32*j
            lib = name(row+16).lower()
            table = word(data, row+24)-base
            count = word(data, word(data, row+20)-base) & 65535
            require(0 < count < 256 and 512 <= table <= len(data)-24*count, 'Секции '+lib)
            items = []
            for i in range(count):
                pos = table+24*i
                size, rva, stored, addr, va, flags = struct.unpack_from('<6I', data, pos)
                p = addr-base
                if stored:
                    self.spans.append((p, p+min(stored,size), lib))
                if lib in (HMI, NP):
                    require(not stored or 512 <= p <= h-stored, lib)
                    items.append((pos, p, stored, [size, rva, stored, va, flags,
                                                  digest(data[p:p+stored])]))
            if items:
                require(lib not in self.parts, 'Дубликат '+lib)
                self.parts[lib] = items
        for j in range(resources):
            row = h+84+32*modules+28*j
            key = name(row+20)
            p, n = word(data,row+24)-base, word(data,row+16)
            require(key not in self.files and 512 <= p <= h-n, 'Ресурс '+key)
            self.files[key] = (row, p, n)
            self.spans.append((p, p+n, key))

    def signature(self):
        result = {k: [r[3] for r in self.parts.get(k, [])] for k in (HMI, NP)}
        for key in (DB, LAYOUT, FONT,'tahoma.ttf','segoeui.ttf'):
            if key in self.files:
                row, p, n = self.files[key]
                result[key] = [word(self.data,row+12), n, digest(self.data[p:p+n])]
        return result

    def placement(self):
        _, font, n = self.files[FONT]
        _, db, dn = self.files[DB]
        _, layout, ln = self.files[LAYOUT]
        require(layout == db+((dn+3)&~3), 'Размещение initDB и layoutCreators')
        zones = [(font,font+n,FONT),(db,layout+ln,DB)]
        for name in ('tahoma.ttf','segoeui.ttf'):
            _,p,n=self.files[name]
            zones.append((p,p+n,name))
        for i in (0,2):
            _, p, size, _ = self.parts[HMI][i]
            zones.append((p,p+min(size,self.parts[HMI][i][3][0]),HMI))
        for lo,hi,owner in zones:
            for x,y,key in self.spans:
                if x < hi and lo < y:
                    require((key == owner and x == lo) or
                            (owner == DB and key == LAYOUT and x == layout), 'Перекрытие '+key)
        return font, db, layout+ln


def crc_record(data):
    return struct.pack('<II',len(data),zlib.crc32(data))


@contextmanager
def package(source,report=False):
    archive = None
    try:
        if source.is_file():
            archive = zipfile.ZipFile(source)
            entries = [(i.filename,i.file_size) for i in archive.infolist()
                       if not i.is_dir() and i.filename.lower().startswith('navivup/')]
            read = archive.read
        else:
            folder = (source/'NAVIVUP' if (source/'NAVIVUP').is_dir() else source).resolve()
            entries = []
            for p in folder.rglob('*'):
                if p.is_file():
                    require(p.resolve().is_relative_to(folder),'Внешняя ссылка')
                    entries.append(('NAVIVUP/'+p.relative_to(folder).as_posix(),p.stat().st_size))
            def read(n):
                return (folder/n[8:]).read_bytes()
        require(entries and len({n.casefold() for n,_ in entries})==len(entries)
                and sum(s for _,s in entries)<2**31 and max(s for _,s in entries)<512*1024**2,
                'Пустой, повторяющийся или слишком большой набор файлов')
        roots = {n[:-len(PLT)] for n,_ in entries if n.endswith('/'+PLT)}
        platform=PLT
        if not roots and report:
            alternatives = [n for n,_ in entries if re.fullmatch(r'NAVIVUP/[^/]+/PLATFORM/[^/]+[.]PRG',n,re.I)]
            if len(alternatives)==1:
                platform = alternatives[0].split('/',2)[2]
                roots = {alternatives[0][:-len(platform)]}
        require(len(roots)==1,'Нужен один PLATFORM/PS140PLT.PRG в NAVIVUP')
        root = roots.pop()
        require(re.fullmatch('NAVIVUP/[A-Za-z0-9_-]+/',root),'Каталог модели')
        for n,_ in entries:
            require(n.startswith(root) and all(re.fullmatch(r'[A-Za-z0-9_+(). -]+',p)
                    and not p.endswith((' ','.')) for p in n.split('/')), 'Неверный путь '+n)
        yield root, platform, [n[len(root):] for n,_ in entries], lambda n:read(root+n)
    finally:
        if archive:
            archive.close()


def version_table(key, data, rom, records, updates):
    require(word(data,0)==0xa55a5aa5 and word(data,8)==rom.ver
            and word(data,len(data)-4)==zlib.crc32(data[:-4]),'Версия или CRC '+key)
    platform = key=='PS140PLT.VER'
    prefix = 'PLATFORM/' if platform else 'APL/'
    files = [n for n in records if n.startswith(prefix)]
    require(len(files)==word(data,44) and files,'Комплектность '+key)
    result = bytearray(data)
    set32(result,8,rom.ver+1)
    if platform:
        require([word(data,i) for i in (24,28,32)]==[len(rom.data)-512,word(rom.data,8),rom.ver],
                'Заголовок PS140PLT.VER')
        set32(result,28,word(updates[PLT],8))
        set32(result,32,rom.ver+1)
    used = set()
    for n in files:
        rec = records[n]
        short = n.split('/')[-1].lower()
        hits = [i for i in range(48,len(data)-11,4) if data[i:i+8]==rec and
                data[i-56:i].decode('utf-16le',errors='ignore').split('\0')[0].lower()==short]
        require(len(hits)==1 and hits[0] not in used,'Запись VER '+n)
        i = hits[0]
        used.add(i)
        if n in updates:
            result[i:i+8] = crc_record(updates[n])
    set32(result,len(result)-4,zlib.crc32(result[:-4]))
    return result
