"""Validate native drawing measurements, in sheet metres, before any export."""
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from itertools import combinations

EPS = 1e-6


def bounds(lines):
    xs = [x for line in lines for x in line[::2]]
    ys = [y for line in lines for y in line[1::2]]
    return min(xs), min(ys), max(xs), max(ys)


def touch(a, b, gap=.0002):
    return all(a[i] <= b[i+2]+gap and b[i] <= a[i+2]+gap for i in range(2))


def intersects(p, q, box):
    """Clip each parametric leader segment to a padded text/symbol box."""
    lo, hi = 0., 1.
    for axis in range(2):
        delta = q[axis]-p[axis]
        left, right = box[axis]-.0002, box[axis+2]+.0002
        if abs(delta)<1e-10:
            if not left<=p[axis]<=right:
                return False
            continue
        u,v = sorted(((left-p[axis])/delta, (right-p[axis])/delta))
        lo,hi = max(lo,u),min(hi,v)
    return lo<=hi


def near_witness(p, q, line):
    """Clip the projected run to both the witness span and its clearance band."""
    x,y,u,v = line
    length = math.hypot(u-x,v-y)
    if length < EPS:
        return False
    c,s = (u-x)/length,(v-y)/length
    def local(point):
        dx,dy = point[0]-x,point[1]-y
        return c*dx+s*dy, c*dy-s*dx
    (a,b),(h,k) = sorted((local(p),local(q)))
    if h-a < .0035 or abs(k-b) > (h-a)*math.tan(math.radians(8)):
        return False
    low,high = max(a,0),min(h,length)
    if abs(k-b)<EPS:
        return abs(b)<=.0007 and high-low>=.0035-EPS
    start,end = sorted(a+(offset-b)*(h-a)/(k-b) for offset in (-.0007,.0007))
    return min(high,end)-max(low,start)>=.0035-EPS


def leader_errors(key,p,q,dimensions):
    for owner,line,witness in dimensions:
        if witness:
            if near_witness(p,q,line):
                yield "parallel "+key+" / "+owner
        elif intersects(p,q,bounds([line])):
            # Symmetry shares the width extension endpoint by design.
            if key=="frame:"+owner.split(".")[0] and owner.endswith(".width"):
                if min(math.dist(q,line[:2]),math.dist(q,line[2:]))<EPS and p[1]<q[1]<=min(line[1],line[3])+EPS:
                    continue
            yield "cross "+key+" / "+owner


def segments_touch(a, b, c, d):
    """Closed segments, including tangencies, collinear overlap and shared tips."""
    def side(p,q,t):
        area=(q[0]-p[0])*(t[1]-p[1])-(q[1]-p[1])*(t[0]-p[0])
        return 0 if abs(area)<=EPS*math.dist(p,q) else (1 if area>0 else -1)
    return (touch(bounds([a+b]),bounds([c+d]),EPS) and
            side(a,b,c)*side(a,b,d)<=0 and side(c,d,a)*side(c,d,b)<=0)


def leader_pairs(paths):
    for (name,p,q),(other,a,b) in combinations(paths,2):
        if name!=other and segments_touch(p,q,a,b):
            yield "leader intersection "+" / ".join(sorted((name,other)))


def parallel_gaps(scene):
    """Projected overlap of parallel strokes. Coincident shared strokes are one line."""
    lines=[]
    for row in scene["rows"]:
        lines.extend((row["name"],s) for s in row["lines"])
        pts=row["leader"] or []
        lines.extend((row["name"],pts[i:i+2]+pts[i+3:i+5]) for i in range(0,len(pts)-3,3))
    for (a,(x,y,u,v)),(b,(h,k,s,t)) in combinations(lines,2):
        length=math.hypot(u-x,v-y)
        if length<EPS or math.hypot(s-h,t-k)<EPS:
            continue
        c,d=(u-x)/length,(v-y)/length
        if abs((s-h)*d-(t-k)*c)>EPS:
            continue
        start,end=sorted(((h-x)*c+(k-y)*d,(s-x)*c+(t-y)*d))
        if min(length,end)-max(0,start)<=EPS:
            continue
        distance=abs((h-x)*d-(k-y)*c)
        if EPS<distance<.0007-EPS:
            yield f"gap {a} / {b} {distance*1000:.4f} mm"


