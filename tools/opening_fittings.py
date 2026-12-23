"""Fit provisional door and window components into approved opening voids."""
import math

from shapely import LineString, Polygon, union_all

from exterior_geometry import extrude
from opening_geometry import footprint


def fit_opening(opening, mark, dimensions, clearance, finish, obstacles=None):
    """Use the void's width and common reveal depth to fit metric components."""
    a,b = opening["span_m"]
    dx,dy = b[0]-a[0],b[1]-a[1]
    width = math.hypot(dx,dy)
    if width<=2*clearance:
        raise ValueError("Opening is too narrow for the fitting clearance")
    # Preserve the saved A-to-B direction so a left hinge still means A.
    m0,m1 = opening["points_m"]
    if dx*(m1[0]-m0[0])+dy*(m1[1]-m0[1]) < 0:
        a,b = b,a
        dx,dy = -dx,-dy
    ux,uy = dx/width,dy/width

    def local(p):
        x,y = p[0]-a[0],p[1]-a[1]
        return x*ux+y*uy, -x*uy+y*ux

    def world(points):
        return Polygon([(a[0]+x*ux-y*uy,a[1]+x*uy+y*ux) for x,y in points])

    local_void = Polygon([local(p) for p in opening["void_m"]])
    min_x,min_y,max_x,max_y = local_void.bounds
    left,right = max(0,min_x)+clearance,min(width,max_x)-clearance
    if left >= right:
        raise ValueError("Opening has no usable plan width")
    samples = [left,right,*(x for x,y in local_void.exterior.coords if left<x<right)]
    sections = [local_void.intersection(LineString([(x,min_y-1),(x,max_y+1)])) for x in samples]
    if any(s.geom_type!="LineString" or s.is_empty for s in sections):
        raise ValueError("Opening has an irregular reveal requiring review")
    near = max(s.bounds[1] for s in sections)+clearance
    far = min(s.bounds[3] for s in sections)-clearance
    d = dimensions
    depth = d["frame_depth_m"]
    if far-near < depth:
        raise ValueError("Reveal is too shallow for the configured frame")
    bottom = opening["bottom_m"]+clearance
    top = opening["top_m"]-clearance
    if opening["kind"]=="door":
        bottom = max(bottom,finish)
    door = opening["kind"]=="door"
    side = 1 if mark.get("swing_side")=="in" else -1
    # Seat a hinged door near its swing-side face. Centre glazing in the reveal.
    n0 = (far-depth if side==1 else near) if door else (near+far-depth)/2
    n1 = n0+depth
    face = d["jamb_face_m"] if door else d["frame_face_m"]
    if right-left<=2*face or top-bottom<=(1 if door else 2)*face:
        raise ValueError("Frame would consume the clear opening")
    parts = []

    def rect(x0,x1,y0,y1):
        return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]

    def add(component,role,state,points,lo,hi,check=True):
        if check and not local_void.buffer(1e-9).covers(Polygon(points)):
            raise ValueError("Fitting extends outside the approved void")
        parts.append(dict(extrude(world(points),lo,hi), component=component,role=role,state=state))

    add("Jamb A","frame","both",rect(left,left+face,n0,n1),bottom,top)
    add("Jamb B","frame","both",rect(right-face,right,n0,n1),bottom,top)
    add("Head","frame","both",rect(left+face,right-face,n0,n1),top-face,top)
    result = dict(parts=parts, frame_width_m=right-left,frame_height_m=top-bottom,frame_depth_m=depth)
    if not door:
        glass = d["glass_thickness_m"]
        if glass>=depth:
            raise ValueError("Glazing exceeds frame depth")
        add("Sill","frame","both",rect(left+face,right-face,n0,n1),bottom,bottom+face)
        middle = (n0+n1)/2
        add("Pane","glass","both",rect(left+face,right-face,middle-glass/2,middle+glass/2),
            bottom+face,top-face)
        return result

    leaves,hinge,swing = (mark.get(k) for k in ("door_leaves","hinge_side","swing_side"))
    if leaves not in (1,2) or hinge not in ("left","right") or swing not in ("in","out"):
        raise ValueError("Saved door handing or leaf count needs review")
    angle = d["open_angle_deg"]
    thickness = d["leaf_thickness_m"]
    if not 0<angle<=90 or thickness>=depth:
        raise ValueError("Door angle or leaf thickness is outside the frame limits")
    gap = d["leaf_perimeter_gap_m"]
    lo,hi = left+face+gap,right-face-gap
    mid = (lo+hi)/2
    leaf_bottom,leaf_top = bottom+d["undercut_m"],top-face-gap
    hinge_n = n1 if side==1 else n0
    leaf_n0,leaf_n1 = sorted((hinge_n,hinge_n-side*thickness))
    swing_clear = True
    for h in (("left","right") if leaves==2 else (hinge,)):
        start,end = lo,hi
        if leaves==2:
            if h=="left":
                end = mid-d["meeting_gap_m"]/2
            else:
                start = mid+d["meeting_gap_m"]/2
        if not start<end or not leaf_bottom<leaf_top:
            raise ValueError("Door frame and clearances leave no usable leaf")
        pivot = start if h=="left" else end
        direction = side if h=="left" else -side
        closed = rect(start,end,leaf_n0,leaf_n1)

        def turn(degrees):
            c,s = math.cos(math.radians(degrees*direction)),math.sin(math.radians(degrees*direction))
            return [(pivot+(x-pivot)*c-(y-hinge_n)*s, hinge_n+(x-pivot)*s+(y-hinge_n)*c)
                    for x,y in closed]

        name = "Leaf A" if h=="left" else "Leaf B"
        add(name,"leaf","closed",closed,leaf_bottom,leaf_top)
        add(name,"leaf","open",turn(angle),leaf_bottom,leaf_top,check=False)
        if obstacles is not None:
            checks = (world(turn(angle*i/12)) for i in range(1,13))
            if any(obstacles.intersection(p).area>1e-6 for p in checks):
                swing_clear = False
    return dict(result,hinge_side=hinge,swing_side=swing,leaf_count=leaves,
                open_angle_deg=angle,sweep_clear=swing_clear)


