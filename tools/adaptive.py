"""Read PS140 ROM tables and transplant verified R7E components by identity."""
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
        for key in (DB, LAYOUT, FONT):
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
        for i in (0,2):
            _, p, size, _ = self.parts[HMI][i]
            zones.append((p,p+min(size,self.parts[HMI][i][3][0]),HMI))
        for lo,hi,owner in zones:
            for x,y,key in self.spans:
                if x < hi and lo < y:
                    require((key == owner and x == lo) or
                            (owner == DB and key == LAYOUT and x == layout), 'Перекрытие '+key)
        return font, db, layout+ln


def apply_variant(rom, spec, edits):
    raw = bytearray(rom.data)
    require(rom.ver < 0xffffffff, 'Неверная версия')
    font, db, end = rom.placement()
    blocks = {i: base64.b64decode(b,validate=True) for i,b in edits}

    def payload(p, size):
        first = p//4096*4096
        buf = b''.join(blocks[i] for i in range(first,p+size,4096))
        result = buf[p-first:p-first+size]
        require(len(result)==size,'Недостаточно данных профиля')
        return result

    for idx, offset, encoded in spec['code']:
        _, start, size, _ = rom.parts[HMI][idx]
        chunk = base64.b64decode(encoded,validate=True)
        require(0 <= offset <= size-len(chunk),'Диапазон HMI')
        raw[start+offset:start+offset+len(chunk)] = chunk
    page = ((font+spec['resources'][FONT][2]+rom.base+4095)&~4095)-rom.base
    require(page+4096 <= font+rom.files[FONT][2], 'Нет места для секции часов')
    raw[font:font+rom.files[FONT][2]] = bytes(rom.files[FONT][2])
    raw[page:page+4096] = payload(spec['page'],4096)
    row = rom.parts[HMI][1][0]
    set32(raw,row,spec['section_size'])
    set32(raw,row+8,4096)
    set32(raw,row+12,page+rom.base)
    raw[db:end] = bytes(end-db)
    for name in (FONT, DB, LAYOUT):
        src, size, n = spec['resources'][name]
        pos = font if name==FONT else db if name==DB else end-n-(end-n)%4
        if name==LAYOUT:
            pos = min(pos, db+((spec['resources'][DB][2]+3)&~3))
            require(pos >= db+spec['resources'][DB][2] and pos+n<=end,'Не хватает места для разметки')
        require(pos+n <= (page if name==FONT else end),'Размер ресурса')
        raw[pos:pos+n] = payload(src,n)
        t = rom.files[name][0]
        struct.pack_into('<II',raw,t+12,size,n)
        set32(raw,t+24,pos+rom.base)
    require((rom.ver & 0xf) < 9, 'Нет свободной младшей ревизии')
    set32(raw,12,rom.ver+1)
    total = checksum(memoryview(raw)[512:])
    for off in (8,140):
        set32(raw,off,total)
    set32(raw,508,checksum(raw[:508]))
    check = Platform(raw)
    require(check.signature()==spec['after'] and check.ver==rom.ver+1, 'Проверка переноса R7E')
    return raw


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


