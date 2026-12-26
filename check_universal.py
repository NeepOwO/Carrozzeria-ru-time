from universal import *
sys.path.insert(0,'.tools')
from capstone import Cs,CS_ARCH_SH,CS_MODE_SH4
cs=Cs(CS_ARCH_SH,CS_MODE_SH4)
archive=Path(sys.argv[1]) if len(sys.argv)>1 else Path('build/Ice02-RU-R3.zip')
with zipfile.ZipFile(archive) as z:
 assert len(z.namelist())==56
 d=z.read('NAVIVUP/AVICRZ09/'+prg.as_posix())
check(d,0x04011003)
def resource(name):
 e,p,s,c=dict(slots(d))[name]
 raw=unpack(d[p:p+c],16)
 assert len(raw)==s
 return raw
raw=resource('layoutCreators.dat')
db=resource('initDB.dat')
old=(orig/prg).read_bytes()
lo,st,end,key,data=parse(raw)
before=parse(Path('analysis/layoutCreators.dat').read_bytes())[4]
assert len(data)==len(before)==1306
assert [n for n in data if data[n]!=before[n]] in ([screen,parent],[parent,screen])
assert d[62307576:62307674]==old[62307576:62307674]
assert d[62321904:62321984]==old[62321904:62321984]
assert d[64802720:64802832]==old[64802720:64802832]
def read16(buf,p):return buf[p:p+128].decode('utf-16le','replace').split(chr(0))[0]
def readkey(x):return raw[st+x*4:st+x*4+100].split(bytes(1))[0].decode()
def readtext(x):return read16(raw,end+x*4)
w=data[screen]
assert w[2]==14<<8
assert sum(1 for i,x in enumerate(data[parent]) if x==0x734800 and readtext(data[parent][i+1])=='Часовой\nпояс')==3
assert readtext(w[-12])=='Часовой пояс',w[-17:]
boxes=[]
log=[]
for i in range(11):
 btn=w[5+i*11:16+i*11]
 label=readtext(btn[7])
 h=int(label.split()[0].split('+')[1])
 assert h==i+2
 x,y=divmod(btn[3],65536)
 width,height=divmod(btn[4],65536)
 assert x+width<=832 and y+height<=483
 for l,t,r,b in boxes:assert x>=r or x+width<=l or y>=b or y+height<=t
 boxes.append((x,y,x+width,y+height))
 e=64802832+i*28
 assert read16(d,u(d,e)+rb)=='I,BtnClicked'
 name=read16(d,u(d,e+4)+rb)
 assert name==readkey(btn[2])
 a=u(d,e+16)+cb
 ins=list(cs.disasm(d[a:a+6],a))
 assert [k.mnemonic for k in ins]==['mov.l','jmp','mov']
 assert ins[1].op_str=='@r3' and ins[2].op_str.endswith(',r5')
 assert u(d,int(ins[0].op_str.split(',')[0],16))+cb==53871832
 ident=int(ins[2].op_str.split(',')[0][1:],0)
 assert ident==25-2*h
 entry=53871872+struct.unpack_from('<H',d,62307576+2*(ident-1))[0]
 assert d[53871832:53872296]==old[53871832:53872296]
 assert u(d,0x33606f4)==0xe108e8
 branch=next(cs.disasm(d[entry+2:entry+4],entry+2))
 assert branch.mnemonic=='bra' and int(branch.op_str,16)==53872244
 inst=next(cs.disasm(d[entry:entry+2],entry))
 addr=int(inst.op_str.split(',')[0],16)
 seconds=struct.unpack_from('<h' if inst.mnemonic=='mov.w' else '<i',d,addr)[0]
 assert seconds==3600*h
 log.append(f'{name}  {label}   ID {ident}   {seconds} s')
assert not any(d[64803168:64803196])
print(*log,sep='\n')
(Path(sys.argv[2]) if len(sys.argv)>2 else Path('build/Ice02-RU-R3/check.txt')).write_text(sha(archive)+'\n'+'\n'.join(log),encoding='utf8')

