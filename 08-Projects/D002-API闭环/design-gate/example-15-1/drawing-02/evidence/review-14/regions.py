from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
for name in sys.argv[1:]:
    pdf = here.parents[1]/'review-14'/name/'D002-15-1.pdf'
    dest = here/name
    dest.mkdir(exist_ok=True)
    for key, (x,y,r,t) in {
        'technical':(30,326,170,385), 'finish':(125,195,185,305),
        'hole':(487,257,581,315), 'general':(480,57,578,103),
        'E':(90,69,205,150), 'F':(212,69,343,150), 'left':(40,163,136,310)
    }.items():
        subprocess.run(['pdftoppm','-singlefile','-png','-r','203.2',
            '-x',str(x*8),'-y',str((420-t)*8),'-W',str((r-x)*8),
            '-H',str((t-y)*8),pdf,dest/key],check=True)
