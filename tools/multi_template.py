"""Carrozzeria RU Time · RZ501 / RZ22 → R7E. Offline, standard library only.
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
    93012936: ("AVIC-RZ501 0x04011000", "AVIC-RZ501-Pioneer-RU-R7E-ZONES-TEST.zip", 56),
    92160240: ("AVIC-RZ22 V2.001 · экспериментальная", "AVIC-RZ22-V2.001-RU-R7E-EXPERIMENTAL.zip", 65),
}
PRG = "NAVIVUP/AVICRZ09/PLATFORM/PS140PLT.PRG"


def identify(source):
    if source.is_file() and zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            matches = [i.file_size for i in z.infolist() if i.filename == PRG]
    else:
        folder = source / "NAVIVUP" if (source / "NAVIVUP").is_dir() else source
        prg = folder / PRG.split("/", 1)[1]
        matches = [prg.stat().st_size] if prg.is_file() else []
    if len(matches) != 1 or matches[0] not in PROFILES:
        raise ValueError("Нет подходящего профиля. Нужна заводская NAVIVUP для RZ501 или RZ22 V2.001.")
    return matches[0]


PAYLOAD_HASH = "__DATA_SHA__"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_catalog():
    with open(__file__, "rb") as stream:
        for line in stream:
            if line.strip() == b"# BEGIN R7E DATA":
                break
        data = base64.b64decode(b"".join(x[1:].strip() for x in stream), validate=True)
    if digest(data) != PAYLOAD_HASH:
        raise ValueError("Повреждены данные скрипта. Скачайте обновлятор заново.")
    return json.loads(zlib.decompress(data))


# adaptive engine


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


def convert(source, dest, check_only=False, progress=print):
    source = source.resolve()
    profile = identify(source)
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
    return f"{model}\nR7E готова. Проверено файлов — {count}.\n{note}\n{dest}"


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    from concurrent.futures import ThreadPoolExecutor
    root = tk.Tk()
    root.title("Carrozzeria · RU Time · R7E Adaptive")
    root.resizable(False, False)
    label = tk.Label(root, width=74, height=4, text="Первые две кнопки — RZ501 и RZ22 (тест). Другие — через анализ.\nВыберите копию на компьютере. Исходник останется без изменений.")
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
        ext = ".json" if report else ".zip"
        target = filedialog.asksaveasfilename(initialfile=("report" if report else "R7E-EXPERIMENTAL")+ext,
                                               defaultextension=ext)
        if not target:
            return
        for button in buttons:
            button.config(state="disabled")
        root.protocol("WM_DELETE_WINDOW",lambda:None)
        finish(pool.submit(variant,Path(name),Path(target),report,updates.put))
    def start(archive):
        name = (filedialog.askopenfilename(title="Заводской архив", filetypes=[("ZIP","*.zip")])
                if archive else filedialog.askdirectory(title="Укажите заводскую папку NAVIVUP"))
        if not name:
            return
        try:
            profile = identify(Path(name))
            model, filename, _ = PROFILES[profile]
        except Exception as exc:
            messagebox.showerror("Нет профиля", str(exc))
            return
        if profile == 92160240:
            messagebox.showwarning("RZ22 V2.001", "Экспериментальная сборка. Работа на магнитоле не проверена.")
        target = filedialog.asksaveasfilename(title="Сохранить новый ZIP на компьютере", initialfile=filename,
                  defaultextension=".zip",filetypes=[("ZIP","*.zip")])
        if not target:
            return
        for button in buttons:
            button.config(state="disabled")
        root.protocol("WM_DELETE_WINDOW", lambda: None)
        finish(pool.submit(convert,Path(name),Path(target),False,updates.put))
    buttons = [tk.Button(root,text=title,width=34,command=lambda i=i:start(i))
               for i,title in enumerate(["Выбрать папку NAVIVUP", "Выбрать заводской ZIP"])]
    buttons.extend([tk.Button(root,text=title,width=34,command=lambda i=i:explore(i))
                    for i,title in [(True,"Анализ другой прошивки"),(False,"Адаптация PS140 · тест")]])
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
        modes=cli.add_mutually_exclusive_group()
        for flag in ("--analyze","--adapt","--check-only"):
            modes.add_argument(flag,action="store_true")
        args = cli.parse_args()
        try:
            if args.analyze or args.adapt:
                if args.adapt and not args.output:
                    cli.error("Для --adapt укажите новый ZIP через -o")
                print(variant(args.source,args.output,args.analyze,lambda t:print(t,file=sys.stderr)))
            else:
                print(convert(args.source,args.output,args.check_only))
        except Exception as exc:
            sys.exit(str(exc))
