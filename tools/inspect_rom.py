"""Read-only comparison with RZ501. Report hashes and ROM resources, never patch."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from build import TOOLS, manifest


def resources(path):
    data = path.read_bytes()
    def word(offset):
        if not 0 <= offset <= len(data)-4:
            raise ValueError("header offset")
        return struct.unpack_from("<I", data, offset)[0]
    h = 512 + word(584)
    base = word(h+8)-512
    count = word(h+48)
    first = h+84+32*word(h+16)
    if not 0 < count <= 10000 or first+count*28 > len(data):
        raise ValueError("unrecognized table")
    rows = []
    for i in range(count):
        raw, size, name, addr = struct.unpack_from("<4I", data, first+28*i+12)
        name -= base
        addr -= base
        if not (0 <= name < len(data) and 0 <= addr <= len(data)-size):
            raise ValueError("invalid resource offset")
        end = data.index(b"\0",name,name+512)
        rows.append(dict(name=data[name:end].decode("ascii"),offset=addr,
                         unpacked=raw,stored=size,
                         sha256=hashlib.sha256(data[addr:addr+size]).hexdigest()))
    return dict(header_version=hex(word(12)),resources=rows)


def inspect(source):
    expected = manifest(TOOLS/"sha256.txt")
    files = {}
    for p in sorted(source.rglob("*")):
        if p.is_file():
            if not p.resolve().is_relative_to(source):
                raise ValueError("External file link")
            with p.open("rb") as f:
                files[p.relative_to(source)] = hashlib.file_digest(f,"sha256").hexdigest()
    if not files:
        raise ValueError("Empty or missing NAVIVUP directory")
    report = dict(matches_rz501_files=expected==files,
                  missing=sorted(p.as_posix() for p in expected.keys()-files.keys()),
                  files={})
    for name,digest in files.items():
        row = dict(sha256=digest, matches=expected.get(name)==digest)
        if name.suffix.lower()==".prg":
            try:
                row.update(resources(source/name))
            except (ValueError,struct.error) as exc:
                row["parse_error"]=str(exc)
        report["files"][name.as_posix()] = row
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    print(json.dumps(inspect(cli.parse_args().source.resolve()),indent=2))
