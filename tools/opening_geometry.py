"""Build reviewable Stage 4 voids from saved marks and A-106 host bindings."""
from collections import Counter, defaultdict
import math

from shapely import LineString, Polygon, box, constrained_delaunay_triangles, get_parts, orient_polygons, union_all
from shapely.ops import polygonize

from plan_calibration import project


def footprint(solid):
    outer, *holes = solid["rings_m"]
    return Polygon(outer, holes)


def cut_solid(solid, cuts):
    """Triangulate a common plan subdivision and emit only exposed prism faces."""
    host = footprint(solid)
    cells = polygonize(union_all([host.boundary, *(c["profile"].boundary for c in cuts)]))
    levels = sorted({solid["bottom_m"], solid["top_m"], *(v for c in cuts for v in (c["bottom"],c["top"]))})
    vertices, indices, faces = [], {}, {}

    def index(point):
        if point not in indices:
            indices[point] = len(vertices)
            vertices.append(point)
        return indices[point]

    def toggle(face):
        key = tuple(sorted(face))
        if key in faces:
            del faces[key]
        else:
            faces[key] = face

    for cell in cells:
        sample = cell.representative_point()
        if not host.covers(sample):
            continue
        voids = [c for c in cuts if c["profile"].covers(sample)]
        flat = [list(p.exterior.coords)[:-1]
                for p in get_parts(orient_polygons(constrained_delaunay_triangles(cell)))]
        for lo, hi in zip(levels,levels[1:]):
            if any(c["bottom"]<=lo and hi<=c["top"] for c in voids):
                continue
            for triangle in flat:
                low = [index((*p,lo)) for p in triangle]
                high = [index((*p,hi)) for p in triangle]
                toggle(low[::-1])
                toggle(high)
                for i,j in ((0,1),(1,2),(2,0)):
                    # Choose the same side diagonal for both owners of a shared edge.
                    if triangle[i] < triangle[j]:
                        toggle([low[i],low[j],high[j]])
                        toggle([low[i],high[j],high[i]])
                    else:
                        toggle([low[i],low[j],high[i]])
                        toggle([low[j],high[j],high[i]])

    directed = Counter((u,v) for face in faces.values() for u,v in zip(face,face[1:]+face[:1]))
    if not faces or any(n!=1 or directed[v,u]!=1 for (u,v),n in directed.items()):
        raise ValueError("Cut would yield an open or nonmanifold wall")
    edge_normals = defaultdict(list)
    edge_faces = defaultdict(list)
    volume = 0.
    origin = vertices[0]
    face_list = list(faces.values())
    for face_index,face in enumerate(face_list):
        a,b,c = [vertices[i] for i in face]
        u,v = [(p[0]-a[0],p[1]-a[1],p[2]-a[2]) for p in (b,c)]
        normal = (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        length = math.hypot(*normal)
        if length <= 1e-14:
            raise ValueError("Cut would yield a degenerate face")
        volume += sum((ai-oi)*ni for ai,oi,ni in zip(a,origin,normal))/6
        for i,j in zip(face,face[1:]+face[:1]):
            key = tuple(sorted((i,j)))
            edge_normals[key].append(tuple(n/length for n in normal))
            edge_faces[key].append(face_index)
    neighbors = defaultdict(list)
    for a,b in edge_faces.values():
        neighbors[a].append(b)
        neighbors[b].append(a)
    seen, stack = {0}, [0]
    while stack:
        for neighbor in neighbors[stack.pop()]:
            if neighbor not in seen:
                stack.append(neighbor)
                seen.add(neighbor)
    if len(seen)!=len(face_list):
        raise ValueError("Cut would leave disconnected wall surfaces")
    expected = solid["volume_m3"] - sum(host.intersection(c["profile"]).area*(c["top"]-c["bottom"]) for c in cuts)
    if not math.isclose(volume,expected,rel_tol=1e-8,abs_tol=1e-8) or volume <= 0:
        raise ValueError("Cut volume does not match opening dimensions")
    edges = [ij for ij,(a,b) in edge_normals.items() if sum(i*j for i,j in zip(a,b)) < .999999]
    # A door bottom can consume all prisms that used a particular vertex.
    used = sorted({i for tri in faces.values() for i in tri})
    renumber = {v:i for i,v in enumerate(used)}
    return dict(solid, vertices_m=[vertices[i] for i in used],
                triangles=[[renumber[i] for i in tri] for tri in faces.values()],
                edges=[[renumber[i] for i in edge] for edge in edges], volume_m3=volume)


def cut_profile(host, axis, start, end, offset, search, clearance):
    """Follow one continuous cross section through the specified host."""
    def xy(t,n):
        return [t,n] if axis==0 else [n,t]

    samples = []
    for fraction in (0,.12,.3,.5,.7,.88,1):
        t = start+(end-start)*fraction
        cross = host.intersection(LineString([xy(t,offset-search),xy(t,offset+search)]))
        intervals = []
        for segment in get_parts(cross):
            if segment.geom_type == "LineString" and segment.length>1e-8:
                bounds = sorted(p[1-axis] for p in segment.coords)
                intervals.append((bounds[0],bounds[-1]))
        if not intervals:
            raise ValueError("Host does not span both jambs")
        intervals.sort(key=lambda pair:max(pair[0]-offset,offset-pair[1],0))
        chosen = intervals[0]
        if max(chosen[0]-offset,offset-chosen[1],0) > search/2:
            raise ValueError("Host is offset from the A-106 span")
        if chosen[0] <= offset-search+1e-8 or chosen[1]>=offset+search-1e-8:
            raise ValueError("A wall face could not be resolved across the opening")
        samples.append(chosen)
    if max(a for a,b in samples) >= min(b for a,b in samples):
        raise ValueError("The opening crosses a return or changing host")
    lo,hi = min(a for a,b in samples)-clearance,max(b for a,b in samples)+clearance
    profile = box(*xy(start,lo),*xy(end,hi))
    cut = host.intersection(profile)
    rails = (LineString([xy(start,n),xy(end,n)]) for n in (lo,hi))
    if (cut.geom_type!="Polygon" or cut.area<1e-6 or
            any(host.intersection(rail).length>1e-8 for rail in rails)):
        raise ValueError("Cannot isolate one opening through the full wall thickness")
    return profile, cut, [xy(start,(lo+hi)/2),xy(end,(lo+hi)/2)]


def build_openings(scene, config, *, include_wall_bands=False):
    groups = dict(exterior=[scene["exterior"]], authored=list(scene["interior"]["solids"]),
                  drawing=list(scene["interior"]["drawing"]["solids"]))
    if config is None:
        return dict(records=[], walls=groups)
    if (config["floor_key"]!=scene["floor"] or config["page_id"]!=scene["page_id"]
            or config["image_sha256"]!=scene["images"]["sheet"][1]):
        raise ValueError("Opening bindings do not match the A-106 sheet")
    frame = scene["frames"]["drawing"]
    if any(not math.isfinite(config[key]) or config[key]<=0
           for key in ("normal_search_m","face_clearance_m","max_mark_deviation_m")):
        raise ValueError("Invalid opening review tolerances")
    hosts = [(name,i,s,footprint(s)) for name,solids in groups.items() for i,s in enumerate(solids)]
    reviewed_doors = config.get("reviewed_doors",{})
    marks = {r["id"]:r for r in scene["records"] if r["kind"] in ("door","window")}
    for key, reviewed in reviewed_doors.items():
        if not reviewed.get("standalone"):
            continue
        if key in marks:
            raise ValueError(f"Standalone reviewed doorway duplicates a saved mark: {key}")
        marks[key] = dict(id=key, label=reviewed["label"], kind="door", evidence=[])
    records, cuts = [], defaultdict(list)
    for mark in sorted(marks.values(),key=lambda r:r["label"]):
        reviewed = reviewed_doors.get(mark["id"])
        standalone = reviewed and reviewed.get("standalone")
        if standalone:
            points = [project(frame["sheet_to_xy"],p) for p in reviewed["sheet_px"]]
        else:
            points = [project(frame["trace_to_xy"],p) for p in mark["paths"][0]]
        record = dict(id=mark["id"], label=mark["label"], kind=mark["kind"], points_m=points,
                      evidence=mark["evidence"], status="unresolved", note="No reviewed A-106 host binding")
        records.append(record)
        if reviewed:
            span = points if standalone else [project(frame["sheet_to_xy"],p) for p in reviewed["sheet_px"]]
            line = LineString(span)
            profile = line.buffer(reviewed.get("trim_depth_m",config["review_depth_m"])/2,cap_style="flat")
            overlaps = {(name,i):poly.intersection(profile).area for name,i,_,poly in hosts}
            targets = [key for key,area in overlaps.items() if area>1e-8]
            lo,hi = scene["slab"]["top_m"],scene["elevation"]["z_m"]+config["defaults_m"]["door"]["head"]
            if line.length<.15 or any(name=="exterior" for name,_ in targets):
                record["note"]="Reviewed span is too short or reaches the exterior wall"
                continue
            if any(any(c["profile"].intersection(profile).area>1e-8 for c in cuts[target]) for target in targets):
                record["note"]="Reviewed span overlaps another opening"
                continue
            record.update(status="cut",reviewed_gap=True,span_m=span,width_m=line.length,
                          host_id="Owner-reviewed doorway",
                          host_layer=targets[0][0] if targets else "drawing",
                          host_components=[groups[name][i].get("ids",[]) for name,i in targets],
                          note=" ".join(filter(None,["Owner-marked A-106 jambs and swing.",
                                f"Source: {reviewed['source']}." if "source" in reviewed else None,
                                reviewed.get("fit_note"),"Head height is provisional."])),
                          handing=reviewed["handing"],sheet_px=reviewed["sheet_px"],sill_m=0.,
                          head_m=config["defaults_m"]["door"]["head"],bottom_m=lo,top_m=hi,
                          void_m=list(line.buffer(config["review_frame_depth_m"]/2,cap_style="flat").exterior.coords)[:-1],
                          trim_m=list(profile.exterior.coords)[:-1],
                          removed_volume_m3=sum(overlaps[t] for t in targets)*(hi-lo),
                          companion=reviewed.get("companion"))
            if not standalone:
                record["mark_width_m"]=math.dist(*points)
            if record["companion"]:
                other=next((r for r in scene["records"] if r["id"]==record["companion"]),None)
                if other:
                    record["evidence"]=sorted(set(record["evidence"]+other["evidence"]))
            for target in targets:
                cuts[target].append(dict(profile=profile,bottom=lo,top=hi,record=record))
            continue
        bind = config["bindings"].get(mark["id"])
        if bind is None:
            review = config["review"].get(mark["id"])
            if review:
                record.update(status=review["status"],note=review["note"])
                if review.get("sheet_px"):
                    record["span_m"]=[project(frame["sheet_to_xy"],p) for p in review["sheet_px"]]
            continue
        record.update(host_id=bind["host"],sheet_px=bind["sheet_px"],dimension_status="Provisional",
                      mark_width_m=math.dist(*points))
        try:
            axis = bind["axis"]
            if axis not in (0,1):
                raise ValueError("Invalid wall direction")
            ends = [project(frame["sheet_to_xy"],p) for p in bind["sheet_px"]]
            start,end = sorted(p[axis] for p in ends)
            offset = sum(p[1-axis] for p in ends)/2
            tolerance = config["max_mark_deviation_m"]
            if (end-start <= 0 or max(abs(p[1-axis]-offset) for p in points)>tolerance or
                    any(abs(u-v)>tolerance for u,v in zip(sorted(p[axis] for p in points),(start,end)))):
                raise ValueError("Saved mark and sheet jambs disagree. Check the width or position.")
            candidates = []
            for name,i,solid,poly in hosts:
                if bind["host"] not in solid.get("ids",[solid.get("id")]):
                    continue
                try:
                    profile, void, snapped = cut_profile(poly,axis,start,end,offset,
                                                            config["normal_search_m"],config["face_clearance_m"])
                except ValueError:
                    continue
                candidates.append((name,i,solid,profile,void,snapped))
            if len(candidates)!=1:
                raise ValueError("Unable to resolve one continuous host through the full span")
            name,i,solid,profile,void,snapped = candidates[0]
            if name!="exterior":
                if name=="drawing":
                    footprints = scene["interior"]["drawing"]["footprints_m"]
                    source_ids = [bind["host"],*bind.get("host_extensions",[])]
                    if any(key not in footprints for key in source_ids):
                        raise ValueError("Unknown drawing wall in opening binding")
                    source = union_all([Polygon(outer,holes) for key in source_ids
                                        for outer,*holes in footprints[key]])
                else:
                    source = Polygon(scene["interior"]["footprints_m"][bind["host"]])
                if void.difference(source).area > 1e-8:
                    raise ValueError("Opening extends beyond the bound source wall")
            if any((other,j)!=(name,i) and poly.intersection(profile).area>1e-8
                   for other,j,_,poly in hosts):
                raise ValueError("Cut footprint also intersects another wall")
            defaults = config["defaults_m"][mark["kind"]]
            sill,head = (bind.get(k+"_m",defaults[k]) for k in ("sill","head"))
            finish = scene["elevation"]["z_m"]
            lo = solid["bottom_m"] if mark["kind"]=="door" and sill==0 else finish+sill
            hi = finish+head
            if not solid["bottom_m"] <= lo < hi < solid["top_m"]:
                raise ValueError("Provisional sill or head falls outside the host")
            if any(c["profile"].intersection(profile).area>1e-8 for c in cuts[name,i]):
                raise ValueError("Cut overlaps another opening")
            jamb_note = bind.get("jamb_note","A-106 plan jambs.")
            record.update(status="cut",note=jamb_note+" Vertical dimensions are provisional.",
                          width_m=end-start, sill_m=sill, head_m=head, bottom_m=lo, top_m=hi,
                          host_layer=name, span_m=snapped, void_m=list(void.exterior.coords)[:-1],
                          removed_volume_m3=void.area*(hi-lo))
            cuts[name,i].append(dict(profile=profile,bottom=lo,top=hi,record=record))
        except ValueError as exc:
            record["note"]=str(exc)
    while True:
        variants, failed = {}, []
        for (name,i),items in cuts.items():
            affected = [c for c in items if c["record"]["status"]=="cut"]
            if not affected:
                continue
            try:
                variants[name,i] = cut_solid(groups[name][i],affected)
            except ValueError as exc:
                failed.extend((c["record"],str(exc)) for c in ([
                    c for c in affected if c["record"].get("reviewed_gap")] or affected))
        if not failed:
            for (name,i),mesh in variants.items():
                groups[name][i]=mesh
            break
        for record,note in failed:
            record.update(status="unresolved",note=note)
    result = dict(records=records, walls=groups)
    if include_wall_bands:
        # Use the same accepted profiles and heights as the reviewed solid mesh.
        # Walk needs polygon footprints at each height to resolve collisions.
        bands = []
        for name, i, solid, host in hosts:
            accepted = [c for c in cuts[name, i] if c["record"]["status"] == "cut"]
            levels = sorted({solid["bottom_m"], solid["top_m"],
                             *(z for c in accepted for z in (c["bottom"], c["top"]))})
            for low, high in zip(levels, levels[1:]):
                clear = union_all([c["profile"] for c in accepted if c["bottom"] <= low and high <= c["top"]])
                for part in get_parts(host.difference(clear)):
                    if part.geom_type == "Polygon" and part.area > 1e-10:
                        bands.append(dict(bottom_m=low, top_m=high, footprint=part, kind=name))
        result["wall_bands"] = bands
    return result
