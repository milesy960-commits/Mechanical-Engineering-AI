"""Acceptance comparison, stroke sampling and crops made from actual exported PDFs."""
import hashlib
import math
from negative import parts,q,base,json,subprocess,Path
from pdf_weights import strokes,measure
from breakout import collisions

here=Path(__file__).resolve().parent


def read(folder,name):
    return json.loads((folder/(name+".json")).read_text("utf-8-sig"))


def fine(pdf,s,p):
    leader=[]
    for row in s["rows"]:
        pts=row["leader"] or []
        for h in range(0,len(pts)-3,3):
            x,y,_,u,v=[n*1000 for n in pts[h:h+5]]
            if math.hypot(u-x,v-y)>3:
                leader.append((x,y,u,v))
    regions=[(x*1000,y*1000,cut["diameter"]*500) for (x,y),cut in zip(s["views"][2:],p["cuts"])]
    x,y=[n*1000 for n in s["views"][0]]
    for h in p.get("bores",[]):
        if h["cut"]:
            half=h["depth"]*500
            regions.append((x+(half if h["end"]=="left" else p["segments"][-1][1]*1000-half),
                            y,half+h["dia"]*750))
    hatch,leads=[],[]
    for i,j,k,m,w in strokes(pdf):
        if math.hypot(k-i,m-j)<2:
            continue
        if abs(abs(k-i)-abs(m-j))<.1 and any(math.hypot((i+k)/2-u,(j+m)/2-v)<r-.1 for u,v,r in regions):
            hatch.append(round(w,4))
        for a,b,c,d in leader:
            if min(max(math.hypot(i-a,j-b),math.hypot(k-c,m-d)),
                   max(math.hypot(k-a,m-b),math.hypot(i-c,j-d)))<.65:
                leads.append(round(w,4))
                break
    print("hatch",len(hatch),set(hatch),"leaders",len(leads),set(leads))
    for values,required in [(hatch,regions),(leads,leader)]:
        assert not required or values
        assert all(abs(v-.25)<.002 for v in values)


def check(root,name):
    folder=root/"runs"/name/"final"
    old=read(root/"runs/probe01/final","gate")
    gate=read(folder,"gate")
    assert not gate["errors"] and gate["dimensions"]==old["dimensions"]
    def content(g):
        return {k:v[:3] for k,v in g["readback"].items()}
    assert content(gate)==content(old)
    p=read(folder,"plan")
    s=read(folder,"reopened")
    assert not list(collisions(p,s))
    pdf=folder/"annotations.pdf"
    result=measure(pdf,p,s)
    assert not result["errors"] and result==read(folder,"weights")
    print(root.name,name,len(gate["dimensions"]),"delta=0",result["measured_mm"])
    fine(pdf,s,p)
    if name=="r1a":
        for h in p["bores"]:
            if not h["cut"]:
                continue
            ox,oy=s["views"][0]
            end=ox+(0 if h["end"]=="left" else p["segments"][-1][1])
            span=h["depth"]*2+.025
            start=end-.012 if h["end"]=="left" else end+.012-span
            scale=300/.0254
            dest=here/(root.name+"-"+h["id"])
            subprocess.run(["pdftoppm","-singlefile","-r","300","-png","-x",str(round(start*scale)),
                            "-y",str(round((.420-oy-span/2)*scale)),"-W",str(round(span*scale)),
                            "-H",str(round(span*scale)),pdf,dest],check=True)
    png=hashlib.sha256((folder/"annotations.png").read_bytes()).hexdigest()
    print(png)
    return gate,png


if __name__=="__main__":
    for root in parts:
        first=check(root,"r1a")
        if root in parts[:2]:
            assert first==check(root,"r1b")
