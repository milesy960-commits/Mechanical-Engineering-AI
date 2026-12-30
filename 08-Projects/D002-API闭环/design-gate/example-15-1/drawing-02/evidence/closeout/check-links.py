from pathlib import Path
import re
e=Path(__file__).resolve().parent
import concurrent.futures,subprocess
def check(arg):
 p,num,u=arg
 if u.startswith('https://github.com/'):
  status=subprocess.check_output(['curl.exe','-sSL','--retry','2','--max-time','35','-o','NUL','-w','%{http_code}',u]).decode()
 elif u.startswith('#'):status='anchor' if re.search('^#+ '+re.escape(u[1:])+r'\s*$',p.read_text(),re.M) else 'missing'
 else:
  path=(p.parent/u).resolve()
  with path.open('rb') as f: assert f.read(1)
  status='read'
 return f'{p}\t{num}\t{status}\t{u}'
jobs=[]
for p in [Path('PROJECT-ROADMAP.md'),Path('10-Documentation/指挥台.md')]:
 for i,line in enumerate(p.read_text().splitlines(),1):
  for u in re.findall(r'\]\(([^)]+)\)',line):
   assert chr(92) not in u
   jobs.append((p,i,u))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 rows=list(pool.map(check,jobs))
(e/'links.tsv').write_text('file\tline\tstatus\ttarget\n'+'\n'.join(rows)+'\n')
print(len(rows),[r for r in rows if r.split('\t')[2] not in ('read','200','anchor')])