import sys,os,traceback,re
from pathlib import Path
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
from PyQt5.QtPrintSupport import QPrinter
import backend as b
STYLE="""
QWidget{background:transparent;color:#eff6ff;font:15px "Segoe UI"}
#canvas{background:#0d141f}
#aside{background:#111b29;border-right:1px solid #253448}
#brand{font-size:26px;font-weight:700}
#eyebrow{font-size:12px;color:#7ce6ff;font-weight:650;letter-spacing:1px}
#caption{font-size:13px;color:#9eb3cd}
#muted{color:#acbfd6}
#heading{font-size:32px;font-weight:650}
#title{font-size:19px;font-weight:600}
#good{color:#6be0bc;font-weight:600}
#amber{color:#ffd090;font-weight:600}
#bad{color:#ff9797;font-weight:600}
#step,#now,#done{font-weight:550;color:#a6bad2;padding:13px 10px;border-radius:10px}
#now{background:#133447;color:#7ee5ff;border:1px solid #2d6075}
#done{color:#71dfbd}
#card,#hero{border-radius:15px;border:1px solid #293c51;background:#14202f}
#hero{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #142b43,stop:1 #154164);border-color:#29516c}
QPushButton,QComboBox{background:#1b293b;border:1px solid #344961;border-radius:9px;padding:11px 16px;font-weight:600}
QComboBox{padding:14px}
QComboBox QAbstractItemView,QMessageBox,QDialog,QMenu,QMenu::item{background:#162233;color:white;selection-background-color:#24526a}
QPushButton:hover,QComboBox:hover{background:#253951;border-color:#5284a5}
QPushButton#primary{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #90ecff,stop:1 #5ec8fc);color:#082034;border:0;padding:13px 21px}
QPushButton#primary:hover{background:#a2efff}
QPushButton:disabled,QPushButton#primary:disabled{background:#1c2938;color:#73859a}
QPushButton#small,QPushButton#lang{padding:6px 12px;font-size:13px}
QPushButton#lang{color:#7ee4ff;background:#13394d;border-color:#377596}
QCheckBox{spacing:11px;padding:5px 0}
QCheckBox::indicator{width:19px;height:19px;border:1px solid #527492;border-radius:5px;background:#0e1726}
QCheckBox::indicator:checked{background:#61d5ff;border:4px solid #284965;width:13px;height:13px}
QProgressBar{border:0;background:#21334a;border-radius:4px;max-height:8px}
QProgressBar::chunk{background:#7ddffd;border-radius:4px}
QScrollArea{border:0}QScrollBar:vertical{background:#0d141f;width:8px}QScrollBar::handle:vertical{background:#374a60;border-radius:4px}
"""
def named(w,s):w.setObjectName(s);return w
def lay(parent,hor=False,m=0,gap=12):
    l=(QHBoxLayout if hor else QVBoxLayout)(parent)
    l.setContentsMargins(m,m,m,m);l.setSpacing(gap)
    return l
def label(text,style='',wrap=False):
    a=named(QLabel(),style);a.setTextFormat(Qt.PlainText);a.setText(text);a.setWordWrap(wrap)
    return a
def btn(text,fn,style=''):
    p=named(QPushButton(text),style);p.setCursor(Qt.PointingHandCursor);p.clicked.connect(lambda _:fn());return p
def add(l,*items):
    for w in items:
        if w is None:l.addStretch()
        elif isinstance(w,int):l.addSpacing(w)
        elif isinstance(w,QLayout):l.addLayout(w)
        else:l.addWidget(w)
def row(*items):
    r=lay(None,True);add(r,*items);return r
def card(*items,style='card'):
    f=named(QFrame(),style);l=lay(f,m=21,gap=13);add(l,*items);return f
class Task(QThread):
    def __init__(self,fn):
        super().__init__();self.fn=fn;self.error=None
    def run(self):
        try:self.value=self.fn()
        except Exception as ex:self.error=ex;self.trace=traceback.format_exc()
