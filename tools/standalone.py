"""AVIC-RZ501 0x04011000 -> R7E. Offline, standard library only.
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

NAME = "AVIC-RZ501-Pioneer-RU-R7E-ZONES-TEST.zip"
ZIP_HASH = "33ca040f49ddfc047a25c4a3c36e30e8b895a4ebeb83078282f800a33ef696d3"
PAYLOAD_HASH = "__DATA_SHA__"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_patch():
    with open(__file__, "rb") as stream:
        for line in stream:
            if line.strip() == b"# BEGIN R7E DATA":
                break
        data = base64.b64decode(b"".join(x[1:].strip() for x in stream), validate=True)
    if digest(data) != PAYLOAD_HASH:
        raise ValueError("Повреждены данные скрипта. Скачайте make_r7e.py заново.")
    rows = json.loads(zlib.decompress(data))
    if len(rows) != 56 or len({r[0] for r in rows}) != 56:
        raise ValueError("Повреждён список файлов.")
    return rows


def read_original(source, rows):
    names = {r[0] for r in rows}
    if source.is_file() and zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            files = [i for i in z.infolist() if not i.is_dir()]
            if len(files) != 56 or {i.filename for i in files} != names:
                raise ValueError("В исходном ZIP должна быть только заводская папка NAVIVUP с 56 файлами.")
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
    source, dest = source.resolve(), dest.resolve()
    rows = load_patch()
    progress("Проверяю 56 исходных файлов AVIC-RZ501…")
    for row, data in read_original(source, rows):
        if digest(data) != row[2]:
            raise ValueError("Исходный файл отличается от заводской версии 0x04011000: " + row[0])
    if check_only:
        return "Проверка пройдена. Совпали 56 из 56 исходных файлов."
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
        candidate = Path(tmp) / NAME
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
        same = digest(candidate.read_bytes()) == ZIP_HASH
        if dest.exists():
            raise FileExistsError(str(dest))
        candidate.rename(dest)
    note = "SHA-256 архива совпадает с релизом." if same else "Упаковка ZIP отличается. Все файлы внутри совпадают с релизом."
    return f"R7E готова. Проверено 56 из 56 файлов.\n{note}\n{dest}"


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    from concurrent.futures import ThreadPoolExecutor
    root = tk.Tk()
    root.title("Carrozzeria · AVIC-RZ501 → R7E")
    root.resizable(False, False)
    label = tk.Label(root, width=62, height=4, text="Заводская прошивка AVIC-RZ501 · 0x04011000\nВыберите копию на компьютере. Исходник останется без изменений.")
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
    def start(archive):
        name = (filedialog.askopenfilename(title="Заводской архив", filetypes=[("ZIP","*.zip")])
                if archive else filedialog.askdirectory(title="Укажите заводскую папку NAVIVUP"))
        if not name:
            return
        target = filedialog.asksaveasfilename(title="Сохранить новый ZIP на компьютере", initialfile=NAME,
                  defaultextension=".zip",filetypes=[("ZIP","*.zip")])
        if not target:
            return
        for button in buttons:
            button.config(state="disabled")
        root.protocol("WM_DELETE_WINDOW", lambda: None)
        finish(pool.submit(convert,Path(name),Path(target),False,updates.put))
    buttons = [tk.Button(root,text=title,width=34,command=lambda i=i:start(i))
               for i,title in enumerate(["Выбрать папку NAVIVUP", "Выбрать заводской ZIP"])]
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
        cli.add_argument("-o","--output",type=Path,default=Path.cwd()/NAME)
        cli.add_argument("--check-only",action="store_true")
        args = cli.parse_args()
        try:
            print(convert(args.source,args.output,args.check_only))
        except Exception as exc:
            sys.exit(str(exc))
