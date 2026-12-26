from build_ru import *
import sys,json,universal
sys.stdout.reconfigure(encoding='utf-8')
jp=re.compile('[ぁ-ヿ一-鿿ｦ-ﾟ]')
raw=Path('ru/initDB.ice3.dat').read_bytes()
d=entries(raw)
rem={x:s[:-1] for x,s in d.items() if jp.search(s)}
lyt=universal.layout()
lo,st,end,key,data=universal.parse(lyt)
tail=lyt[end:]
labels={m.start()//2:m.group()[:-1] for m in re.finditer('[^\0\uffff]*\0',tail.decode('utf-16le'))}
tr={r[2]:r[3] for r in list(csv.reader(open('ru/catalog.csv',encoding='utf-8-sig',newline=''),delimiter=';'))[1:] if r[3]}
mt=dict(json.loads(l)for l in Path('ru/nllb.jsonl').read_text(encoding='utf8').splitlines())
pat=re.compile(r'(\x1b\[[^\]]+\]|%[-+0-9.]*[a-zA-Z%]|\r?\n)')
todo=list(dict.fromkeys([s for s in labels.values() if jp.search(s)]+list(rem.values())))
if __name__=='__main__':
 unknown=[s for s in todo if s not in tr]
 print(len(labels),len(todo),len(unknown),len(tr),len(mt))
 print(' '.join(s for s in labels.values() if jp.search(s) and s not in tr)[:950])
 print(collections.Counter(hex(v[i-1])for v in data.values()for i,x in enumerate(v)if i and x in labels and jp.search(labels[x]) and v[i-1]&65535 in (0x4800,0x0800)).most_common(35))
 print(' '.join(s for s in key if 'FONT_' in s)[:350])
 Path('ru/r6todo.json').write_text(json.dumps(unknown,ensure_ascii=False),encoding='utf8')
