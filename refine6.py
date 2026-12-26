from pathlib import Path
import ctranslate2 as ct,sentencepiece as sp,csv,re,json,time,unicodedata
model=ct.Translator('.mt/model',device='cpu',compute_type='int8',intra_threads=6)
tok=sp.SentencePieceProcessor(model_file='.mt/model/sentencepiece.bpe.model')
rows=list(csv.reader(open('ru/catalog.csv',encoding='utf-8-sig',newline=''),delimiter=';'))[1:]
pat=re.compile(r'(\x1b\[[^\]]+\]|%[-+0-9.]*[a-zA-Z%]|\r?\n)')
def split(t):
 return pat.split(t)
def skip(t):
 return bool(re.fullmatch('[ぁ-ヿ]{1,2}',t))
parts={p for t in json.loads(Path('ru/r6todo.json').read_text(encoding='utf8')) for p in split(t)[::2] if re.search('[ぁ-ヿ一-鿿ｦ-ﾟ]',p)}
cache=Path('ru/nllb.jsonl')
done=dict(json.loads(l) for l in cache.read_text(encoding='utf8').splitlines()) if cache.exists() else {}
items=sorted([(t,['jpn_Jpan']+tok.encode(unicodedata.normalize('NFKC',t),out_type=str)+['</s>']) for t in parts if t in done and len(t)>3 and (len(done[t])>3*len(t) or re.search("не могу|не знаю|не понимаю|не уверен|сказать|что это|Наваль|не будет|просто|Я |это так|не так|Что вы|не надо|Вы можете|должны|не нужно|не хочу",done[t]))],key=lambda x:len(x[1]))
print(len(items))
start=time.time()
with Path('ru/refine6.jsonl').open('a',encoding='utf8') as f:
 for i in range(0,len(items),32):
  batch=items[i:i+32]
  output=model.translate_batch([x for _,x in batch],target_prefix=[['rus_Cyrl']]*len(batch),beam_size=4,max_decoding_length=min(200,2*len(batch[-1][1])+10),no_repeat_ngram_size=4)
  for (t,_),res in zip(batch,output):
   r=tok.decode(res.hypotheses[0][1:])
   f.write(json.dumps([t,r],ensure_ascii=False)+'\n')
  f.flush()
  if i%256==0:print(i,round(time.time()-start),flush=True)
print('done',time.time()-start)