def check(plan, scene):
    errors, bodies, obstacles, leaders, record = [], [], [], [], {}
    views, rows = scene["views"], scene["rows"]
    jobs=plan.get("bores",[])
    if plan.get("complete"):
        from breakout import collisions
        errors.extend(collisions(plan,scene))
        errors.extend(parallel_gaps(scene))
        for x,y,r in scene["enlarged"]:
            obstacles.append(("detail",(x-r,y-r,x+r,y+r)))
    ox, oy = views[0]
    segs = plan["segments"]
    radius = max(s[2] for s in segs)/2
    for lo, hi, dia, _ in segs:
        obstacles.append(("contour", (ox+lo, oy-dia/2, ox+hi, oy+dia/2)))
    for (cx, cy), r in zip(views[1:], [radius]+[s["diameter"]/2 for s in plan["cuts"]]):
        obstacles.append(("contour", (cx-r, cy-r, cx+r, cy+r)))
    for x, y, h, station in scene["cuts"]:
        inward = y+2.6*h if y<oy else y-1.6*h
        obstacles.append(("cut return",bounds([(station,y,station,inward)])))
        obstacles.append(("cut", (min(x, station), y, station+4*h, y+h)))
    if len(scene["cuts"]) != 2*len(plan["cuts"]):
        errors.append("cut count")
    limits = {l["dimension"]: l for l in plan["limits"]}
    dims = {r["name"]: r for r in rows if r["kind"] == "dim"}
    dimensions = []
    vertical = set(plan["ids"].values()) | {s["id"]+".width" for s in plan["cuts"]}
    for key, row in dims.items():
        for line in row["lines"]:
            x,y,u,v = line
            if math.hypot(x-u,y-v)>EPS:
                dimensions.append((key,line,(abs(x-u)<EPS)!=(key in vertical)))
        l = limits.get(key)
        if l:
            if not row["limits"] or any(abs(x-l[k]) > 1e-6 for x,k in zip(row["limits"],("lower","upper"))) or row["value"] != l.get("fit",""):
                errors.append("fit "+key)
        elif row["limits"]:
            errors.append("unexpected tolerance "+key)
        obstacles.extend((key,bounds([line])) for line in row["lines"])
        bodies.extend((key,bounds([box])) for box in row["text"])
    technical = "技术要求"+"".join(f"{i}. {t}" for i,t in enumerate(plan["technical"],1))
    expected = {"ra:"+k for k in plan["roughness_um"]} | {"datum:"+k for k in plan["datums"]}
    frames = {f["target"]: f for f in plan["gtol"]}
    expected.update("frame:"+k for k in frames)
    expected.update(["basic","technical","(",")"])
    arrows = {}
    connectors = []
    anchors = []
    expected.update("hole:"+h["id"] for h in jobs)
    details=plan.get("details",[]) if plan.get("complete") else []
    expected.update("radius:"+spec["target"] for spec in details)
    for row in rows:
        kind, val, view = row["kind"], row["value"], row["view"]
        if kind == "dim":
            continue
        name = row["name"]
        tip, lead = row["tip"], row["leader"]
        lines = row["lines"][:]
        if kind == "note":
            compact = val.replace("\r","").replace("\n","")
            if lead and compact.startswith("R"):
                matches=[spec for spec,(cx,cy,r) in zip(details,scene["enlarged"])
                         if spec["callout"]==compact and math.dist(tip[:2],(cx,cy))<=r]
                if len(matches)!=1:
                    errors.append("radius reference "+name)
                    continue
                name="radius:"+matches[0]["target"]
                path=list(zip(lead[::3],lead[1::3]))
                leaders.extend((name,a,b) for a,b in zip(path,path[1:]))
                arrows[name]=(tip,row["name"])
            elif lead:
                matches=[h for h in jobs if h["text"].replace("\n","")==compact and
                         abs(math.dist(tip[:2],scene["mouths"][h["id"]][:2])-h["dia"]/2)<.00005]
                if len(matches)!=1:
                    errors.append("hole reference "+name+" "+compact)
                    continue
                h=matches[0]
                name="hole:"+h["id"]
                center=scene["mouths"][h["id"]][:2]
                path=list(zip(lead[::3],lead[1::3]))
                if math.dist(path[-1],tip[:2])>EPS or sum((tip[i]-center[i])*(path[-2][i]-tip[i]) for i in (0,1))<=0:
                    errors.append("outside "+name)
                if abs(tip[0]-center[0])<EPS or abs(tip[1]-center[1])<EPS:
                    errors.append("center "+name)
                leaders.extend((name,a,b) for a,b in zip(path,path[1:]))
                arrows[name]=(tip,row["name"])
            elif compact.startswith("技术要求"):
                name = "technical"
                if compact != technical:
                    errors.append("technical content")
            elif val in ("(",")"):
                name = val
            else:
                bodies.append((name,bounds(row["text"])))
                continue
        elif kind == "datum":
            name = "datum:"+val
            key = plan["ids"][plan["datums"][val].split(".")[0]]
            shaft = segs[int(key[1:])-1]
            dx = (tip[0]+tip[3])/2
            if abs(dx-dims[key]["lines"][0][0])>EPS or abs(abs(tip[1]-oy)-shaft[2]/2)>EPS or (tip[7]-tip[1])*(tip[1]-oy)<=0:
                errors.append("datum landing "+name)
            for line in lines:
                if abs(line[0]-dx)<=EPS and abs(line[2]-dx)<=EPS:
                    connectors.append((name,tuple(line[:2]),tuple(line[2:])))
            anchors.append((name,bounds([tip[:2],tip[3:5],tip[6:8]])))
            lines = [l for l in lines if abs(l[0]-dx)>EPS or abs(l[2]-dx)>EPS]
        elif not view and kind=="ra":
            name = "ra:remaining" if val else "basic"
        else:
            x,y = tip[:2]
            cx,cy = views[view-1]
            points = list(zip(lead[::3],lead[1::3]))
            px,py = points[-2]
            if math.dist(points[-1],(x,y))>EPS:
                errors.append("arrow "+name)
            if abs(y-cy)<EPS or (view>1 and abs(x-cx)<EPS):
                errors.append("center "+name)
            normal = None
            if view==1:
                for sid,dim in plan["ids"].items():
                    i=int(dim[1:])-1
                    lo,hi,dia,_=segs[i]
                    if lo<x-cx<hi and abs(abs(y-cy)-dia/2)<EPS:
                        key=sid+".cylinder"
                        normal=(0,math.copysign(1,y-cy))
                    if abs(x-cx-hi)<EPS and i+1<len(segs):
                        other=segs[i+1][2]
                        if min(dia,other)/2<abs(y-cy)<max(dia,other)/2:
                            key=sid+".end"
                            normal=(math.copysign(1,dia-other),0)
            elif view>=3:
                slot=plan["cuts"][view-3]
                key=slot["id"]
                w=slot["width"]/2
                r=slot["diameter"]/2
                floor=cx+r-slot["depth"]
                if kind=="frame":
                    if abs(x-next(l[0] for l in dims[key+".width"]["lines"] if abs(l[0]-l[2])<EPS))<EPS and abs(abs(y-cy)-w)<EPS:
                        normal=(0,math.copysign(1,y-cy))
                elif abs(x-floor)<EPS and abs(y-cy)<w:
                    key+=".floor"
                    if w-abs(y-cy)<.25*slot["width"]-EPS:
                        errors.append("endpoint "+key)
                    if py>=cy-EPS:
                        errors.append("direction "+key)
                    normal=(1,0)
                elif floor<x<cx+math.sqrt(r*r-w*w) and abs(abs(y-cy)-w)<EPS:
                    key+=".sides"
                    normal=(0,math.copysign(1,cy-y))
            if not normal:
                errors.append("landing "+name)
                continue
            name=kind+":"+key
            arrows[name]=(tip,row["name"])
            if key.endswith((".floor",".sides")):
                if len(points)<3 or abs(points[0][1]-points[1][1])>EPS or math.dist(*points[:2])<=EPS:
                    errors.append("missing shelf "+name)
                if key.endswith(".sides") and y<=cy:
                    errors.append("lower side "+name)
            if normal[0]*(px-x)+normal[1]*(py-y)<=EPS:
                errors.append("outside "+name)
            if kind=="frame":
                xml=ET.fromstring(val)
                f=frames[key]
                symbol={"symmetry":"SYMMETRY","cylindricity":"CYL","axial_runout":"SRUN","circular_runout":"SRUN"}[f["kind"]]
                if (xml.findtext("ToleranceSymbol")!="IGTOL-"+symbol or
                    float(xml.findtext(".//PrimaryToleranceValue"))!=f["mm"] or
                    [t.text for t in xml.iter("DatumLetter") if t.text] != ([f["datum"]] if f.get("datum") else [])):
                    errors.append("frame value "+name)
            for a,b in zip(points,points[1:]):
                leaders.append((name,a,b))
                lines=[l for l in lines if math.dist(l,(*a,*b))>EPS and math.dist(l,(*b,*a))>EPS]
        if kind=="ra" and name!="basic" and float(val.removeprefix("Ra "))!=plan["roughness_um"][name[3:]]:
            errors.append("finish "+name)
        if row["dangling"] or (view and not row["refs"]):
            errors.append("attachment "+name)
        if name in record:
            errors.append("duplicate "+name)
        box=bounds(lines+row["text"])
        record[name]=[view,row["refs"],val,[round(x,8) for x in (tip or [])[:2]], [round(x,7) for x in box]]
        bodies.append((name,box))
    errors.extend("missing "+name for name in expected-set(record))
    for (a,x),(b,y) in combinations(bodies,2):
        if a!=b and touch(x,y):
            errors.append("contact "+a+" / "+b)
    for a,x in bodies:
        for b,y in obstacles:
            if a!=b and touch(x,y):
                errors.append("obstacle "+a+" / "+b)
        if x[0]<.025 or x[2]>.584 or x[1]<.010 or x[3]>.410:
            errors.append("sheet "+a)
    errors.extend(leader_pairs(leaders+connectors))
    for key,p,q in leaders:
        errors.extend(leader_errors(key,p,q,dimensions))
    for key,p,q in leaders+connectors:
        for other,(arrow,identifier) in arrows.items():
            if other==key:
                continue
            def local(point):
                dx,dy=point[0]-arrow[0],point[1]-arrow[1]
                return (dx*arrow[3]+dy*arrow[4],dy*arrow[3]-dx*arrow[4])
            if intersects(local(p),local(q),(0,-arrow[7]/2,arrow[6],arrow[7]/2)):
                errors.append("arrow clearance "+key+" / "+identifier)
        for other,box in bodies+anchors:
            if other!=key and intersects(p,q,box):
                errors.append("leader "+key+" / "+other)
        if key.startswith("frame:"):
            box=record[key][-1]
            if box[0]+EPS<q[0]<box[2]-EPS and abs(p[1]-q[1])>EPS:
                errors.append("frame entry "+key)
    return errors,record


def run(folder):
    def read(filename):
        return json.loads((folder/filename).read_text("utf-8-sig"))
    plan=read("plan.json")
    before=read("saved.json")
    after=read("reopened.json")
    errors,a=check(plan,before)
    second,b=check(plan,after)
    errors+=second
    if plan.get("complete"):
        for key in ("mouths","enlarged"):
            if before[key]!=after[key]:
                errors.append("changed "+key)
    if before["dimensions"]!=after["dimensions"]:
        errors.append("dimensions changed")
    errors.extend("changed "+key for key in a.keys()|b.keys() if a.get(key)!=b.get(key))
    report=dict(errors=sorted(set(errors)),readback=b,dimensions=json.loads(after["dimensions"]))
    (folder/"gate.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8")
    print(report["errors"] or "PASS native annotations")
    return int(bool(errors))


if __name__=="__main__":
    sys.exit(run(Path(sys.argv[1])))
