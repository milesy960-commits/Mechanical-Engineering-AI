from pathlib import Path
import sys
import zlib,re,math
def streams(file):
 s=file.read_bytes()
 for m in re.finditer(rb'stream\r?\n',s):
  try: data=zlib.decompress(s[m.end():])
  except zlib.error:continue
  if b' cm' in data or b' l\n' in data:yield data.decode('latin1')
def scan(file,cx,cy,r):
 last=None
 num=0
 for line in ''.join(streams(file)).splitlines():
  a=line.split()
  if len(a)>6 and a[-1]=='cm':
   try:x,y=map(float,a[-3:-1])
   except ValueError:continue
  if len(a)!=3 or a[2] not in ('m','l'):continue
  try:pt=((x+float(a[0]))*25.4/72,(y+float(a[1]))*25.4/72)
  except (ValueError,UnboundLocalError):continue
  if abs(math.dist(pt,(cx,cy))-r)<.05 and pt[0]>=cx-.05:
   if last and a[2]=='l':
    length=math.dist(last,pt)
    if length>.05:
     print('chord',round(length,4),'from',tuple(round(v,3) for v in last),'to',tuple(round(v,3) for v in pt))
     num+=1
   last=pt
  else:last=None
 print('total',num)

root=Path(__file__).resolve().parents[2]
for arg in sys.argv[1:]:
 folder=root/arg
 log=(folder/'run.log').read_text('utf-8-sig')
 m=re.search(r'VIEW BEFORE .+? xy_mm=([\d.]+),([\d.]+)',log)
 import json
 shaft=json.loads((root.parent/'shaft.json').read_text('utf-8-sig'))
 slot=json.loads((root.parent/'model-02-input.json').read_text('utf-8-sig'))['keyways'][0]
 radius=slot['width_mm']/2
 cx=float(m[1])-shaft['total_length_mm']/2+slot['end_x_mm']-radius
 print(arg, 'circle center/radius mm',cx,m[2],radius)
 scan(next(folder.glob('*.pdf')),cx,float(m[2]),radius)
