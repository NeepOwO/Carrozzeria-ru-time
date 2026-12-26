"""Generate the standalone converter from a verified factory tree and release ZIP."""
from pathlib import Path
import argparse,zipfile,base64,hashlib,json,zlib
from build import verify_factory,verify_result,TOOLS
from standalone import ZIP_HASH
def generate(factory,release,dest):
    verify_factory(factory)
    verify_result(release)
    if hashlib.sha256(release.read_bytes()).hexdigest()!=ZIP_HASH:
        raise ValueError("Select the exact published R7E archive")
    rows=[]
    with zipfile.ZipFile(release) as z:
        for i in z.infolist():
            a=(factory/i.filename.split("/",1)[1]).read_bytes()
            b=z.read(i)
            edits=[]
            if a!=b:
                for p in range(0,len(b),4096):
                    part=b[p:p+4096]
                    if part!=a[p:p+4096]:
                        edits.append([p,base64.b64encode(part).decode()])
            rows.append([i.filename,len(a),hashlib.sha256(a).hexdigest(),len(b),
                         hashlib.sha256(b).hexdigest(),i.date_time,i.external_attr,edits])
    blob=zlib.compress(json.dumps(rows,separators=(",",":")).encode(),6)
    template=(TOOLS/"standalone.py").read_text(encoding="utf8")
    template=template.replace("__DATA_SHA__",hashlib.sha256(blob).hexdigest())
    enc=base64.b64encode(blob)
    with dest.open("xb") as f:
        f.write(template.encode()+b"\n# BEGIN R7E DATA\n")
        for p in range(0,len(enc),4096):
            f.write(b"#"+enc[p:p+4096]+b"\n")
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("factory",type=Path)
    cli.add_argument("release",type=Path)
    cli.add_argument("dest",type=Path)
    a=cli.parse_args()
    generate(a.factory.resolve(),a.release.resolve(),a.dest.resolve())
