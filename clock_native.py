"""Read-only inspection of a copied TimeSetting.dat and RZ501 dispatch tables."""
from clock_trace import *
from universal import zones
def parse_copy(raw):
 if len(raw)!=20:raise ValueError('Expected 20 bytes')
 fields=raw.partition(bytes(1))[0]
 if not re.fullmatch(rb'[01]&-?[0-9]+&-?[0-9]+&[01]',fields):raise ValueError('Unknown format')
 return tuple(map(int,fields.split(b'&')))
def first_value(table,base,index):
 p=base+struct.unpack_from('<H',rom,table+2*index)[0]
 if p==53902974:p=53902874
 if p==53903026:p=53902876
 width={9:2,13:4}[rom[p+1]>>4]
 q=p//width*width+4+rom[p]*width
 return int.from_bytes(rom[q:q+width],'little',signed=True)
def verify_tables():
 rows=['City | UTC | R3 input | TimeSetting input | first constant in seconds (before region adjustment)']
 for h,idx in enumerate([22,21,19,17,14,12,11,9,7,5,3],2):
  old=25-2*h
  assert first_value(62307576,53871872,old-1)==first_value(62321904,53902888,idx)==3600*h
  for flag in (0,1):
   for adjust in (-3600,0,3600):
    data=f'{flag}&{3600*h}&{adjust}&0'.encode().ljust(20,bytes(1))
    assert parse_copy(data)==(flag,3600*h,adjust,0)
  rows.append(f'{zones[h-2]} | +{h} | {old} | {idx+2} | {3600*h}')
 assert u(rom,62320808+76)==53902836-cb
 assert u(rom,62320808+60)==53922092-cb
 assert names[0xe108e8].startswith('?SetUserTimeOffset')
 assert names[0xe10d18].startswith('?PostChartEvent')
 rows.extend(['','Offline R4 analysis. Not verified on device.','53872254: low-level SetUserTimeOffset used from R3, no UI event here.','53922092: update event type 2 goes to 53919252; request path 53853792 requires service at +116.','53919418: previous user offset + new zone - previous zone.','53919462 and 53919500: TimeZoneOffsetChanged and PRESENT_TIME_UPDATED_EVENT.','53919488: update service field +28. Region 6 adds 10800, region 7 subtracts 25200 in converter.','TimeSetting.dat: 20 bytes, inferred ASCII fields +23 & +28 & +32 & +40. 66 synthetic read tests.','TIMEZONE_OFFSET.dat: flag handled by CreateFlagFile and DeleteFlagFile. No edits.'])
 Path('analysis/clock-native.txt').write_text('\n'.join(rows),encoding='utf-8-sig')
 print(*rows[:12],sep='\n')
if __name__=='__main__':
 verify_tables()
 if len(sys.argv)>1:print(parse_copy(Path(sys.argv[1]).read_bytes()))
