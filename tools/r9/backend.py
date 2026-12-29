from pathlib import Path
import os,json,shutil,ctypes,zipfile,hashlib,time,tempfile,stat
from ctypes import wintypes as wt
import engine as e
import sys
if not getattr(sys,'frozen',False):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r9b'))
import upgrade9
assert upgrade9.VER==0x04011017
R9B_SHA='e454ce18028acc914e06f72356f4f14e6215307001a5697b10caa9deaab8e975'
base=Path(__file__).parent
def check(ok,key):
    if not ok: raise ValueError(key)
def sha(f):
    with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def blockedpath(p):
    return p.is_symlink() or bool(p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
def volumes():
    k=ctypes.windll.kernel32
    mask=k.GetLogicalDrives()
    result={}
    for i in range(2,26):
        if not mask&(1<<i):continue
        d=chr(i+65)+':\\'
        if k.GetDriveTypeW(d)!=2:continue
        lab,fs=ctypes.create_unicode_buffer(261),ctypes.create_unicode_buffer(64)
        serial=wt.DWORD()
        if k.GetVolumeInformationW(d,lab,261,ctypes.byref(serial),None,None,fs,64):
            try:free=shutil.disk_usage(d).free
            except OSError:continue
            result[d]=(serial.value,lab.value or 'USB',fs.value,free)
    return result
def guard(key):
    d,serial=key
    v=volumes().get(d)
    check(v and v[0]==serial and serial!=0,'device')
    check(v[2].upper()=='FAT32','fat')
    root=Path(d)
    check(not any(p.name.upper() in ('TESTMODE.KEY','TESTMODE_A.KEY','TESTMODE_N.KEY','TESTMODE','TESTMODE.N.KEY','UPDATE') for p in root.iterdir()),'extra')
    folder=root/'NAVIVUP'
    if os.path.lexists(folder):check(not blockedpath(folder) and folder.is_dir(),'unsafe')
    return root
def prepare(key):
    root=guard(key)
    check(shutil.disk_usage(root).free>=1024**3,'space')
    folder=root/'NAVIVUP'
    folder.mkdir(exist_ok=True)
    check(not any(folder.iterdir()),'notempty')
    guard(key)
def analyze(src):
    info=json.loads(e.variant(src,None,True,lambda x:None))
    info['kind']='unknown'
    for m,p in info['profiles'].items():
        if p['exact'] and 'blocked' not in info:info.update(kind='stock',model=m)
    if info['kind']!='stock':
        files={info['root'][8:]+n:v for n,v in info['files'].items()}
        for m,(_,rows,spec) in e.load_catalog().items():
            if files=={r[0][8:]:r[4] for r in rows}:info.update(kind='R8',model=m)
            if m in ('501','22'):
                old={n.replace(chr(92),'/'):h for h,n in (s.split(None,1) for s in (base/f'legacy{m}.txt').read_text(encoding='utf-8-sig').splitlines() if s.strip())}
                if files==old:info.update(kind='R7E',model=m)
            if info['kind']=='unknown' and info['components'][e.HMI]==spec['after'][e.HMI] and info['components'][e.DB][2]==e.digest(e.base64.b64decode(spec['boot'][1])):
                info.update(kind='custom',model=m)
    if info['root']=='NAVIVUP/AVICRZ09/' and info['files']==json.loads((base/'r9.json').read_text()):
        info.update(kind='R9',model='501')
    if info['root']=='NAVIVUP/AVICRZ09/' and info['files']==json.loads((base/'r9b.json').read_text()):
        info.update(kind='R9B',model='501')
    if info.get('model')=='501' and info['kind'] in ('stock','R8','custom') and (info['kind']=='stock' or int(info['version'],16)==upgrade9.VER8):
        info.update(target='R9B',output_version=hex(upgrade9.VER),matches=['AVIC-RZ501'])
        info.pop('blocked',None)
    else:info['target']='R8'
    return info
def safe_relative(n):
    check(all(part and part not in ('.','..') and not part.endswith(('.', ' ')) and not os.path.isreserved(part) for part in n.split('/')) and '\\' not in n and ':' not in n,'unsafe')
def stamp():return time.strftime('%Y%m%d-%H%M%S')
def build(src,info,work,pic):
    work.mkdir(parents=True,exist_ok=True)
    check(shutil.disk_usage(work).free>3*1024**3,'space')
    dest=Path(tempfile.mkdtemp(prefix=stamp()+'-',dir=work))
    orig=dest/'Original.zip'
    with e.package(src) as (root,platform,ns,read),zipfile.ZipFile(orig,'x',zipfile.ZIP_STORED) as z:
        check(root==info['root'] and set(ns)==set(info['files']),'changed')
        for n in ns:
            safe_relative(root+n)
            data=read(n)
            check(e.digest(data)==info['files'][n],'changed')
            z.writestr(root+n,data)
    with zipfile.ZipFile(orig) as z:
        for n,h in info['files'].items():check(e.digest(z.read(root+n))==h,'changed')
    if info['target']=='R9B':
        out=dest/upgrade9.MARK
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            plain=Path(tmp)/'R8.zip'
            if info['kind']=='stock':e.variant(orig,plain,False,lambda x:None)
            elif info['kind']=='custom':restore8(orig,plain)
            else:plain=orig
            result=upgrade9.convert(plain,Path(tmp)/out.name)
            candidate=Path(tmp)/out.name
            check(result==json.loads((base/'r9b.json').read_text()) and sha(candidate)==R9B_SHA,'changed')
            candidate.with_suffix('.audit').rename(out.with_suffix('.audit'))
            (Path(tmp)/out.name).rename(out)
    else:
        out=dest/('R8-'+info.get('model','experimental')+'.zip')
        e.variant(orig,out,False,lambda x:None)
    with e.package(out) as (r,pl,ns,read):
        rom=e.Platform(read(pl))
        check(r==root and rom.ver==int(info['output_version'],16),'changed')
        rec={n:e.crc_record(read(n)) for n in ns}
        for k in ('PS140PLT.VER','PS140APL.VER'):e.version_table(k,read(k),rom,rec,{pl:rom.data})
    return out,sha(out),len(ns),sha(orig)
def tree(folder):
    result={}
    for p in folder.rglob('*'):
        check(not blockedpath(p),'unsafe')
        if p.is_file():result[p.relative_to(folder).as_posix()]=sha(p)
    return result
def write_usb(key,bundle,info):
    archive,h,count,oh=bundle
    check(sha(archive)==h and sha(archive.with_name('Original.zip'))==oh,'changed')
    root=guard(key)
    live=root/'NAVIVUP'
    before={info['root'][8:]+n:v for n,v in info['files'].items()}
    old=tree(live) if live.exists() else {}
    check(not old or old==before,'other')
    with zipfile.ZipFile(archive) as z:
        check(len(z.infolist())==count and shutil.disk_usage(root).free>sum(i.file_size for i in z.infolist())+16*1024**2,'space')
        stage=Path(tempfile.mkdtemp(prefix='RU_PENDING_',dir=root))
        saved=root/('Original_'+stage.name[11:])
        expected={}
        for i in z.infolist():
            check(i.filename.startswith(info['root']),'unsafe')
            n=i.filename[8:]
            safe_relative(n)
            p=stage/n
            p.parent.mkdir(parents=True,exist_ok=True)
            data=z.read(i)
            with p.open('xb') as f:
                f.write(data);f.flush();os.fsync(f.fileno())
            expected[n]=e.digest(data)
    guard(key)
    check(tree(stage)==expected and (tree(live) if live.exists() else {})==old,'changed')
    guard(key)
    if live.exists():live.rename(saved)
    try:
        stage.rename(live)
        guard(key)
        check(tree(live)==expected,'changed')
    except Exception:
        guard(key)
        if not stage.exists() and live.exists():live.rename(stage)
        if saved.exists() and not live.exists():saved.rename(live)
        raise
    return count

# Rebuild the known plain R8 on disk; reject any remaining differences.
def restore8(source,dest):
    import struct
    def check(ok):
        if not ok:raise ValueError("changed")
    with e.package(source) as (root,platform,names,read):
        check(root=='NAVIVUP/AVICRZ09/' and set(names)==set(upgrade9.stock8))
        check(e.Platform(read(platform)).ver==upgrade9.VER8)
        records={n:e.crc_record(read(n)) for n in names}
        original=e.Platform(read(platform))
        for k in ('PS140PLT.VER','PS140APL.VER'):
            e.version_table(k,read(k),original,records,{platform:original.data})
        rows=e.load_catalog()['501'][1]
        with zipfile.ZipFile(dest,'x',zipfile.ZIP_STORED) as z:
            for row in rows:
                n=row[0][len(root):]
                data=bytearray(read(n))
                if n==e.ART:
                    p,c,names_at,ns,base,sz=struct.unpack_from('<6I',data,20)
                    check(p+c<=len(data) and c%16==0)
                    offsets={}
                    for j in range(p,p+c,16):
                        a=names_at+e.word(data,j+4)
                        name=data[a:a+100].decode('utf-16le',errors='ignore').split(chr(0))[0].replace(chr(92),'/')
                        if name in ('mn/P24_bmp/P24_MN_0001.bmp','mn/P24_bmp/P24_MN_0002.bmp'):
                            offsets[name]=base+e.word(data,j+8)
                    x,y=[offsets[k] for k in sorted(offsets)]
                    check(max(x,y)+1205622<=len(data))
                    data[y+54:y+1205622]=data[x+54:x+1205622]
                elif n in (e.PLT,'PS140PLT.VER','PS140APL.VER'):
                    for pos,encoded in row[-1]:
                        part=e.base64.b64decode(encoded,validate=True)
                        data[pos:pos+len(part)]=part
                check(e.digest(data)==upgrade9.stock8[n])
                z.writestr(root+n,data)
