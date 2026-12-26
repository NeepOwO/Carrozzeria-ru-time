from ru6data import *
import unicodedata as ud
def norm(t):return ud.normalize('NFKC',t)
manual=dict(zip([s for s in todo if s not in tr and s in labels.values()],Path('ru/r6layout.txt').read_text(encoding='utf-8-sig').strip().replace('\n','|').split('|'),strict=True))
fixed=tr|manual
def kana(t):return bool(re.fullmatch('[ぁ-んァ-ヺー゙゚]{1,3}',norm(t))) and t not in ('かな','する','エリア','カナ','ソース','スズキ','ハープ','ブザー','ホンダ','マツダ')
short=[s for s in rem.values() if s not in fixed and len(s)<=4 and not kana(s) and not s.endswith('語') and not re.search('[0-9%]',s)]
if __name__=='__main__':print('|'.join(str(i)+' '+s for i,s in enumerate(short)))
def words(n):return Path('ru/r6'+n+'.txt').read_text(encoding='utf-8-sig').strip().replace('\n','|').replace('\\n','\n').split('|')
fixed.update(zip(short,words('short'),strict=True))
fixed.update(zip([s for s in rem.values() if s.endswith('語')],words('lang')[0].replace('Язык_меню','Язык_меню').split(),strict=True))
fixed.update(zip([s for s in rem.values() if '%' in s],words('fmt'),strict=True))
fixed['メニュー言語']='Язык меню'
fmt=lambda t: re.findall(r'%[-+0-9.]*[a-zA-Z%]',t)
for t,r in fixed.items():
 if fmt(t)!=fmt(r):print(t,fmt(t),r,fmt(r))
other=[s for s in todo if s not in fixed and not kana(s)]
for i,(t,r) in enumerate(zip(other,words('all'),strict=True)):
 codes=re.findall(r'\x1b\[[^\]]+\]',t)
 if codes:
  assert len(codes)==1
  if i<8:r=codes[0]+' '+r
  elif i in (307,308):r+=(' Запись остановится.' if i==308 else '')+'\nЗначок обновления: '+codes[0]
  else:r+=codes[0]
 for err in re.findall('N[0-9A-F]{7,}',t):r+=' '+err
 fixed[t]=r
assert all(t in fixed or kana(t) for t in todo)
