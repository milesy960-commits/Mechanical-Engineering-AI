"""Exercise the full pre-export process, including non-section references."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
checker=Path("01-SolidWorks/shaft-views/check_annotations.py")
sys.path.insert(0,str(checker.parent))
from check_annotations import leader_pairs

for a,b in [((0.,-.01),(0.,.01)), ((0.,0.),(.02,0.)), ((.01,0.),(.01,.01))]:
    assert list(leader_pairs([("one",(-.01,0.),(.01,0.)),("two",a,b)]))
assert not list(leader_pairs([("one",(-.01,0.),(.01,0.)),("two",(0.,.001),(.01,.001))]))

source=here/"c266756/primary"
for problem in ("shelf","symbol"):
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        for filename in ("plan.json","saved.json","reopened.json"):
            data=json.loads((source/filename).read_text("utf8"))
            if filename=="reopened.json":
                main=[row for row in data["rows"] if row["view"]==1]
                frame=next(row for row in main if row["kind"]=="frame")
                mark=next(row for row in main if row["kind"]=="ra")
                shelf=mark["leader"]
                # Extend the main-view frame path through another mark, preserving its tip.
                if problem=="shelf":
                    x=(shelf[0]+shelf[3])/2
                    y=shelf[1]
                else:
                    box=mark["text"][0]
                    x,y=(box[0]+box[2])/2,(box[1]+box[3])/2
                frame["leader"]=[x,y+.002,0,x,y-.002,0]+frame["leader"]
            (work/filename).write_text(json.dumps(data),"utf8")
        result=subprocess.run([sys.executable,"-B","-X","utf8",checker,work],capture_output=True)
        errors=json.loads((work/"gate.json").read_text("utf8"))["errors"]
        expected=("leader intersection frame:D3.cylinder / ra:D3.cylinder" if problem=="shelf"
                  else "leader frame:D3.cylinder / ra:D3.cylinder")
        assert result.returncode==1 and expected in errors,errors
        assert not any(p.suffix.lower() in (".pdf",".png",".slddrw") for p in work.iterdir())
        print(problem,expected,"exit=1 exports=0")
