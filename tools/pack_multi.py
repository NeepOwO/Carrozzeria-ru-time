from pathlib import Path
import zipfile,base64,hashlib,json,zlib,argparse
from multi_template import PROFILES,PRG,digest
TOOLS=Path(__file__).resolve().parent

def hashes(path):
    return {'NAVIVUP/'+n.replace('\\','/'):h for h,n in
            (line.split(None,1) for line in path.read_text(encoding='utf-8-sig').splitlines())}

from adaptive import Platform, HMI, DB, LAYOUT, FONT, apply_variant, PLT, require

def recipe(a,b,edits):
    old,new=Platform(a),Platform(b)
    old.placement()
    spec=dict(before=old.signature(),after=new.signature(),resources={},code=[],anchors=[])
    for idx in (0,2):
        _,start,_,meta=old.parts[HMI][idx]
        for offset in range(0,meta[0],128):
            i=start+offset
            j=min(i+128,start+meta[0])
            if a[i:j]!=b[i:j]:
                spec['anchors'].append([idx,offset,a[i:min(j,i+48)].hex()])
                spec['code'].append([idx,offset,base64.b64encode(b[i:j]).decode()])
    row,spec['page'],_,meta=new.parts[HMI][1]
    spec['section_size']=meta[0]
    for name in (DB,LAYOUT,FONT):
        _,offset,length=new.files[name]
        spec['resources'][name]=[offset,spec['after'][name][0],length]
    spec['release_version']=new.ver
    apply_variant(old,spec,edits)
    return spec

def pack(args):
    data={}
    pairs=[]
    for size,(model,name,count) in PROFILES.items():
        if count==56:
            factory,release=args.rz501,args.release501
            src,dst=TOOLS/'sha256.txt',TOOLS.parent/'sha256.txt'
        else:
            factory,release=args.rz22,args.release22
            src,dst=TOOLS/'rz22-factory.txt',TOOLS.parent/'rz22-sha256.txt'
        pairs.append((size,model,count,factory,release,src,dst))
    for label,folder,archive,before,after in args.family or []:
        pairs.append(('extra-'+label,label,len(hashes(Path(before))),Path(folder),
                      Path(archive),Path(before),Path(after)))
    for size,model,count,factory,release,src,dst in pairs:
        require(size not in data,'Duplicate profile')
        source,target=hashes(src),hashes(dst)
        require(sum(n.endswith('/'+PLT) for n in source)==1,'Expected one PS140 platform')
        spec=None
        rows=[]
        with zipfile.ZipFile(release) as z:
            if len(z.infolist())!=count or set(z.namelist())!=set(source) or source.keys()!=target.keys():
                raise ValueError(model)
            for i in z.infolist():
                input_path=(factory/i.filename.split('/',1)[1]).resolve()
                require(input_path.is_relative_to(factory.resolve()),'External file')
                a=input_path.read_bytes()
                b=z.read(i)
                if digest(a)!=source[i.filename] or digest(b)!=target[i.filename]:
                    raise ValueError(i.filename)
                edits=[]
                if a!=b:
                    for p in range(0,len(b),4096):
                        part=b[p:p+4096]
                        if part!=a[p:p+4096]:
                            edits.append([p,base64.b64encode(part).decode()])
                if i.filename.endswith('/'+PLT):
                    spec=recipe(a,b,edits)
                rows.append([i.filename,len(a),digest(a),len(b),digest(b),i.date_time,i.external_attr,edits])
        spec['model']=model
        data[size]=[digest(release.read_bytes()),rows,spec]
        print(model,data[size][0])
    blob=zlib.compress(json.dumps(data,separators=(',',':')).encode(),6)
    src=(TOOLS/'multi_template.py').read_text(encoding='utf8').replace('__DATA_SHA__',digest(blob))
    src=src.replace("# adaptive engine",(TOOLS/"adaptive.py").read_text(encoding="utf-8-sig"))
    enc=base64.b64encode(blob)
    with args.output.open('xb') as f:
        f.write(src.encode()+b'\n# BEGIN R7E DATA\n')
        for p in range(0,len(enc),4096):
            f.write(b'#'+enc[p:p+4096]+b'\n')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description='Pack both verified factory/release pairs into one offline converter.')
    for name in ['rz501','release501','rz22','release22','output']:
        cli.add_argument(name,type=Path)
    cli.add_argument('--family',nargs=5,action='append',metavar=('LABEL','NAVIVUP','ZIP','FACTORY_SHA','RESULT_SHA'))
    pack(cli.parse_args())
