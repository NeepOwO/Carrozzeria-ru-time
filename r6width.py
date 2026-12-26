from r6assets import *
def checks(lt):
 _,_,end,_,screens=universal.parse(lt)
 ns={v:k for k,v in key.items()}
 fonts={i:k for i,k in ns.items() if re.fullmatch('[PM]_FONT_[0-9]+x[0-9]+',k)}
 def fs(t):return {fonts[x]for x in t if x in fonts}
 for name,v in screens.items():
  for i,x in enumerate(v):
   if i<2 or v[i-1]&65535 not in (0x4800,0x4a00):continue
   p=end+x*4
   s=lt[p:p+1024].decode('utf-16le',errors='ignore').split(chr(0))[0]
   if not re.search('[а-яА-ЯёЁ]',s):continue
   h=next((k for k in range(i-2,0,-1)if v[k]&32768 and v[k]>>16 in (100,101,1020,1010,104,105,106,102)),None)
   if h is None:continue
   if v[h]>>16==100 and i-h>=6:
    t=screens.get(ns.get(v[h+1]))
    if not t or t[0]!=v[h+4]:continue
    prop=v[i-1]>>16
    cand=[j for j,y in enumerate(t) if y>>16==1020 and y&32768 and any(t[k]==0x8000009e and t[k+1]==prop for k in range(j+4,min(j+9,len(t)-1)))]
    if len(cand)!=1:continue
    j=cand[0];f=fs(t[j+4:j+14]) or fs(t[:t[4]//4])
   elif v[h]>>16==1020 and i-h in (5,6):
    j=h;t=v;f=fs(t[j+4:j+14])
   else:continue
   w=t[j+3]>>16;ht=t[j+3]&65535
   if not 10<=w<=832 or len(f)!=1:continue
   font=next(iter(f))
   yield (s,w,ht,font,round(width(s,font),2),name,i)
if __name__=='__main__':
 tests=list(checks(Path('ru/r6/layoutCreators.dat').read_bytes()))
 print(len(tests));print(sorted(set((s,w,h,f,x)for s,w,h,f,x,*_ in tests if x>w-4))[:55]);print([r for r in tests if 'UTC+' in r[0]][:2])
