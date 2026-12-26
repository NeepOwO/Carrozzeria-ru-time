from build_ru import *
from compress_ru import compress,unpack
def reorder(db,mode):
 texts={x:t[:-1] for x,t in entries(db).items()}
 order=list(texts)
 if mode=='sort':order.sort(key=lambda i:texts[i])
 if mode=='group':order.sort(key=lambda i:0 if not i else 1 if texts[i].startswith('#') else 2 if texts[i].isascii() else 3)
 if mode=='bucket':order.sort(key=lambda i:0 if not i else 1 if texts[i].startswith('#') else 3 if texts[i].isascii() else 2)
 if mode=='last':order.sort(key=lambda i:texts[i].startswith('#'))
 if mode=='reverse':order.sort(key=lambda i:texts[i][::-1])
 buf=bytearray(db[:start]);offset={}
 for x in order:
  offset[x]=(len(buf)-start)//4;buf+=pack_text(texts[x])
 for i,x,n in refs(db):struct.pack_into('<I',buf,i,offset[x])
 return bytes(buf)
if __name__=='__main__':
 db=(out/'initDB.ru.layout.draft.dat').read_bytes()
 for mode in ('group','bucket','last','sort','reverse'):
  d=reorder(db,mode);print(mode,len(compress(d)),flush=True)
