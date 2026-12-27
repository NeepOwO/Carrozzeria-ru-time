"""Carrozzeria RU Time · PS140 → R8. Offline, standard library only.
Всё делаете на свой страх и риск. Автор ответственности не несёт.
Скрипт создаёт ZIP на ПК. Храните заводскую копию отдельно.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile
import zlib

PROFILES = {
    '09': ('AVIC-RZ09 / RZ07 · 0x01003000', 'AVIC-RZ09-RZ07-R8-TEST.zip',65),
    '22': ('AVIC-RZ22 · 0x02001000', 'AVIC-RZ22-R8-TEST.zip',65),
    '501': ('AVIC-RZ501 · 0x04011000', 'AVIC-RZ501-R8-TEST.zip',56)
}
PRG='NAVIVUP/AVICRZ09/PLATFORM/PS140PLT.PRG'

PAYLOAD_HASH = "__DATA_SHA__"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_catalog():
    with open(__file__, "rb") as stream:
        for line in stream:
            if line.strip() == b"# BEGIN R8 DATA":
                break
        data = base64.b64decode(b"".join(x[1:].strip() for x in stream), validate=True)
    if digest(data) != PAYLOAD_HASH:
        raise ValueError("Повреждены данные скрипта. Скачайте обновлятор заново.")
    return json.loads(zlib.decompress(data))


# adaptive engine


def runbuild(source,dest,report=False,progress=print,picture=None):
    if not picture or report:
        return variant(source,dest,report,progress)
    import subprocess,os
    dest=dest.resolve()
    require(not dest.exists() and dest.suffix.lower()=='.zip','Выберите новое имя ZIP')
    if source.is_dir():
        require((source/'NAVIVUP' if (source/'NAVIVUP').is_dir() else source).resolve() not in dest.parents,'Выберите путь вне NAVIVUP')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        tmp=Path(tmp)
        bmp=tmp/'image.bmp'
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$i=[Drawing.Image]::FromFile($env:CAR_INPUT)
$b=[Drawing.Bitmap]::new(832,483,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
$g=[Drawing.Graphics]::FromImage($b)
$g.Clear([Drawing.Color]::Black)
$g.InterpolationMode='HighQualityBicubic'
$s=[math]::Min(832/$i.Width,483/$i.Height)
$w=[int]($i.Width*$s)
$h=[int]($i.Height*$s)
$g.DrawImage($i,[int]((832-$w)/2),[int]((483-$h)/2),$w,$h)
$g.Dispose()
$b.Save($env:CAR_OUTPUT,[Drawing.Imaging.ImageFormat]::Bmp)
$b.Dispose()
$i.Dispose()
"""],env=dict(os.environ,CAR_INPUT=str(Path(picture).resolve()),CAR_OUTPUT=str(bmp)),check=True)
        pixels=bmp.read_bytes()
        def valid(b):
            return len(b)==1205622 and b[:2]==b'BM' and struct.unpack_from('<IIIIHHI',b,10)==(54,40,832,483,1,24,0)
        require(valid(pixels),'BMP 832x483')
        plain=tmp/'plain.zip'
        variant(source,plain,False,progress)
        progress('Собираю экран запуска…')
        with package(plain) as (root,platform,names,read):
            raw=bytearray(read(PLT))
            rom=Platform(raw)
            sig=rom.signature()
            matches=[s for _,_,s in load_catalog().values() if s['after']==sig]
            require(len(matches)==1,'Профиль заставки')
            records={n:crc_record(read(n)) for n in names}
            for k,enc in zip((LAYOUT,DB),matches[0]['boot']):
                buf=base64.b64decode(enc,validate=True)
                t,x,n=rom.files[k]
                limit=min([i for i,j,z in rom.spans if i>x]+[rom.end])
                require(x+len(buf)<=limit and not any(raw[x+n:x+len(buf)]),'Место для '+k)
                raw[x:x+max(n,len(buf))]=buf.ljust(n,b'\0')
                struct.pack_into('<II',raw,t+12,int.from_bytes(buf[:3],'little'),len(buf))
            total=checksum(memoryview(raw)[512:])
            for off in (8,140):set32(raw,off,total)
            set32(raw,508,checksum(raw[:508]))
            final=Platform(raw)
            require(all(v==final.signature()[k] for k,v in sig.items() if k not in (DB,LAYOUT)),'Изменены посторонние модули')
            art=bytearray(read(ART))
            p,c,n,ns,base,sz=struct.unpack_from('<6I',art,20)
            offsets={}
            for j in range(p,p+c,16):
                a=n+word(art,j+4)
                name=art[a:a+100].decode('utf-16le',errors='ignore').split(chr(0))[0].replace(chr(92),'/')
                if name in ('mn/P24_bmp/P24_MN_0001.bmp','mn/P24_bmp/P24_MN_0002.bmp'):
                    offsets[name]=base+word(art,j+8)
            x,y=[offsets[k] for k in sorted(offsets)]
            require(valid(art[y:y+len(pixels)]) and art[y+54:y+len(pixels)]==art[x+54:x+len(pixels)],'Формат ресурса')
            art[y+54:y+len(pixels)]=pixels[54:]
            updates={PLT:raw,ART:art}
            for key,part in [('PS140PLT.VER',PLT),('PS140APL.VER',ART)]:
                v=bytearray(read(key))
                require(v.count(records[part])==1 and word(v,len(v)-4)==zlib.crc32(v[:-4]),key)
                v=v.replace(records[part],crc_record(updates[part]))
                if part==PLT:set32(v,28,total)
                set32(v,len(v)-4,zlib.crc32(v[:-4]))
                updates[key]=v
            for k,v in updates.items():records[k]=crc_record(v)
            for k in ['PS140PLT.VER','PS140APL.VER']:version_table(k,updates[k],final,records,updates)
            out=tmp/'ready.zip'
            with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
                for n in names:z.writestr(root+n,updates[n] if n in updates else read(n))
            with zipfile.ZipFile(out) as z:
                require(all(crc_record(z.read(root+n))==records[n] for n in names),'Проверка ZIP')
            out.rename(dest)
            return str(dest)


