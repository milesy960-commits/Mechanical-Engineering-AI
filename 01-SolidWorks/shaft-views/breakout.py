"""Local section selection circles and actual dimension strokes, in metres."""
import math


def circles(part, length):
    result=[]
    for h in part["holes"]:
        if h["id"] not in part["views"]["breakouts"]:
            continue
        half=h.get("drill_total_depth_mm",h.get("depth_mm"))/2000
        dia=h.get("tap_drill_mm",h.get("diameter_mm"))
        result.append((half if h["end"]=="left" else length-half,half+.75*dia/1000))
    return result


def choose(best,lo,hi,obstacles,zones):
    def space(x):
        return min([abs(x-o) for o in obstacles]+[abs(x-c)-r for c,r in zones])
    if not zones or space(best)>=.001:
        return best
    edges=sorted(obstacles+[v for c,r in zones for v in (c-r,c+r) if lo<v<hi])
    candidates=[(a+b)/2 for a,b in zip(edges,edges[1:])]
    x=max(candidates,key=space)
    if space(x)<.001:
        raise ValueError(f"diameter [{lo},{hi}]: no lane clear of breakout")
    return x


def crosses(a,b,c,d,cx,cy,radius,box):
    # Clip to the material envelope. A witness starting at the outer corner
    # and extending away from the part never enters the section.
    u,v=c-a,d-b
    start,end=0.,1.
    for pos,delta,(low,high) in zip((a,b),(u,v),box):
        if abs(delta)<1e-10:
            if not low+1e-9<pos<high-1e-9:
                return False
        else:
            enter,leave=sorted(((low-pos)/delta,(high-pos)/delta))
            start,end=max(start,enter),min(end,leave)
    if end-start<=1e-9:
        return False
    t=max(start,min(end,((cx-a)*u+(cy-b)*v)/max(1e-24,u*u+v*v)))
    return math.hypot(a+t*u-cx,b+t*v-cy)<=radius+.000125


def collisions(plan,scene):
    ox,oy=scene["views"][0]
    for h in plan.get("bores",[]):
        if not h["cut"]:
            continue
        half=h["depth"]/2
        cx=ox+(half if h["end"]=="left" else plan["segments"][-1][1]-half)
        radius=half+.75*h["dia"]
        for row in scene["rows"]:
            if row["kind"]!="dim":
                continue
            for a,b,c,d in row["lines"]:
                if any(crosses(a,b,c,d,cx,oy,radius,((ox+lo,ox+hi),(oy-dia/2,oy+dia/2)))
                       for lo,hi,dia,*_ in plan["segments"]):
                    yield "breakout "+h["id"]+" / "+row["name"]
                    break