class Wizard(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle('Carrozzeria RU Time   ·   R9B')
        self.prefs=QSettings('Carrozzeria','RU-Time')
        self.en=self.prefs.value('lang','RU')=='EN'
        self.work=Path(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation))/'Carrozzeria'
        self.resize(1190,785);self.setMinimumSize(900,600)
        self.resize(self.size().boundedTo(QApplication.primaryScreen().availableGeometry().size() - QSize(16,54)))
        self.mode='start';self.key=None;self.busy=False;self.pic=None;self.bundle=None;self.info=None
        self.v={};self.error='';self.report=None;self.timer=QTimer(self);self.timer.timeout.connect(self.poll)
        if '--check-app' in sys.argv:self.draw()
        else:self.refresh();self.timer.start(1900)
    def t(self,ru,en):return en if self.en else ru
    def language(self,en):
        self.en=en;self.prefs.setValue('lang','EN' if en else 'RU');self.draw()
    def closeEvent(self,ev):
        if self.busy:ev.ignore()
    def job(self,fn,then,ru,en):
        self.busy=True;self.status=(ru,en);self.draw()
        self.thread=Task(fn)
        def finish():
            self.busy=False
            if self.thread.error:
                self.error=str(self.thread.error);self.mode='error';self.draw()
            else:then(self.thread.value)
        self.thread.finished.connect(finish);self.thread.start()
    def poll(self):
        try:self.check_drives()
        except OSError:pass
    def check_drives(self):
        if self.busy or QApplication.activeModalWidget():return
        v=b.volumes()
        if {d:q[:3] for d,q in self.v.items()}!={d:q[:3] for d,q in v.items()}:
            self.refresh()
        elif self.mode=='take' and self.key and self.key[0] in v:
            p=Path(self.key[0])/'NAVIVUP'
            if p.is_dir() and not b.blockedpath(p) and any(p.iterdir()):self.open(p)
    def refresh(self):
        try:self.refresh_usb()
        except OSError as ex:
            self.error=str(ex);self.go('error')
    def refresh_usb(self):
        self.v=b.volumes()
        if not self.key or self.key[0] not in self.v or self.v[self.key[0]][0]!=self.key[1]:
            self.key=next(((d,x[0]) for d,x in self.v.items()),None) if len(self.v)==1 else None
        if self.mode in ('start','take') and self.key:
            p=Path(self.key[0])/'NAVIVUP'
            if p.is_dir() and not b.blockedpath(p) and any(p.iterdir()):return self.open(p)
        self.draw()
    def select(self,d):
        self.key=(d,self.v[d][0]) if d else None
        self.refresh()
    def drives(self):
        c=QComboBox()
        c.addItem(self.t('Выберите флешку','Select a USB drive') if self.v else self.t('Подключите флешку к ПК','Connect a USB drive'),None)
        for d,(serial,name,fs,free) in self.v.items():
            c.addItem(f'{name}   ({d[:2]})    ·    {fs}    ·    {free/1024**3:.1f} '+self.t('ГБ свободно','GB free'),d)
            if self.key==(d,serial):c.setCurrentIndex(c.count()-1)
        c.activated.connect(lambda i:self.select(c.itemData(i)))
        c.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        return row(c,btn('↻  '+self.t('Обновить','Refresh'),self.refresh))
    def go(self,mode):
        self.mode=mode;self.draw()
    def start(self):
        self.mode='start';self.info=self.bundle=self.pic=self.report=None;self.key=None;self.v=b.volumes();self.draw()
    def choose(self,folder=False):
        a=QFileDialog.getExistingDirectory(self,'NAVIVUP') if folder else QFileDialog.getOpenFileName(self,'ZIP','','ZIP (*.zip)')[0]
        if a:self.open(Path(a))
    def open(self,src):
        self.src=src;self.info=self.bundle=self.pic=self.report=None
        self.mode='scan'
        def done(info):
            self.info=info;self.report=info;self.go('match')
        self.job(lambda:b.analyze(src),done,'Сверяю версии, модули, шрифты и контрольные суммы…','Checking versions, modules, fonts and checksums…')
    def build(self):
        self.job(lambda:b.build(self.src,self.info,self.work,self.pic),self.built,'Сохраняю копию, собираю прошивку и проверяю файлы…','Backing up the original, building firmware and verifying files…')
    def built(self,result):
        self.bundle=result;self.mode='write';self.refresh()
    def confirm(self,text):
        return QMessageBox.question(self,'Carrozzeria',text+'\n\n'+self.warning(),QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes
    def warning(self):return self.t('Всё делаете на свой страх и риск. Автор ответственности не несёт.','Proceed at your own risk. The author accepts no liability.')
    def write(self):
        if self.confirm(self.t('Записать обновление на ','Write update to ')+self.key[0]+'?\n'+self.t('Текущая папка NAVIVUP будет переименована.','The current NAVIVUP folder will be renamed.')):
            self.job(lambda:b.write_usb(self.key,self.bundle,self.info),lambda _:self.go('end'),'Записываю и сверяю USB. Не извлекайте флешку.','Writing and verifying USB. Do not remove the drive.')
    def prepare(self):
        if self.confirm(self.t('Создать пустую папку NAVIVUP на ','Create an empty NAVIVUP folder on ')+self.key[0]+'?'):
            self.job(lambda:b.prepare(self.key),lambda _:self.go('take'),'Проверяю флешку…','Checking drive…')
    def picture(self,sd=False):
        s=QFileDialog.getOpenFileName(self,'PNG / JPEG / BMP','','PNG / JPEG / BMP (*.png *.jpg *.jpeg *.bmp)')[0]
        if not s:return
        img=QImage(s)
        if img.isNull():return QMessageBox.warning(self,'Carrozzeria',self.t('Ошибка изображения','Invalid image'))
        if sd:
            dst=QFileDialog.getExistingDirectory(self,self.t('Папка для OPENING.jpg','Folder for OPENING.jpg'))
            if not dst:return
            f=Path(dst)/'OPENING.jpg'
            mat=QImage(832,483,QImage.Format_RGB32);mat.fill(Qt.black)
            p=QPainter(mat);small=img.scaled(mat.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation);p.drawImage((832-small.width())//2,(483-small.height())//2,small);p.end()
            if f.exists() or not mat.save(str(f),'JPEG',96):return QMessageBox.warning(self,'OPENING.jpg',self.t('Файл уже есть или запись невозможна.','File already exists or cannot be saved.'))
            QMessageBox.information(self,'AVIC-RZ501',str(f)+'\n'+self.sdguide())
        else:self.pic=Path(s);self.draw()
    def sdguide(self):
        return self.t('RZ501. Скопируйте OPENING.jpg в корень SD. Вставьте SD. Настройки → Система → Прочие → Заставка. Подтвердите импорт. Если установлена R8 с наложением, сначала обновите до R9B.','RZ501. Place OPENING.jpg in the root of an SD card. Insert SD. Settings → System → Other → Opening screen. Confirm import. If R8 has an overlay, update to R9B first.')
    def guide(self):
        if self.mode=='end':
            return self.t('Установка прошивки','Install firmware'),[
            self.t('Безопасно извлеките флешку. Сверьте модель и версию перед подключением.','Safely eject USB. Check model and version before connecting.'),
            self.t('На стоянке обеспечьте стабильное питание. После загрузки магнитолы вставьте USB. Установка может начаться сразу.','Park and maintain stable power. Insert USB after startup. Installation may begin automatically.'),
            self.t('Следуйте подсказкам. До завершения не отключайте питание и не вынимайте USB.','Follow the prompts. Keep power on and leave USB connected until finished.'),
            self.t('Japanese — русский, English — английский. Настройки → Система → Прочие → Часовой пояс. Проверьте карту, Bluetooth, время и возврат из больших часов.','Japanese selects Russian, English selects English. Settings → System → Other → Time zone. Test the map, Bluetooth, time and returning from the large clock.')]
        return self.t('Снятие копии • серия AVIC-RZ','Read firmware • AVIC-RZ family'),[
        self.t('Используйте FAT32 с пустой NAVIVUP. На стоянке подключите USB. При отличиях меню или запуске обновления не продолжайте эти шаги.','Use FAT32 with an empty NAVIVUP folder. Park and insert USB. Stop following these steps if menus differ or an update starts.'),
        self.t('Удерживая NAVI, трижды нажмите пару → ←. Отпустите NAVI. Дождитесь TESTMODE.','Hold NAVI, press the pair → ← three times, release NAVI and wait for TESTMODE.'),
        self.t('10. Program forced write → страница 2 из 3 → только 3. Take out program. Не выбирайте другие операции.','10. Program forced write → page 2 of 3 → only 3. Take out program. Do not use any other operation.'),
        self.t('Destination → USB → MENU. Во время NOW COPYING не трогайте питание и USB. Дождитесь HIT ANY KEY.','Destination → USB → MENU. Keep power and USB connected during NOW COPYING. Wait for HIT ANY KEY.'),
        self.t('После окончания верните USB на ПК. Мастер проверит содержимое NAVIVUP.','After copying, reconnect USB to the PC to scan NAVIVUP.')]
    def pdf(self):
        title,lines=self.guide()
        s=QFileDialog.getSaveFileName(self,title,'Carrozzeria-'+self.mode+'.pdf','PDF (*.pdf)')[0]
        if not s:return
        printer=QPrinter();printer.setOutputFormat(QPrinter.PdfFormat);printer.setOutputFileName(s)
        doc=QTextDocument();doc.setHtml('<h1>Carrozzeria RU Time</h1><h2>'+title+'</h2><ol>'+''.join('<li style="margin-bottom:18px">'+x+'</li>'for x in lines)+'</ol><b>'+self.warning()+'</b>')
        doc.print_(printer)
    def save_report(self):
        s=QFileDialog.getSaveFileName(self,'JSON','Carrozzeria-report.json','JSON (*.json)')[0]
        if s:Path(s).write_text(b.json.dumps(self.report,indent=2,ensure_ascii=False),encoding='utf8')
    def help(self):
        QMessageBox.information(self,'Carrozzeria RU Time',self.t('Выберите FAT32 для снятия копии или откройте исходный ZIP / NAVIVUP. Подключённые флешки проверяются автоматически. Для неизвестных моделей доступна проверка адаптации. Исходники сохраняются в ','Select FAT32 to read firmware, or open a stock ZIP / NAVIVUP. USB drives are checked automatically. Unknown models can be tested for compatibility. Backups are saved in ')+str(self.work)+'\n\n'+self.sdguide()+'\n\n'+self.warning())
    def explain(self,error):
        t=self.t
        errors={
        'device':t('Носитель отключён или заменён. Выберите его заново.','The drive was disconnected or changed. Select it again.'),
        'unsafe':t('Небезопасный путь или ссылка. Проверьте папку NAVIVUP.','Unsafe path or link. Check NAVIVUP.'),
        'changed':t('Файлы изменились или не прошли проверку. Не устанавливайте этот пакет.','Files changed or verification failed. Do not install this package.'),
        'other':t('На флешке другая прошивка. Возьмите пустую флешку FAT32.','Another package is present. Use a blank FAT32 drive.'),
        'space':t('Недостаточно места. Требуется 1 ГБ для снятия, 3 ГБ для сборки на ПК.','Insufficient space. Allow 1 GB for backup and 3 GB for a PC build.'),
        'fat':t('Нужен накопитель FAT32. Данные не удалялись.','Use a FAT32 drive. No files were removed.'),
        'extra':t('На USB найдены сторонние файлы обновления или сервисного режима. Возьмите чистый носитель.','Other update or service files detected. Use a clean drive.'),
        'notempty':t('NAVIVUP уже содержит файлы. Сначала проверьте их.','NAVIVUP already contains files. Inspect them first.')}
        if error in errors:return errors[error]
        if self.en and re.search('[а-яА-Я]',error):
            if 'PRG' in error:return 'Check the platform file, PRG header and checksum in NAVIVUP.'
            if 'VER' in error:return 'Invalid version table or file checksum. Check the original package.'
            return 'The package failed verification. Check compatibility, paths and source file integrity.'
        return error[:260]
    def draw(self):
        t=self.t
        n=dict(start=1,take=2,scan=3,match=3,check=3,adapt=4,write=5,end=6,error=3)[self.mode]
        frame=named(QWidget(),'canvas');self.setCentralWidget(frame)
        layout=lay(frame,True,gap=0)
        side=named(QFrame(),'aside');side.setFixedWidth(245)
        s=lay(side,m=19,gap=6)
        add(s,10,label('Carrozzeria','brand'),label('RU TIME   /   R9B','eyebrow'),29,label(t('ЭТАПЫ ОБНОВЛЕНИЯ','UPDATE STEPS'),'caption'),9)
        for i,k in enumerate(t(['Флешка','Снятие прошивки','Совместимость','Адаптация','Запись на USB','Установка'],['USB drive','Read firmware','Compatibility','Adapt firmware','Write to USB','Installation']),1):
            add(s,label(('✓' if i<n else str(i).zfill(2))+'     '+k,'now' if i==n else 'done' if i<n else 'step'))
        add(s,None,label(t('⚠   Важно','⚠   Important'),'amber'),label(self.warning(),'caption',True),5)
        layout.addWidget(side)
        main=lay(None,m=28,gap=16);layout.addLayout(main,1)
        add(main,row(label(t('ШАГ ','STEP ')+f'0{n} / 06','eyebrow'),None,btn('RU',lambda:self.language(False),'small' if self.en else 'lang'),btn('EN',lambda:self.language(True),'lang' if self.en else 'small'),btn(t('Справка','Help'),self.help,'small')))
        scroll=QScrollArea();scroll.setWidgetResizable(True);content=QWidget();scroll.setWidget(content)
        body=lay(content,gap=15);body.setAlignment(Qt.AlignTop);main.addWidget(scroll,1)
        nav=row(None);main.addLayout(nav)
        def title(a,d):add(body,label(a,'heading',True),label(d,'muted',True))
        def para(text):return label(text,'muted',True)
        def action(text,fn,ok=True):
            z=btn(text+'   →',fn,'primary');z.setEnabled(ok);add(nav,z);return z
        def back(fn):nav.insertWidget(0,btn(t('←   Назад','←   Back'),fn))
        def hero(head,txt):
            pic=QLabel();pix=QPixmap(str(self.pic or b.base/'radio.png'))
            pic.setPixmap(pix.scaled(275,164,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            txts=lay(None,gap=10)
            add(txts,label('PIONEER   /   AVIC','eyebrow'),label(head,'title',True),para(txt))
            return card(row(txts,None,pic),style='hero')
        if self.busy:
            title(t('Подождите','Please wait'),t(*self.status))
            bar=QProgressBar();bar.setRange(0,0);add(body,20,bar)
            return
        if self.mode=='start':
            title(t('Выберите флешку','Choose a USB drive'),t('Подключите USB или откройте заводскую копию на компьютере.','Connect a USB drive or open a stock backup on your PC.'))
            add(body,self.drives(),hero(t('Прошивка не найдена','No firmware found') if self.key else t('Подготовка USB','USB preparation'),t('Для снятия копии нужна флешка FAT32. Мастер создаст пустую папку NAVIVUP без форматирования.','Use a FAT32 USB drive. The wizard creates an empty NAVIVUP folder without formatting.')),para(t('Модели нет в списке? Можно попробовать адаптацию. Сначала снимите копию или откройте исходный пакет.','Model not listed? You can try adapting it. First read the firmware or open a stock package.')),row(btn(t('Заставка RZ501 для SD','RZ501 image for SD'),lambda:self.picture(True),'small'),None))
            add(nav,btn('ZIP',self.choose),btn(t('Папка','Folder'),lambda:self.choose(True)))
            action(t('Подготовить USB','Prepare USB'),self.prepare,bool(self.key))
        elif self.mode in ('take','end'):
            heading,lines=self.guide()
            title(heading,t('USB готов. Сохраните инструкцию, чтобы открыть её без интернета.','USB ready. Save this guide to read it offline.'))
            if self.mode=='end':add(body,label(t('Сверено файлов: ','Files verified: ')+str(self.bundle[2]),'good'))
            add(body,card(*(row(label(f'0{i}','eyebrow'),para(x)) for i,x in enumerate(lines,1))))
            back(self.start);add(nav,btn(t('Сохранить PDF','Save PDF'),self.pdf))
            action(t('Готово','Finish') if self.mode=='end' else t('Проверить USB','Check USB'),self.start if self.mode=='end' else self.refresh)
        elif self.mode in ('match','check'):
            i=self.info;kind=i['kind'];model=i.get('model','')
            exact=kind=='stock';unknown=kind=='unknown';test=self.mode=='check'
            bad='blocked' in i
            title(t('Проверка совместимости','Compatibility check'),str(self.src))
            m=i['profiles'][model]['model'].split(' · ')[0] if model else t('Модель не определена','Unknown model')
            cur=t('Заводская копия','Factory package') if exact else t('Источник не подтверждён','Unconfirmed origin') if unknown else t('R8 с дополнительной заставкой','R8 with an overlay') if kind=='custom' else 'Carrozzeria '+kind
            add(body,card(label(m,'title'),row(para(cur),None,label(i['version'],'eyebrow')),row(para(t('Проверено файлов','Files checked')),None,label(str(len(i['files'])),'good'))))
            back(self.start);add(nav,btn(t('Отчёт','Report'),self.save_report))
            if exact or i['target']=='R9B' or (unknown and test and not bad):
                reason=t('Файлы совпали с заводской версией.','Stock file hashes match.') if exact else t('Экспериментальная сборка только на ПК. Нужен стенд с возможностью восстановления.','Experimental PC build only. Test on a bench with recovery available.')
                if not exact and i['target']=='R9B':
                    reason=t('Мастер сверит R8 и соберёт R9B без второго слоя заставки. Сохраните исходный заводской комплект отдельно.','The wizard will check R8 and build R9B without the overlay. Keep your original factory backup separately.')
                if model=='09':reason+=t(' Общий пакет. По нему нельзя определить точную модель.',' Shared package. Exact model cannot be identified.')
                add(body,card(label(t('Доступна адаптация','Adaptation available')+'   →   '+i['output_version'],'good'),para(reason)))
                agree=QCheckBox(t('Сверил модель и версию на магнитоле','I checked the model and version on the unit') if exact or i['target']=='R9B' else t('Понимаю риск экспериментальной сборки','I understand this is experimental'))
                add(body,agree)
                z=action(t('Настроить ','Configure ')+i['target'],lambda:self.go('adapt'),False);agree.toggled.connect(z.setEnabled)
            elif unknown:
                if bad and test:
                    close=min(i['profiles'].values(),key=lambda s:len(s['different']))
                    add(body,card(label(t('Версия не поддерживается','Unsupported version'),'bad'),para(self.explain(i['blocked'])),para(t('Отличия: ','Differences: ')+', '.join(close['different'][:6]))))
                    action(t('Другая копия','Other backup'),self.start)
                else:
                    add(body,card(label(t('Модели нет в списке','Model not listed'),'amber'),para(t('Можно попробовать адаптировать прошивку. Мастер проверит код, ресурсы и шрифты. На USB ничего не записывается.','You can try adapting this firmware. The wizard checks code, resources and fonts without writing to USB.'))))
                    action(t('Проверить адаптацию','Check compatibility'),lambda:self.go('check'))
            else:
                add(body,card(label(t('Обновление уже подготовлено','Update already present'),'amber'),para(t('Не подключайте USB для снятия копии. Для повторной адаптации нужна заводская прошивка.','Do not use this drive to read firmware. Open the original stock package to rebuild.'))))
                action(t('Открыть исходник','Open original'),self.start)
        elif self.mode=='adapt':
            target=self.info['target']
            title(t('Адаптация прошивки','Adapt firmware'),self.info['matches'][0]+'   →   '+self.info['output_version'])
            desc=t('39 смещений UTC на 5 страницах. «Часовой пояс» под «Заставкой», «Часы на видео» отдельно. R9B для RZ501 проверена только на ПК.','39 UTC offsets on 5 pages. Time zone below Startup image, separate Video clock controls. R9B for RZ501 is PC-tested only.') if target=='R9B' else t('11 часовых поясов, большие часы по касанию.','11 time zones and full-screen clock.')
            add(body,hero(t('Русский и English','Russian and English'),desc),label(t('Одна заставка при запуске','One startup screen'),'title'))
            if target=='R9B':
                add(body,para(t('Второго слоя в R9B нет. Для своей заставки сохраните OPENING.jpg на SD и импортируйте в настройках магнитолы. В ZIP картинка не встраивается.','R9B has no overlay. Save OPENING.jpg to SD and import it in the unit settings. The picture is separate from the ZIP.')),row(btn(t('Подготовить JPEG для SD','Export JPEG for SD'),lambda:self.picture(True)),None))
            else:add(body,para(t('В сборке остаётся штатная графика.','The build keeps the original graphics.')))
            add(body,label(str(self.work),'caption',True))
            back(lambda:self.go('match' if self.info['kind']!='unknown' else 'check'))
            action(t('Адаптировать прошивку','Adapt firmware'),self.build)
        elif self.mode=='write':
            title(t('Запись на флешку','Write to USB'),self.bundle[0].name+'   ·   '+self.info['output_version'])
            add(body,self.drives(),card(label(t('Входной пакет сохранён и проверен','Input package saved and verified'),'good'),para(str(self.bundle[0].parent)),label(t('Установка может начаться автоматически','Installation may start automatically'),'amber',True),para(t('Сверьте модель. Предыдущая папка NAVIVUP будет переименована. Несовместимая прошивка может вывести магнитолу из строя.','Check your model. The old NAVIVUP folder will be renamed. Incompatible firmware may disable your unit.'))))
            add(nav,btn(t('Открыть папку','Open folder'),lambda:os.startfile(self.bundle[0].parent)))
            back(self.start)
            if self.info['kind']=='stock' or self.info['target']=='R9B':
                consent=QCheckBox(t('Действую на свой страх и риск','I proceed at my own risk'));add(body,consent)
                z=action(t('Записать на USB','Write to USB'),self.write,False);consent.toggled.connect(lambda x:z.setEnabled(x and bool(self.key)))
            else:add(body,para(t('Экспериментальный ZIP сохранён. Запись отключена.','Experimental ZIP saved. USB writing disabled.')))
        else:
            title(t('Операция остановлена','Operation stopped'),self.explain(self.error))
            add(body,card(para(t('Не устанавливайте непроверенный пакет. Проверьте исходную копию и флешку.','Do not install an unverified package. Check the source and drive.'))))
            if self.bundle:add(nav,btn(t('К записи','Retry'),lambda:self.go('write')))
            action(t('В начало','Home'),self.start)
    def reset_pic(self):
        self.pic=None;self.draw()
def failure(tp,err,tb):
    if QApplication.instance():
        QMessageBox.warning(None,'Carrozzeria',str(err)[:320])
    else:sys.__excepthook__(tp,err,tb)
if __name__=='__main__':
    if '--check-build' in sys.argv:
        # Exercise the same backend without enumerating or writing USB drives.
        work=Path(sys.argv[3])
        work.mkdir(parents=True,exist_ok=False)
        try:
            src=Path(sys.argv[2])
            info=b.analyze(src)
            assert info['target']=='R9B'
            out,digest,n,backup=b.build(src,info,work,None)
            assert digest==b.R9B_SHA and n==56 and b.analyze(out)['kind']=='R9B'
            (work/'PASS.txt').write_text(info['kind']+' '+digest)
        except Exception:
            (work/'FAIL.txt').write_text(traceback.format_exc(),encoding='utf8')
            sys.exit(1)
        sys.exit(0)
    if '--check-app' not in sys.argv:sys.excepthook=failure
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app=QApplication(sys.argv);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    w=Wizard()
    if '--check-app' in sys.argv:
        w.setAttribute(Qt.WA_DontShowOnScreen)
        w.show();app.processEvents()
        assert len(b.e.load_catalog())==3 and not QPixmap(str(b.base/'radio.png')).isNull()
        for en in (True,False):
            w.en=en;w.draw();app.processEvents()
            assert w.grab().width()>=900
        sys.exit(0)
    w.show();sys.exit(app.exec_())
