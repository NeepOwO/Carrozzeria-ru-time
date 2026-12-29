"""Acceptance checks on an already closed R9B archive. Always run without -O."""
import base64, json, struct, subprocess, sys, zipfile
from pathlib import Path
import engine as e, ui_zip as ui, test_rom, upgrade9
from playwright.sync_api import sync_playwright
ROOT='NAVIVUP/AVICRZ09/'
VERS=('PS140PLT.VER','PS140APL.VER')

def package(path,version):
    with zipfile.ZipFile(path) as z:
        assert sorted(z.namelist())==sorted(ROOT+n for n in upgrade9.stock8), 'ZIP file set'
    with e.package(path) as (root,p,names,read):
        assert root==ROOT and p==e.PLT
        data=read(p)
        rom=e.Platform(data)
        assert rom.ver==version, f'Unexpected ROM version {rom.ver:#x}, expected {version:#x}'
        records={}
        hashes={}
        for n in names:
            b=read(n)
            records[n]=e.crc_record(b)
            hashes[n]=e.digest(b)
        for n in VERS:
            e.version_table(n,read(n),rom,records,{p:data})
        return data,hashes

def extract(data,name):
    _,x,n=e.Platform(data).files[name]
    return ui.unpack(data[x:x+n],16)

def layout(old,d):
    a=extract(old,e.LAYOUT)
    b=extract(d,e.LAYOUT)
    _,s,t,_,v0=ui.parse(a)
    _,start,end,k,v=ui.parse(b)
    assert a[s:t]==b[start:start+t-s] and b[end:].startswith(a[t:])
    assert v.keys()==v0.keys() and {n for n in v if v[n]!=v0[n]}=={ui.screen,ui.parent}
    assert {'Map/OverMap/TapClock.lyt','Info/ClockDisp/ClockDisp.lyt','AV/BTAudio/BaseOpe.lyt'}<=v.keys()
    db=extract(d,e.DB)
    import menu
    from factory_video import VIDEO
    original=extract(old,e.DB)
    assert db==menu.translate(original)
    st=e.word(db,8)
    captions={}
    for key,rows in menu.caption_rows(db):
        if key.startswith(('STR_MM_07_05_48_RES','STR_MM_07_05_88_RES','STR_RU_0239')):
            def pair(p):
                def lookup(i):
                    a=st+4*e.word(db,i)
                    return db[a:a+192].decode('utf-16le',errors='ignore').split(chr(0))[0]
                return (lookup(p),lookup(p+4))
            captions[k[key]]=pair(rows[0])
            if key in menu.translations:
                assert all(pair(i)==menu.translations[key] for i in rows)
    panel=v[ui.screen]
    i=panel.index(k['VidMain'])
    assert panel[i-1:i+4]==[0x680001,k['VidMain'],0,0x34001e3,0x650003]
    assert panel[i+4:i+42]==VIDEO[5:43]
    assert panel[i+42:i+56]==VIDEO[43:57] and panel[i+57:]==VIDEO[58:]
    assert panel[5:10]==[0x680001,k['TZMain'],0,0x34001e3,0x650010]
    assert i==10+113*5+11*11+1
    assert panel[i+4+11]==k['STR_MM_07_05_48_RES_01']
    menu_data=dict(header=captions[panel[-12]],help=captions[panel[i+15]],video=[],variants=[])
    def item(w,name,offset=(0,0)):
        i=w.index(k[name])
        x,y=divmod(w[i+1],65536)
        h,r=divmod(w[i+2],65536)
        return [x+offset[0],y+offset[1],h,r,*captions[w[i+7]],name]
    for name in ['ON','OFF']:
        row=item(panel,name)
        assert row[4]==row[5]==name
        menu_data['video'].append(row)
    other=v[ui.parent]
    menu_data['title']=captions[other[185]]
    assert other[2]==8*256
    assert set(menu.translations)=={key for key in menu.translations if all(
        k[key] not in words for screen,words in v.items() if screen not in (ui.screen,ui.parent))}
    expected={'OpenImageSet':('Заставка','Startup image'),'SDRegMsgSet':('Запрос SD','SD query'),
              'EVSet':('Режим электромобиля','EV mode'),'LanguageSet':('Язык','Language'),
              'Browse':('Загрузить файл','Load file'),'DayBtn2':('Часовой пояс','Time zone'),
              'VideoTimeDispSet':('Часы на видео','Video clock')}
    for group,names in [('NX293',['OpenImageSet','SDRegMsgSet','VideoTimeDispSet','EVSet']),('NX351',['OpenImageSet0','SDRegMsgSet0','VideoTimeDispSet0']),('NX364',['OpenImageSet1','VideoTimeDispSet1'])]:
        origin=divmod(other[other.index(k[group])+1],65536)
        rows=[item(other,n,origin) for n in names]
        rows.extend(item(other,n) for n in ('DayBtn2','LanguageSet','Browse'))
        assert rows[0][0]==rows[-3][0] and rows[0][1]+rows[0][3]<rows[-3][1]
        assert rows[-3][4:6]==['Часовой пояс','Time zone']
        for j,(x,y,h,r,ru,en,name) in enumerate(rows):
            assert (ru,en)==expected[name.rstrip('01')]
            assert 0<=x<=832-h and 0<=y<=483-r
            if name.startswith('VideoTimeDispSet'):assert (ru,en)==('Часы на видео','Video clock')
            for X,Y,H,R,*_ in rows[:j]:
                assert x+h<=X or X+H<=x or y+r<=Y or Y+R<=y
        menu_data['variants'].append(rows)
    for text in ['Часовой пояс','Назад','Time zone','Back','Bluetooth']:
        assert text.encode('utf-16le') in db,text
    def string(i):
        return b[end+4*i:end+4*i+80].decode('utf-16le').split(chr(0))[0]
    def rect(i):
        return [*divmod(w[i],65536),*divmod(w[i+1],65536)]
    w=v[ui.screen]
    buttons=[]
    for j in range(11):
        i=w.index(k['DayBtn'+str(j+2)])
        x,y,h,r=rect(i+1)
        assert 0<=x<=832-h and 0<=y<=483-r and h*r>0 and w[i+4]==0x734800
        for X,Y,H,R,_ in buttons:
            assert x+h<=X or X+H<=x or y+r<=Y or Y+R<=y
        buttons.append([x,y,h,r,string(w[i+5])])
    pages=[]
    for g in range(5):
        i=w.index(k['TZPage'+str(g)])
        assert w[i-1]==(0x688001 if g==3 else 0x680001)
        assert rect(i+1)==[0,0,832,483]
        labels=[]
        for j in [*range(8),10]:
            pos=w.index(k[f'Zone{g}_{j}'])
            assert pos==i+5+12*len(labels) and w[pos+7]==k['P_FONT_22x26']
            x,y,h,r=rect(pos+1)
            assert [x,y-17,h,r+34]==buttons[j][:4]
            labels.append([x,y,h,r,string(w[pos+4])])
        pages.append(labels)
    return buttons,pages,menu_data,len(v),[n for n in v if n.startswith('AV/BTAudio/')]

