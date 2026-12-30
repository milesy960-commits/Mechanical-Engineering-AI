from pathlib import Path
import json,re
e=Path(__file__).resolve().parent
d=e.parents[1]
import hashlib
rows=[];frames=[];hashes=[]
for name in ('variant','run-A','run-B'):
 run=d/'review-11'/name
 js=(e.parent/'closeout/params' if name=='variant' else d)/'drawing-parameters.json'
 spec={t['feature']:t['value'] for t in json.loads(js.read_text(encoding='utf-8-sig'))['geometric_tolerances']}
 for phase,log in [('REBUILT',run/'stages/12-PrintLayoutFix/run.log'),('REOPEN',run/'run.log')]:
  c=log.read_text(encoding='utf-8-sig')
  assert 'GEOMETRY END '+phase+' failures=0' in c and 'GEOMETRY FAIL' not in c
  values=re.findall(r'PASS FRAME_VALUE (\S+) (\S+) ([0-9.]+)',c)
  assert len(values)==7 and {f:float(y) for f,k,y in values}==spec
  frames.extend([f'{name}\t{phase}\t{f}\t{k}\t{y}' for f,k,y in values])
  labels=set(re.findall('^TEXT DIM (\\S+)',c,re.M))
  assert len(labels)==23 and c.count('PASS LANDING ')==15 and c.count('PASS DATUM ')==4 and c.count('PASS SYMMETRY ')==2
  formats=dict(re.findall(r'PASS DIM_FORMAT DIM (\S+) height_mm=(\S+ width=\S+)',c))
  assert set(formats)==labels
  for label in sorted(labels):
   rows.append(f'{name}\t{phase}\t{label}\t{formats[label]}\t{c.count("TEXT DIM "+label+" ")}\t{c.count("LINE DIM "+label+" ")}\t0')
 for p in sorted(run.glob('D002-15-1.*')):
  hashes.append(name+'\t'+p.name+'\t'+hashlib.sha256(p.read_bytes()).hexdigest())
for n,header,lines in [('frames','run phase feature type value_mm',frames),('dimensions','run phase dimension format texts lines intersections',rows),('files','run file sha256',hashes)]:
 (e/(n+'.tsv')).write_text(header.replace(' ','\t')+'\n'+'\n'.join(lines)+'\n')
print(len(rows),len(frames),len(hashes))