"""Build and verify R7E in isolation from a local factory NAVIVUP directory."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
RELEASE = "AVIC-RZ501-Pioneer-RU-R7E-ZONES-TEST.zip"


def manifest(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    result = {Path(n.replace(chr(92), "/")): h for h, n in
              (line.split(None, 1) for line in lines)}
    if len(lines) != 56 or len(result) != 56:
        raise ValueError(f"Invalid manifest: {path}")
    return result


def verify_factory(source):
    if not source.is_dir():
        raise SystemExit(f"Select the NAVIVUP directory: {source}")
    hashes = manifest(TOOLS / "sha256.txt")
    found = {f.relative_to(source) for f in source.rglob("*") if f.is_file()}
    if found != set(hashes):
        raise SystemExit(f"Wrong factory files. Missing: {len(hashes.keys()-found)}, extra: {len(found-hashes.keys())}")
    for name, expected in hashes.items():
        path = source / name
        if not path.resolve().is_relative_to(source):
            raise SystemExit(f"Unexpected link: {name}")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise SystemExit(f"Factory SHA-256 mismatch: {name}")
    print("AVIC-RZ501 factory base verified: 56/56", flush=True)


def verify_result(archive):
    expected = manifest(PROJECT / "sha256.txt")
    with zipfile.ZipFile(archive) as z:
        if len(z.infolist()) != len(expected):
            raise ValueError("Unexpected archive contents")
        for name, digest in expected.items():
            raw = z.read("NAVIVUP/" + name.as_posix())
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError(f"R7E mismatch: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=PROJECT/"original"/"NAVIVUP")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    source = args.source.resolve()
    verify_factory(source)
    if args.check_only:
        return
    if sys.platform != "win32" or not all(shutil.which(x) for x in ("makecab.exe", "expand.exe")):
        raise SystemExit("Windows with makecab.exe and expand.exe is required")
    out = PROJECT/"out"
    out.mkdir(exist_ok=True)
    target = out/RELEASE
    if target.exists():
        raise SystemExit(f"Move the previous build before continuing: {target}")
    if shutil.disk_usage(tempfile.gettempdir()).free < 2 * 1024**3:
        raise SystemExit("At least 2 GiB free in TEMP is required")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for script in TOOLS.glob("*.py"):
            shutil.copyfile(script, work/script.name)
        shutil.copytree(TOOLS/"patches", work/"patches")
        ref = Path("build/AVIC-RZ501-Pioneer-RU-R4/sha256.txt")
        (work/ref.parent).mkdir(parents=True)
        shutil.copyfile(TOOLS/ref, work/ref)
        shutil.copytree(source, work/"original"/"NAVIVUP")
        for script in ("prepare.py", "build_r7e.py"):
            subprocess.run([sys.executable, "-E", script], cwd=work, check=True)
        candidate = work/"build"/RELEASE
        verify_result(candidate)
        with tempfile.TemporaryDirectory(dir=out) as staging:
            local = Path(staging)/RELEASE
            shutil.copyfile(candidate, local)
            verify_result(local)
            local.rename(target)
    print(f"R7E verified: 56/56 files match the release. {target}")


if __name__ == "__main__":
    main()