def build_fittings(scene, config):
    if config is None:
        return dict(items=[],review=[])
    if config["floor_key"]!=scene["floor"]:
        raise ValueError("Fittings configuration does not match the floor")
    base_clearance = config["fitting_clearance_m"]
    if not math.isfinite(base_clearance) or base_clearance<=0:
        raise ValueError("Invalid fitting clearance")
    marks = {m["id"]:m for m in scene["records"]}
    openings = [o for o in scene["openings"]["records"] if o["status"]=="cut"]
    walls = [scene["exterior"],*scene["interior"]["solids"],*scene["interior"]["drawing"]["solids"]]
    items,review = [],[]
    for o in openings:
        dimensions = dict(config[o["kind"]],**config["overrides"].get(o["id"],{}))
        if o.get("reviewed_gap"):
            mark = o["handing"]
            dimensions["open_angle_deg"]=90
        else:
            mark = marks[o["id"]]
        try:
            if any(not math.isfinite(v) or v<=0 for v in dimensions.values()):
                raise ValueError("Fitting dimensions must be positive and finite")
            obstacles = None
            if o["kind"]=="door":
                h = (o["bottom_m"]+o["top_m"])/2
                plan = union_all([footprint(s) for s in walls if s["bottom_m"]<h<s["top_m"]])
                voids = union_all([Polygon(r.get("trim_m",r["void_m"])) for r in openings if r["bottom_m"]<h<r["top_m"]])
                obstacles = plan.difference(voids)
            fitting = fit_opening(o,mark,dimensions,base_clearance,scene["elevation"]["z_m"],obstacles)
        except ValueError as error:
            review.append(dict(id=o["id"],label=o["label"],note=str(error)))
            continue
        items.append(dict(fitting,id=o["id"],kind=o["kind"],label=o["label"],host_id=o["host_id"],
                          evidence=o["evidence"],dimensions=dimensions))
        if o["kind"]=="door" and not fitting["sweep_clear"]:
            review.append(dict(id=o["id"],label=o["label"],note="Provisional swing intersects a wall in the plan check"))
    return dict(items=items,review=review)