def load_patch(profile):
    zip_hash, rows, _ = load_catalog()[str(profile)]
    count = PROFILES[profile][2]
    if len(rows) != count or len({r[0] for r in rows}) != count:
        raise ValueError("Повреждён список файлов.")
    return zip_hash, rows


def read_original(source, rows):
    names = {r[0] for r in rows}
    if source.is_file() and zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            files = [i for i in z.infolist() if not i.is_dir() and i.filename.replace(chr(92), "/").casefold().startswith("navivup/")]
            if len(files) != len(rows) or {i.filename for i in files} != names:
                raise ValueError("Неверный состав NAVIVUP. Проверьте комплектность и дубликаты.")
            for row in rows:
                if z.getinfo(row[0]).file_size != row[1]:
                    raise ValueError("Другой размер исходного файла: " + row[0])
                yield row, z.read(row[0])
    else:
        folder = source / "NAVIVUP" if (source / "NAVIVUP").is_dir() else source
        if not folder.is_dir():
            raise ValueError("Выберите папку NAVIVUP или заводской ZIP.")
        folder = folder.resolve()
        found = {"NAVIVUP/" + p.relative_to(folder).as_posix()
                 for p in folder.rglob("*") if p.is_file()}
        if found != names:
            raise ValueError(f"Неверный комплект. Не хватает файлов: {len(names-found)}, лишних: {len(found-names)}.")
        for row in rows:
            p = folder / row[0].split("/", 1)[1]
            if folder not in p.resolve().parents or p.stat().st_size != row[1]:
                raise ValueError("Неверный путь или размер: " + row[0])
            yield row, p.read_bytes()


