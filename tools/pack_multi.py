from pathlib import Path
import zipfile,base64,hashlib,json,zlib,argparse
from multi_template import PROFILES,PRG,digest
TOOLS=Path(__file__).resolve().parent

def hashes(path):
    return {'NAVIVUP/'+n.replace('\\','/'):h for h,n in
            (line.split(None,1) for line in path.read_text(encoding='utf-8-sig').splitlines())}

def pack(args):
    data={}
    for size,(model,name,count) in PROFILES.items():
        if count==56:
            factory,release=args.rz501,args.release501
            src,dst=TOOLS/'sha256.txt',TOOLS.parent/'sha256.txt'
        else:
            factory,release=args.rz22,args.release22
            src,dst=TOOLS/'rz22-factory.txt',TOOLS.parent/'rz22-sha256.txt'
        source,target=hashes(src),hashes(dst)
        rows=[]
        with zipfile.ZipFile(release) as z:
            if len(z.infolist())!=count or set(z.namelist())!=set(source) or source.keys()!=target.keys():
                raise ValueError(model)
            for i in z.infolist():
                a=(factory/i.filename.split('/',1)[1]).read_bytes()
                b=z.read(i)
                if digest(a)!=source[i.filename] or digest(b)!=target[i.filename]:
                    raise ValueError(i.filename)
                edits=[]
                if a!=b:
                    for p in range(0,len(b),4096):
                        part=b[p:p+4096]
                        if part!=a[p:p+4096]:
                            edits.append([p,base64.b64encode(part).decode()])
                rows.append([i.filename,len(a),digest(a),len(b),digest(b),i.date_time,i.external_attr,edits])
        data[size]=[digest(release.read_bytes()),rows]
        print(model,data[size][0])
    blob=zlib.compress(json.dumps(data,separators=(',',':')).encode(),6)
    src=(TOOLS/'multi_template.py').read_text(encoding='utf8').replace('__DATA_SHA__',digest(blob))
    enc=base64.b64encode(blob)
    with args.output.open('xb') as f:
        f.write(src.encode()+b'\n# BEGIN R7E DATA\n')
        for p in range(0,len(enc),4096):
            f.write(b'#'+enc[p:p+4096]+b'\n')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description='Pack both verified factory/release pairs into one offline converter.')
    for name in ['rz501','release501','rz22','release22','output']:
        cli.add_argument(name,type=Path)
    pack(cli.parse_args())