def variant(source, dest=None, report=False, progress=print):
    source = source.resolve()
    if dest is not None:
        dest = dest.resolve()
        if source.is_dir():
            folder = source/'NAVIVUP' if (source/'NAVIVUP').is_dir() else source
            require(folder not in dest.parents, 'Выберите путь вне NAVIVUP')
        require(not dest.exists() and dest.suffix.lower()==('.json' if report else '.zip'),
                'Укажите новый файл с расширением '+('.json' if report else '.zip'))
    with package(source,report) as (root,platform,names,read):
        progress('Сверяю модули, ресурсы и версии…')
        rom = Platform(read(platform))
        sig = rom.signature()
        catalog = load_catalog()
        info = dict(root=root,platform=platform,version=hex(rom.ver),components=sig,files={},profiles={})
        rec = {}
        for n in names:
            b = read(n) if n!=platform else rom.data
            info['files'][n] = digest(b)
            rec[n] = crc_record(b)
        del b
        choices = []
        for profile,(archive_hash,rows,spec) in catalog.items():
            external = {r[0].split('/',2)[2]:r[2] for r in rows if
                        r[0].endswith('/'+ART) or r[0].lower().endswith('.mbf')}
            different = [k for k,v in spec['before'].items() if sig.get(k)!=v]
            different += [n for n,v in external.items() if info['files'].get(n)!=v]
            fragments = []
            if report and HMI in different and HMI in rom.parts:
                for idx,offset,anchor in spec.get('anchors',[]):
                    if idx>=len(rom.parts[HMI]):
                        continue
                    _,pos,size,_=rom.parts[HMI][idx]
                    pattern = bytes.fromhex(anchor)
                    start = rom.data.find(pattern,pos,pos+size)
                    if start>=0 and rom.data.find(pattern,start+1,pos+size)<0:
                        fragments.append(dict(section=idx,reference_offset=offset,found_offset=start-pos))
            info['profiles'][profile] = dict(different=different,unique_fragments=fragments,
                exact=info['files']=={r[0].split('/',2)[2]:r[2] for r in rows} and
                      root=='/'.join(rows[0][0].split('/')[:2])+'/',
                model=spec['model'])
            if not different:
                choices.append((profile,rows,spec))
        info['matches'] = [spec['model'] for _,_,spec in choices]
        info['sections'] = {name:[dict(offset=p,size=n,va=hex(meta[3])) for _,p,n,meta in parts]
                            for name,parts in rom.parts.items()}
        info['resources'] = {name:dict(offset=p,stored=n,unpacked=word(rom.data,t+12))
                             for name,(t,p,n) in rom.files.items()}
        exact = [p for p,details in info['profiles'].items() if details['exact']]
        if exact:
            choices = [c for c in choices if c[0] in exact]
        if len(choices)==1 and exact and choices[0][0].isdigit() and not report:
            del catalog, choices, rom
            return convert(source,dest,False,progress)
        try:
            require(len(choices)==1,'Нет однозначного совпадения модулей, ресурсов и шрифтов')
            require(platform==PLT,'Для этого имени PRG доступен только анализ')
            profile,rows,spec = choices[0]
            outside = {n for n in names if not n.startswith(('APL/','PLATFORM/'))}
            expected = {r[0].split('/',2)[2] for r in rows}
            require(outside=={n for n in expected if not n.startswith(('APL/','PLATFORM/'))},
                    'Неизвестный состав дополнительных пакетов')
            for n in outside:
                if n.endswith(('.DAT','.PRG')):
                    key = n.split('/')[-1].split('.')[0]+'.VER'
                    require(key in outside,'Нет '+key)
                    aux = read(key)
                    require(word(aux,0)==0xa55a5aa5 and word(aux,len(aux)-4)==zlib.crc32(aux[:-4])
                            and aux.count(rec[n])==1,'CRC '+key)
            require(set(n for n in names if n.lower().endswith('.mbf'))==
                    {r[0].split('/',2)[2] for r in rows if r[0].lower().endswith('.mbf')},'Другой набор шрифтов')
            updates = {}
            for row in rows:
                n = row[0].split('/',2)[2]
                if n==PLT:
                    updates[n] = apply_variant(rom,spec,row[-1])
                elif n.endswith('.mbf') and row[2]!=row[4]:
                    b = bytearray(read(n)[:row[3]])
                    b.extend(bytes(row[3]-len(b)))
                    for i,chunk in row[-1]:
                        part = base64.b64decode(chunk,validate=True)
                        b[i:i+len(part)] = part
                    require(digest(b)==row[4],n)
                    updates[n] = b
            for key in ('PS140PLT.VER','PS140APL.VER'):
                require(key in names,'Нет '+key)
                updates[key] = version_table(key,read(key),rom,rec,updates)
            info['changed'] = sorted(updates)
            info['output_version'] = hex(spec['release_version'] if exact and profile.isdigit() else rom.ver+1)
        except (ValueError, KeyError, IndexError, struct.error) as error:
            info['blocked'] = str(error)
        if report:
            msg = info.get('blocked','Подходит профиль '+', '.join(info['matches']))
            if 'blocked' in info:
                closest = min(info['profiles'].values(),key=lambda x:len(x['different']))
                if closest['different']:
                    msg += '\nОтличия от '+closest['model']+' — '+', '.join(closest['different'][:5])
            if dest:
                with dest.open('x',encoding='utf8') as f:
                    json.dump(info,f,ensure_ascii=False,indent=2)
                return msg+'\n'+str(dest)
            return json.dumps(info,ensure_ascii=False,indent=2)
        require('blocked' not in info,info.get('blocked','')+' — выберите анализ для отчёта.')
        require(dest is not None,'Нужен новый ZIP')
        progress('Проверяю экспериментальный архив…')
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            candidate = Path(tmp)/'new.zip'
            with zipfile.ZipFile(candidate,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as out:
                for n in names:
                    data = read(n)
                    require(digest(data)==info['files'][n],'Изменён входной файл '+n)
                    out.writestr(root+n,updates.get(n,data))
            with zipfile.ZipFile(candidate) as z:
                require(z.namelist()==[root+n for n in names],'Список файлов')
                for n in names:
                    expected = digest(updates[n]) if n in updates else info['files'][n]
                    require(digest(z.read(root+n))==expected,n)
            with candidate.open('rb') as src,dest.open('xb') as dst:
                shutil.copyfileobj(src,dst)
        return 'Экспериментальная сборка '+hex(rom.ver+1)+' · проверено файлов '+str(len(names))+'\n'+str(dest)
