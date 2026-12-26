from pathlib import Path
import urllib.request as u,shutil,json,hashlib
repo='JustFrederik/nllb-200-distilled-600M-ct2-int8'
rev='302d78f00e6fdb50a1064059df7c392b735e9d05'
out=Path('.mt/model');out.mkdir(exist_ok=True)
for nm in ['config.json','shared_vocabulary.txt','sentencepiece.bpe.model','model.bin']:
 p=out/nm
 with u.urlopen(f'https://huggingface.co/{repo}/resolve/{rev}/{nm}',timeout=50) as r,p.open('wb') as f:shutil.copyfileobj(r,f)
 print(nm,p.stat().st_size,flush=True)
