"""Host reference for UTC-based paging and calendar checks. No ROM writes."""
from datetime import datetime,timedelta
from calendar import monthrange
from pathlib import Path
import json
OFFSETS=sorted(set(range(-720,841,60))|{-570,-210,210,270,330,345,390,525,570,630,765,825})
PAGES=[OFFSETS[j:j+8] for j in range(0,len(OFFSETS),8)]
def caption(n):
 h,m=divmod(abs(n),60)
 return f"UTC{'+' if n>=0 else '-'}{h:02}:{m:02}"
def tap(page,button):
 if button in [8,9]:return ((page+(1 if button==9 else -1))%len(PAGES),None)
 if not 0<=button<len(PAGES[page]):return page,None
 return page,PAGES[page][button]
def local(y,month,day,h,m,offset):
 carry,total=divmod(h*60+m+offset,1440)
 day+=carry
 if day<1:
  if month==1:month=12;y-=1
  else:month-=1
  day=monthrange(y,month)[1]
 if day>monthrange(y,month)[1]:
  day=1;month+=1
  if month==13:y+=1;month=1
 return y,month,day,total//60,total%60
def verify():
 assert local(2026,12,27,8,45,420)==(2026,12,27,15,45)
 count=0
 for i,page in enumerate(PAGES):
  assert tap(tap(i,9)[0],8)==(i,None)
  for j,zone in enumerate(page):
   assert tap(i,j)==(i,zone)
   for date in [(2026,12,27),(2026,12,31),(2027,1,1),(2028,2,28),(2028,2,29),(2028,3,1),(2100,2,28),(2100,3,1)]:
    midnight=datetime(*date)
    for minute in range(1440):
     expected=midnight+timedelta(minutes=minute+zone)
     assert local(*date,*divmod(minute,60),zone)==expected.timetuple()[:5]
     count+=1
 print(count,'calendar tests',len(OFFSETS),'zones',len(PAGES),'pages')
 for page in PAGES:print([caption(z) for z in page])

if __name__=='__main__':verify()
