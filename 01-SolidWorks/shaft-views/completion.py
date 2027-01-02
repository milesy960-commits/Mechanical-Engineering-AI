"""Resolve B3b notes and projected targets before starting CAD."""
import math


def prepare(part, plan, readback=None):
    if set(part["outputs"]) != {"SLDPRT","SLDDRW","PDF","PNG","DWG"}:
        raise ValueError("/outputs: complete package needs five formats")
    for i,h in enumerate(part["holes"]):
        if h["kind"]=="pin" and not all(k in h for k in ("diameter_upper_mm","diameter_lower_mm")):
            raise ValueError(f"/holes/{i}: missing limits")
    notes = {row["hole"]:row for row in part.get("hole_notes",[])}
    holes = {h["id"]:h for h in part["holes"]}
    if len(notes)!=len(part.get("hole_notes",[])) or notes.keys()!=holes.keys():
        raise ValueError("/hole_notes: require exactly one specification per hole")
    if readback is not None and len(readback["holes"])!=len(holes):
        raise ValueError("/holes: stale model")
    jobs=[]
    for index,(key,h) in enumerate(holes.items()):
        spec=notes[key]
        y,z=h["location_yz_mm"]
        tapped=h["kind"]=="threaded"
        dia=h["tap_drill_mm"] if tapped else h["diameter_mm"]
        depth=h["drill_total_depth_mm"] if tapped else h["depth_mm"]
        if tapped:
            expected=spec["cylinder_depth_mm"]
            tolerance=spec["tolerance_mm"]
            if not 0<tolerance<=.05 or expected<=0:
                raise ValueError(key+" invalid depth tolerance")
            if readback is not None and abs(readback["holes"][index]["cylinder_depth_mm"]-expected)>tolerance:
                raise ValueError(key+" measured cylinder depth differs")
            text=(f'{h["thread"]}-{spec["fit"]}  有效深 {h["thread_depth_mm"]:g}\n'
                  f'底孔 Φ{dia:g} 孔深 {expected:g}')
        else:
            low,high=h["diameter_lower_mm"],h["diameter_upper_mm"]
            text=f'Φ{dia:g} {spec["fit"]} ({high:+g}/{low:g})  深 {depth:g}'
        ref=spec.get("offset_from")
        offset=0
        if ref:
            if ref not in holes or holes[ref]["end"]!=h["end"]:
                raise ValueError(key+" invalid offset reference")
            dy,dz=holes[ref]["location_yz_mm"]
            if dy!=y and dz!=z:
                raise ValueError(key+" oblique offset unsupported")
            offset=math.hypot(y-dy,z-dz)
        elif y or z:
            raise ValueError(key+" eccentric hole needs offset_from")
        cut=key in part["views"]["breakouts"]
        if cut and (y or z):
            raise ValueError(key+" off-axis breakout unsupported")
        jobs.append(dict(id=key,end=h["end"],y=y/1000,z=z/1000,dia=dia/1000,depth=depth/1000,
                         text=text,reference=ref,offset=offset,cut=cut))
        if tapped:
            jobs[-1]["major"]=float(h["thread"][1:])/1000
    details=[]
    if [d["target"] for d in part.get("detail_specs",[])]!=part["views"]["details"]:
        raise ValueError("/detail_specs: unresolved views")
    for spec in part.get("detail_specs",[]):
        i=next(i for i,s in enumerate(part["segments"]) if s["id"]==spec["target"].split(".")[0])
        if not spec["target"].endswith(".end") or spec["radius_mm"]<=0 or spec["scale"]<=1:
            raise ValueError(spec["target"]+" invalid detail")
        station=part["segments"][i]["end_x_mm"]
        adjacent=part["segments"][i:i+2]
        if len(adjacent)!=2:
            raise ValueError(spec["target"]+" needs an interior shoulder")
        left,right=[s["diameter_mm"] for s in adjacent]
        fillet=next((f["radius_mm"] for f in part["finishes"]["fillets"] if f["x_mm"]==station),None)
        if not fillet or fillet>=spec["radius_mm"]:
            raise ValueError(spec["target"]+" missing or oversized shoulder fillet")
        details.append(dict(spec,callout=f"R{fillet:g}",fillet=fillet/1000,direction=1 if left<right else -1,station=part["segments"][i]["end_x_mm"]/1000,
                            level=min(left,right)/2000))
    if len({h["end"] for h in jobs} | {part["views"]["end"]})>1:
        length=sum(s["length_mm"] for s in part["segments"])
        dia=max(s["diameter_mm"] for s in part["segments"])
        if (559-length-dia)/3 < dia+26:
            raise ValueError("/views: no room for second end projection on A2 1:1")
    plan.update(complete=True,bores=jobs,details=details)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"part-schema"))
    from validate_part import validate, load
    folder=Path(sys.argv[1]).resolve()
    validate(folder)
    data=load(folder/"part.json")
    prepare(data,{})
    print("PASS complete drawing references")
