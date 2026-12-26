"""Build the experimental RZ22 V2.001 port from two stock NAVIVUP trees and verified RZ501 R7E."""
import argparse, shutil, sys, tempfile, subprocess, zipfile
from pathlib import Path
from build import TOOLS, verify_factory, verify_result
from pack_multi import hashes, digest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['rz22','rz501','release501','output']:
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    source=args.rz22.resolve()
    donor=args.rz501.resolve()
    release=args.release501.resolve()
    target=args.output.resolve()
    if target.exists() or target.suffix.lower()!='.zip' or any(p in target.parents for p in (source,donor)):
        raise ValueError('Choose a new ZIP outside both input folders')
    verify_factory(donor)
    verify_result(release)
    factory=hashes(TOOLS/'rz22-factory.txt')
    result=hashes(TOOLS.parent/'rz22-sha256.txt')
    found={'NAVIVUP/'+p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
    if found!=set(factory) or found!=set(result) or len(found)!=65:
        raise ValueError('Expected the RZ22 V2.001 NAVIVUP folder')
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        for n,h in factory.items():
            src=source/n[8:]
            if not src.resolve().is_relative_to(source):
                raise ValueError(n)
            buf=src.read_bytes()
            if digest(buf)!=h:
                raise ValueError('Factory mismatch '+n)
            dst=work/'original'/n
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(buf)
        (work/'names.txt').write_text('\n'.join(factory))
        for tool in TOOLS.glob('*.py'):
            shutil.copyfile(tool,work/tool.name)
        (work/'ru/r6').mkdir(parents=True)
        shutil.copyfile(TOOLS/'ru/r6/translations.csv',work/'ru/r6/translations.csv')
        subprocess.run([sys.executable,'rz22_port.py',donor,release],cwd=work,check=True)
        archive=work/'candidate.zip'
        with zipfile.ZipFile(archive) as z:
            if z.namelist()!=list(result):
                raise ValueError('Unexpected output')
            for n,h in result.items():
                if digest(z.read(n))!=h:
                    raise ValueError('RZ22 result mismatch '+n)
        with archive.open('rb') as src,target.open('xb') as dst:
            shutil.copyfileobj(src,dst)
        print('RZ22 experimental verified 65/65',target)
if __name__=='__main__':
    main()
