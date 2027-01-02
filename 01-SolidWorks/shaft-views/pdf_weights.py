"""Read SW single-page vector PDF strokes in sheet mm, with no rendering DPI dependency."""
import json
import re
import sys
import zlib
from pathlib import Path

MM = 25.4/72


def strokes(pdf):
    data=pdf.read_bytes()
    contents=re.findall(rb"/Contents\s*(\[[^]]+\]|\d+ 0 R)",data)
    if len(contents)!=1:
        raise ValueError("Expected one drawing page")
    chunks=[]
    for ref in re.findall(rb"(\d+) 0 R",contents[0]):
        obj=re.search(rb"\b"+ref+rb" 0 obj\s*(.*?)stream\r?\n",data,re.S)
        if not obj or b"FlateDecode" not in obj[1]:
            raise ValueError("Unsupported page stream")
        chunks.append(zlib.decompress(data[obj.end():]))
    stream=re.sub(rb"\bBT\b.*?\bET\b",b" ",b"\n".join(chunks),flags=re.S)
    stack,args,lines=[],[],[]
    x=y=0
    width=None
    for op in stream.split():
        try:
            args.append(float(op))
            continue
        except ValueError:
            pass
        if op==b"q":
            stack.append((x,y,width))
        elif op==b"Q":
            x,y,width=stack.pop()
        elif op==b"cm":
            if args[:4]!=[1,0,0,1]:
                raise ValueError("Unexpected PDF transform")
            x+=args[4]
            y+=args[5]
        elif op==b"w":
            width=args[-1]*MM
        elif op in (b"m",b"l"):
            pt=((args[-2]+x)*MM,(args[-1]+y)*MM)
            if op==b"l":
                lines.append((*current,*pt))
            current=pt
        elif op in (b"S",b"s",b"B",b"B*",b"b",b"b*"):
            for line in lines:
                yield (*line,width)
            lines=[]
        elif op in (b"n",b"f",b"f*"):
            lines=[]
        args=[]


def measure(pdf,plan,scene):
    values={}
    def sample(name,w):
        values.setdefault(name,set()).add(round(w,4))
    x,y=[v*1000 for v in scene["views"][0]]
    dims=[tuple(v*1000 for v in line) for row in scene["rows"] if row["kind"]=="dim" for line in row["lines"]]
    # SW coordinates are quantized to 0.1 pt. Use 0.10 mm only for matching locations.
    for i,j,k,m,w in strokes(pdf):
        if abs(i-k)<.1 and abs(j-m)>3:
            if any(abs(u-i)<.1 and abs(s-i)<.1 and min(max(j,m),max(v,t))-max(min(j,m),min(v,t))>2
                   for u,v,s,t in dims):
                sample("dimension",w)
        if abs(j-m)>.1 or abs(i-k)<2:
            continue
        lo,hi=sorted((i-x,k-x))
        dy=abs(j-y)
        for start,end,dia,*_ in plan["segments"]:
            if hi-lo>4 and abs(dy-500*dia)<.1 and min(hi,end*1000)-max(lo,start*1000)>1:
                sample("outline",w)
        if dy<.1 and lo>=-5 and hi<=plan["segments"][-1][1]*1000+5:
            sample("axis",w)
        for bore in plan.get("bores",[]):
            if not bore["cut"]:
                continue
            edge=lo if bore["end"]=="left" else plan["segments"][-1][1]*1000-hi
            if abs(edge)>.1:
                continue
            if abs(dy-500*bore["dia"])<.3:
                sample("minor:"+bore["id"],w)
            if "major" in bore and abs(dy-500*bore["major"])<.1:
                sample("major:"+bore["id"],w)
    expected={"dimension":.25,"outline":.5,"axis":.25}
    for h in plan.get("bores",[]):
        if h["cut"] and "major" in h:
            expected["minor:"+h["id"]]=.5
            expected["major:"+h["id"]]=.25
    errors=[name for name,target in expected.items() if not values.get(name)
            or any(abs(w-target)>.002 for w in values[name])]
    return dict(measured_mm={n:sorted(v) for n,v in values.items()},required_mm=expected,errors=errors)


if __name__=="__main__":
    folder=Path(sys.argv[1])
    def read(name):
        return json.loads((folder/(name+".json")).read_text("utf-8-sig"))
    report=measure(Path(sys.argv[2]),read("plan"),read("reopened"))
    (folder/"weights.json").write_text(json.dumps(report,indent=2),"utf8")
    print(report)
    sys.exit(int(bool(report["errors"])))