def graphics(path):
    with zipfile.ZipFile(path) as z:
        b=z.read(ROOT+e.ART)
    assert e.digest(b)==upgrade9.stock8[e.ART]
    t,c,n,ns,base,sz=struct.unpack_from('<6I',b,20)
    assert c==5768*16 and base+sz<=len(b)
    images={}
    for i in range(t,t+c,16):
        a=n+e.word(b,i+4)
        assert n<=a<n+ns
        name=b[a:a+300].decode('utf-16le',errors='ignore').split(chr(0))[0].replace(chr(92),'/')
        off=base+e.word(b,i+8)
        size=e.word(b,i+12)
        assert base<=off<=off+size<=base+sz
        images[name]=(off,size)
    def uri(prefix):
        [(key,(i,m))]=[(key,v) for key,v in images.items() if key.startswith('mn/'+prefix)]
        return 'data:image/'+key[-3:]+';base64,'+base64.b64encode(b[i:i+m]).decode()
    return [uri('P24_bmp/P24_MN_0001.bmp'),uri('P32_bmp/P32_MN_0004.bmp')]+[uri('P08_gif/P08_MN_'+s) for s in ('0160__','0163__','0161__','0001A.gif')]

def verify(ref,path,dest):
    if not __debug__:raise RuntimeError('Assertions required')
    digest=e.digest(path.read_bytes())
    d,h=package(path,upgrade9.VER)
    old,h0=package(ref,upgrade9.VER8)
    assert h0==upgrade9.stock8
    changed=sorted(n for n in h if h[n]!=h0[n])
    assert changed==sorted([e.PLT,*VERS]),changed
    buttons,pages,menu_data,count,bt=layout(old,d)
    assets=graphics(path)
    assert upgrade9.transform(old)==d
    with e.package(ref) as (_,_,names,read), zipfile.ZipFile(path) as z:
        records={n:e.crc_record(read(n)) for n in names}
        import zlib
        for n in VERS:
            table=e.version_table(n,read(n),e.Platform(old),records,{e.PLT:d})
            e.set32(table,8,upgrade9.VER)
            if n==VERS[0]:e.set32(table,32,upgrade9.VER)
            e.set32(table,len(table)-4,zlib.crc32(table[:-4]))
            assert table==z.read(ROOT+n)
    test_rom.rom=old
    test_rom.verify(d)
    import calendar_lab, negative
    calendar_lab.verify()
    negative.verify(ref,path)
    dest.mkdir(exist_ok=True,parents=True)
    render(dest,buttons,pages,assets,digest,menu_data)
    assert digest==e.digest(path.read_bytes())
    report=dict(sha256=digest,base=e.digest(ref.read_bytes()),version=hex(upgrade9.VER),
        menu=menu_data,changed=changed,layouts=count,bluetooth=bt,buttons=buttons,pages=pages,
        sha256_by_file={n:[h0[n],h[n]] for n in sorted(h)},
        scope='PC only. Simulated OS, touch, calendar and storage. Hardware unverified.')
    (dest/'audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print('PASS PC',digest)


def render(dest,buttons,pages,assets,digest,menu_data):
    html=Path(__file__).with_name('screen.html').read_text(encoding='utf-8-sig')
    for key,val in zip(('BACKGROUND','ICON','NORMAL','SELECTED','PRESSED','RETURN','RECTS','PAGES','DIGEST'),
                       [*assets,json.dumps(buttons),json.dumps(pages),digest]):
        html=html.replace(key,val)
    html=html.replace('MENUDATA',json.dumps(menu_data))
    f=dest/'R9B.html'
    f.write_text(html,encoding='utf8')
    with sync_playwright() as pw:
        options={}
        if getattr(sys,'frozen',False):
            options['executable_path']=str(Path(sys._MEIPASS)/'renderer/chrome-headless-shell.exe')
        browser=pw.chromium.launch(**options)
        tab=browser.new_page(viewport={'width':1024,'height':800})
        tab.goto(f.resolve().as_uri())
        tab.evaluate('document.fonts.ready')
        def capture(name):
            assert tab.evaluate('[...document.querySelectorAll("button.extra")].every(e=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight)')
            tab.locator('article').screenshot(path=dest/(name+'.png'))
        for lang in (1,0):
            tab.select_option('#lang',index=lang)
            for variant in (2,1,0):
                tab.select_option('#variant',index=variant)
                capture(f"settings-{4-variant}-{lang}")
                tab.locator('[data-name^=VideoTimeDispSet]').click()
                for key in ('OFF','ON'):
                    tab.locator(f'[data-name={key}]').click()
                    assert tab.locator('button.on:visible').text_content()==key
                capture(f'video-{lang}')
                tab.locator('#return').click()
                tab.locator('[data-name=DayBtn2]').click()
                assert tab.locator('.label.on').text_content()=='UTC+7 Novosib'
                tab.locator('#return').click()
        tab.locator('[data-name=DayBtn2]').click()
        for j in (3,4,0,1,2):
            assert tab.locator('.label').all_text_contents()==[r[4] for r in pages[j]]
            assert tab.evaluate('[...document.querySelectorAll(".label")].every(e=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight)')
            tab.locator('article').screenshot(path=dest/f'page-{j+1}.png')
            tab.locator('button').nth(9).click()
        assert tab.locator('.label.on').text_content()=='UTC+7 Novosib'
        browser.close()

if __name__=='__main__':
    import tempfile
    ref,path,dest=map(Path,sys.argv[1:])
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        result=Path(tmp)/'audit'
        verify(ref,path,result)
        result.rename(dest)
