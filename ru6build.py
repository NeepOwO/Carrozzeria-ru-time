from ru6words import *
for line in Path('ru/refine6.jsonl').read_text(encoding='utf8').splitlines():
 t,r=json.loads(line)
 if not re.search('не могу|не знаю|не понимаю|не уверен|сказать|что это|Наваль|не будет|просто|Я |это так|не так|Что вы|не надо|Вы можете|должны|не нужно|не хочу',r):mt[t]=r
def phrase(p):
 if not jp.search(p):return p
 if p in fixed:return fixed[p]
 if re.fullmatch(r'\(\d/\dページ\)',p):return p.replace('ページ','')
 r=mt[p].strip().removeprefix('- ').replace('Я переключаю','Переключить').replace('Я установил','Установлено').replace('Мы не можем','Не удаётся')
 if len(p)<15:r=r.rstrip('.')
 return r.replace('%','％')
def translate(t):
 if t in fixed:return fixed[t]
 if kana(t):return t
 return ''.join(phrase(p) if not i%2 else p for i,p in enumerate(pat.split(t)))
def database():
 buf=bytearray(raw[:start])
 shorts=[1296+2*i for i in range(14720)]+[1389820+i*8+j for i in range(92) for j in (4,6)]
 early={struct.unpack_from('<H',raw,i)[0]for i in shorts}
 txt={k:translate(v[:-1]) if k in rem else v[:-1] for k,v in d.items()}
 for x,t in rem.items():
  assert fmt(txt[x])==fmt(t) and txt[x].strip(),(x,t,txt[x])
 idx={};new={}
 for x in sorted(d,key=lambda i:(i not in early,txt[i])):
  s=txt[x]
  if s not in idx:
   idx[s]=(len(buf)-start)//4
   buf+=pack_text(s)
  new[x]=idx[s]
 assert new[0]==0
 for i in shorts:struct.pack_into('<H',buf,i,new[struct.unpack_from('<H',raw,i)[0]])
 for i,x,n in refs(raw):struct.pack_into('<I',buf,i,new[x])
 val=entries(buf)
 assert all(val[struct.unpack_from('<I',buf,i)[0]][:-1]==txt[x] for i,x,n in refs(raw))
 return bytes(buf)
if __name__=='__main__':
 import universal
 buf=database()
 print('DB',len(buf),len(universal.compress(buf)))
 print('bad',sum(bool(re.search('Я |не могу|не знаю|Наваль|не понимаю|это так|не так|не хочу|сказать|не уверен',translate(t)))for t in other))
