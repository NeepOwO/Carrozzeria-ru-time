from ui_zip import *
import hashlib
def compress(raw):
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)
  cmds=['.Set CabinetNameTemplate=test.cab','.Set DiskDirectoryTemplate=.','.Set CompressionType=LZX','.Set CompressionMemory=16','.Set MaxDiskSize=0','.Set MaxCabinetSize=0','.Set Cabinet=on','.Set Compress=on','.Set FolderFileCountThreshold=1']
  chunks=[raw[i:i+4096] for i in range(0,len(raw),4096)]
  for i,x in enumerate(chunks):
   nm=f'{i:04}.bin';(p/nm).write_bytes(x);cmds.append(nm)
  (p/'job.ddf').write_text('\n'.join(cmds)+'\n')
  r=subprocess.run(['makecab.exe','/F','job.ddf'],cwd=p,capture_output=True)
  if r.returncode:raise ValueError(r.stdout[-500:])
  b=(p/'test.cab').read_bytes()
  assert struct.unpack_from('<HHH',b,26)==(len(chunks),len(chunks),0),b[:36]
  off=3*(len(chunks)+1)
  data=bytearray();head=bytearray(len(raw).to_bytes(3,'little'))
  for i,x in enumerate(chunks):
   pos,n,t=struct.unpack_from('<IHH',b,36+i*8)
   _,size,orig=struct.unpack_from('<IHH',b,pos)
   assert n==1 and orig==len(x) and t==0x1003,(n,orig,t)
   data+=pack('<4I',16,orig,size,orig)+b[pos+8:pos+8+size]
   head+=(off+len(data)).to_bytes(3,'little')
  return bytes(head+data)
def build(raw):
    lo,st,end,k,v=parse(raw)
    names=bytearray(raw[st:end])
    strings=bytearray(raw[end:])
    def add(dst,b):
        i=len(dst)//4
        dst.extend(b)
        dst.extend(bytes(-len(dst)%4))
        return i
    def name(s):
        assert s not in k
        return add(names,s.encode()+bytes(1))
    def text(s):
        return add(strings,s.encode('utf-16le')+bytes(2))
    w=v[parent]
    from factory_video import VIDEO
    # Reuse an unreferenced R8 caption row for the new independent control.
    assert not any(k['STR_RU_0239'] in items for items in v.values())
    button=w[128:140]
    button[2:4]=[k['DayBtn2'],(40<<16)+336]
    button[7]=text('Часовой пояс')
    button[9]=k['STR_RU_0239']
    w[128:128]=button
    w[2]+=256
    for i in [98,45,16]:
        assert w[i+3]==k['STR_MM_07_05_88_RES_02']
        w[i+1]=text('Часы на видео')
    w=v[screen]
    assert w[2]==18*256 and w[-28]==0x648002
    def pane(s,n):
        return [0x680001,name(s),0,0x34001e3,0x650000+n]
    # Original guidance, OFF, ON. Shared factory title and background.
    title=VIDEO[43:]
    title[14]=text('Настройки часов')
    v[screen]=VIDEO[:2]+[4*256]+VIDEO[3:5]+pane('TZMain',16)+w[5:-28]+pane('VidMain',3)+VIDEO[5:43]+title
    h=bytearray(raw[:lo])
    for j,items in enumerate(v.values()):
        struct.pack_into('<I',h,20+8*j,len(h)-lo)
        h+=struct.pack('<%dI'%len(items),*items)
    struct.pack_into('<II',h,8,len(h),len(h)+len(names))
    h+=names+strings
    assert parse(h)[4]==v
    packed=compress(h)
    assert unpack(packed,16)==h
    return packed

translations={
 'STR_MM_07_05_88_RES_02':('Часы на видео','Video clock'),
 'STR_MM_07_05_48_RES_00':('Настройки часов','Clock settings'),
 'STR_MM_07_05_48_RES_01':('Показывать часы поверх видео?','Show the clock over video?'),
 'STR_RU_0239':('Часовой пояс','Time zone'),
}
def caption_rows(b):
    end,st=struct.unpack_from('<II',b,4)
    p=12
    while p<end:
        n,w,k,c,r,flag=struct.unpack_from('<I4HI',b,p)
        z=p+12+4*((c+7)//8)
        q=z+4*((c+1)//2+((r+1)//2 if k&2 else 0))
        if b.startswith(b'Caption__CONST_CaptionDB_',end+n*16):
            assert c in (17,25,33) and w==4*c
            for i in range(r):
                a=end+16*struct.unpack_from('<H',b,z+2*(i^1))[0]
                yield b[a:b.index(bytes(1),a)].decode('ascii'),range(q+i*w+4,q+i*w+w,16)
        p=q+w*r
    assert p==end

def translate(raw):
    b=bytearray(raw)
    st=struct.unpack_from('<I',b,8)[0]
    seen=set()
    for key,positions in caption_rows(raw):
        if key not in translations:continue
        seen.add(key)
        for lang,text in enumerate(translations[key]):
            b.extend(bytes(-len(b)%4))
            offset=(len(b)-st)//4
            b.extend(text.encode('utf-16le')+bytes(2))
            for pos in positions:struct.pack_into('<I',b,pos+4*lang,offset)
    assert seen==translations.keys()
    return bytes(b)+bytes(-len(b)%4)