def convert(source, dest, check_only, progress, profile):
    source = source.resolve()
    model, filename, count = PROFILES[profile]
    dest = (dest or Path.cwd()/filename).resolve()
    zip_hash, rows = load_patch(profile)
    progress(f"{model}. Проверяю {count} файлов…")
    for row, data in read_original(source, rows):
        if digest(data) != row[2]:
            raise ValueError("Исходный файл отличается от заводской версии: " + row[0])
    if check_only:
        return f"{model}. Совпали все исходные файлы ({count})."
    if source.is_dir():
        folder = source / "NAVIVUP" if (source / "NAVIVUP").is_dir() else source
        if folder in dest.parents:
            raise ValueError("Сохраните архив вне исходной папки NAVIVUP.")
    if dest.exists():
        raise FileExistsError("Файл уже существует. Выберите другое имя или папку.")
    if dest.suffix.lower() != ".zip":
        raise ValueError("Результат должен иметь расширение .zip")
    if shutil.disk_usage(dest.parent).free < 250 * 1024**2:
        raise OSError("Освободите не менее 250 МБ для архива.")
    progress("Применяю изменения и создаю ZIP…")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        candidate = Path(tmp) / filename
        with zipfile.ZipFile(candidate, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as out:
            for row, data in read_original(source, rows):
                n, _, old, size, new, date, attrs, edits = row
                if digest(data) != old:
                    raise ValueError("Исходник изменился: " + n)
                buf = bytearray(data[:size])
                buf.extend(bytes(size-len(buf)))
                for offset, encoded in edits:
                    block = base64.b64decode(encoded, validate=True)
                    buf[offset:offset+len(block)] = block
                if len(buf) != size or digest(buf) != new:
                    raise ValueError("Ошибка применения изменений: " + n)
                info = zipfile.ZipInfo(n, tuple(date))
                info.create_system = 0
                info.external_attr = attrs
                info.compress_type = zipfile.ZIP_DEFLATED
                info._compresslevel = 1
                with out.open(info, "w") as stream:
                    for start in range(0, size, 8192):
                        stream.write(buf[start:start+8192])
                del buf
        progress("Перечитываю результат и сверяю SHA-256…")
        with zipfile.ZipFile(candidate) as z:
            if z.namelist() != [r[0] for r in rows]:
                raise ValueError("Неверный состав архива.")
            for row in rows:
                if digest(z.read(row[0])) != row[4]:
                    raise ValueError("Ошибка проверки: " + row[0])
        same = digest(candidate.read_bytes()) == zip_hash
        if dest.exists():
            raise FileExistsError(str(dest))
        candidate.rename(dest)
    note = "SHA-256 архива совпадает с эталоном." if same else "Упаковка ZIP отличается. Все файлы внутри совпадают с эталоном."
    return f"{model}\nR8 готова. Проверено файлов — {count}.\n{note}\n{dest}"


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    from concurrent.futures import ThreadPoolExecutor
    root = tk.Tk()
    root.title("Carrozzeria · RU Time · R8 Adaptive")
    root.resizable(False, False)
    label = tk.Label(root, width=74, height=4, text="R8 · русский / English · 11 поясов · тестовая версия\nВыберите заводскую копию. Программа проверит совместимость.")
    label.pack(padx=18, pady=10)
    pool = ThreadPoolExecutor(max_workers=1)
    import queue
    updates = queue.Queue()
    def finish(job):
        while not updates.empty():
            label.config(text=updates.get())
        if not job.done():
            root.after(100, finish, job)
            return
        try:
            result = job.result()
        except Exception as exc:
            messagebox.showerror("Сборка остановлена", str(exc))
            label.config(text="Проверьте исходную копию и повторите выбор.")
            for button in buttons:
                button.config(state="normal")
            root.protocol("WM_DELETE_WINDOW", root.destroy)
        else:
            messagebox.showinfo("Готово", result)
            root.destroy()
    def explore(report):
        choice = messagebox.askyesnocancel("Источник","Да — ZIP, нет — папка NAVIVUP")
        if choice is None:
            return
        name = filedialog.askopenfilename(filetypes=[("ZIP","*.zip")]) if choice else filedialog.askdirectory()
        if not name:
            return
        if not report and not messagebox.askokcancel("Экспериментальная сборка",
                "Совпадение компонентов не гарантирует работу на магнитоле. Создать ZIP на ПК?"):
            return
        picture=None
        if not report and messagebox.askyesno('Заставка','Встроить картинку на экран запуска интерфейса? Первая заставка из памяти устройства может сохраниться.'):
            picture=filedialog.askopenfilename(filetypes=[('Изображение','*.png *.jpg *.jpeg *.bmp')])
            if not picture:return
        ext = ".json" if report else ".zip"
        target = filedialog.asksaveasfilename(initialfile=("report" if report else "R8-EXPERIMENTAL")+ext,
                                               defaultextension=ext)
        if not target:
            return
        for button in buttons:
            button.config(state="disabled")
        root.protocol("WM_DELETE_WINDOW",lambda:None)
        finish(pool.submit(runbuild,Path(name),Path(target),report,updates.put,picture))
    buttons=[tk.Button(root,text=title,width=40,command=lambda i=i:explore(i))
             for i,title in [(True,'Анализ прошивки'),(False,'Собрать R8 из заводской копии')]]
    for button in buttons:
        button.pack(pady=5)
    tk.Label(root,text="Всё делаете на свой страх и риск. Автор ответственности не несёт.\nСкрипт только создаёт архив. Установка выполняется отдельно.").pack(pady=15)
    root.mainloop()
    pool.shutdown()


if __name__ == "__main__":
    if len(sys.argv)==1:
        gui()
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("source",type=Path)
        cli.add_argument("-o","--output",type=Path,default=None)
        cli.add_argument('--picture',type=Path,help='Windows, PNG/JPEG/BMP. Экран запуска интерфейса')
        modes=cli.add_mutually_exclusive_group()
        for flag in ("--analyze","--adapt","--check-only"):
            modes.add_argument(flag,action="store_true")
        args = cli.parse_args()
        try:
            if args.analyze or args.check_only:
                if args.adapt and not args.output:
                    cli.error("Для --adapt укажите новый ZIP через -o")
                report=variant(args.source,args.output if args.analyze else None,True,lambda t:print(t,file=sys.stderr))
                if args.check_only:
                    parsed=json.loads(report)
                    if 'blocked' in parsed:
                        sys.exit(parsed['blocked'])
                    print(parsed['matches'])
                else:
                    print(report)
            else:
                print(runbuild(args.source,args.output or Path.cwd()/'R8-EXPERIMENTAL.zip',picture=args.picture))
        except Exception as exc:
            sys.exit(str(exc))
