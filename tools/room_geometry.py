"""Geometry adapters for evidence masks. All raster coordinates are native pixels."""
import math
import re
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import Polygon, MultiPolygon, Point, mapping, shape
from shapely.ops import unary_union

IDENTITY = [1, 0, 0, 1, 0, 0]  # SVG affine order: a,b,c,d,e,f
NS = "{http://www.w3.org/2000/svg}"


def fit_axis_aligned_registration(control_points, check_points=()):
    """Fit independent X/Y scale and translation from authored SVG/raster correspondences."""
    if len(control_points)<4:
        raise ValueError("Use at least four distributed control points")
    for record in [*control_points,*check_points]:
        if any(len(record[key])!=2 or not all(math.isfinite(v) for v in record[key])
               for key in ("svg","source_px")):
            raise ValueError("Registration points must be finite 2D coordinates")
    coefficients=[]
    for axis in (0,1):
        src=[p["svg"][axis] for p in control_points]
        dst=[p["source_px"][axis] for p in control_points]
        center=sum(src)/len(src);target=sum(dst)/len(dst)
        variance=sum((v-center)**2 for v in src)
        if variance<1e-12:raise ValueError("Registration control points must span both axes")
        scale=sum((x-center)*(y-target) for x,y in zip(src,dst))/variance
        if scale<=0:raise ValueError("Axis-aligned registration must preserve source orientation")
        coefficients.append((scale,target-scale*center))
    (sx,tx),(sy,ty)=coefficients;matrix=[sx,0,0,sy,tx,ty]
    def residuals(records):
        return [math.dist(point(matrix,r["svg"]),r["source_px"]) for r in records]
    fitted=residuals(control_points);checked=residuals(check_points)
    return {"svg_to_source":matrix,"residual_errors_px":fitted,
            "rms_error_px":math.sqrt(sum(v*v for v in fitted)/len(fitted)),
            "check_residual_errors_px":checked,
            "check_rms_error_px":math.sqrt(sum(v*v for v in checked)/len(checked)) if checked else None,
            "check_max_error_px":max(checked) if checked else None}


def point(matrix, xy):
    a, b, c, d, e, f = matrix
    x, y = xy
    return [a*x + c*y + e, b*x + d*y + f]


def compose(left, right):
    a, b, c, d, e, f = left
    g, h, i, j, k, l = right
    return [a*g+c*h, b*g+d*h, a*i+c*j, b*i+d*j, a*k+c*l+e, b*k+d*l+f]


def inverse(m):
    a, b, c, d, e, f = m
    det = a*d-b*c
    if abs(det) < 1e-14:
        raise ValueError("Singular coordinate transform")
    return [d/det, -b/det, -c/det, a/det, (c*f-d*e)/det, (b*e-a*f)/det]


def transform(geometry, matrix):
    a, b, c, d, e, f = matrix
    return affinity.affine_transform(geometry, [a, c, b, d, e, f])


def svg_transform(text):
    result = IDENTITY
    remainder = text or ""
    for match in re.finditer(r"([a-zA-Z]+)\s*\(([^)]*)\)", remainder):
        name, raw = match.groups()
        values = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?", raw)]
        if name == "matrix" and len(values) == 6:
            m = values
        elif name == "translate" and len(values) in (1, 2):
            m = [1, 0, 0, 1, values[0], values[1] if len(values) == 2 else 0]
        elif name == "scale" and len(values) in (1, 2):
            m = [values[0], 0, 0, values[-1], 0, 0]
        elif name == "rotate" and len(values) in (1, 3):
            angle = math.radians(values[0]); c, s = math.cos(angle), math.sin(angle)
            m = [c, s, -s, c, 0, 0]
            if len(values) == 3:
                x, y = values[1:]
                m = compose([1, 0, 0, 1, x, y], compose(m, [1, 0, 0, 1, -x, -y]))
        elif name in ("skewX", "skewY") and len(values) == 1:
            t = math.tan(math.radians(values[0]))
            m = [1, 0, t, 1, 0, 0] if name == "skewX" else [1, t, 0, 1, 0, 0]
        else:
            raise ValueError(f"Unsupported SVG transform: {name}({raw})")
        result = compose(result, m)
    if re.sub(r"[\s,]", "", re.sub(r"[a-zA-Z]+\s*\([^)]*\)", "", remainder)):
        raise ValueError("Malformed SVG transform")
    return result


def valid_geometry(value, bounds=None):
    g = shape(value) if isinstance(value, dict) else value
    if g.geom_type not in ("Polygon", "MultiPolygon") or g.is_empty or not g.is_valid or g.area <= 0:
        raise ValueError("Expected valid nonempty Polygon or MultiPolygon; no automatic repair is applied")
    if not all(math.isfinite(n) for n in g.bounds):
        raise ValueError("Geometry contains nonfinite coordinates")
    if bounds:
        x0, y0, x1, y1 = g.bounds
        if x0 < 0 or y0 < 0 or x1 > bounds[0] or y1 > bounds[1]:
            raise ValueError(f"Geometry outside source bounds {bounds}: {g.bounds}")
    return g


def rings_geometry(rings, fill_rule="nonzero"):
    """Respect nested SVG winding, including islands. Reject crossing subpaths."""
    records = []
    for ring in rings:
        p = valid_geometry(Polygon(ring))
        sign = 1 if p.exterior.is_ccw else -1
        records.append((p, sign))
    records.sort(key=lambda r: -r[0].area)
    result = Polygon()
    previous = []
    for p, sign in records:
        parents = []
        for parent, parent_sign in previous:
            if parent.contains(p):
                parents.append(parent_sign)
            elif parent.intersection(p).area > 1e-8:
                raise ValueError("Crossing/duplicate SVG subpaths require explicit mask review")
        before = len(parents) % 2 if fill_rule == "evenodd" else sum(parents)
        after = (len(parents)+1) % 2 if fill_rule == "evenodd" else before+sign
        if before == 0 and after != 0:
            result = result.union(p)
        elif before != 0 and after == 0:
            result = result.difference(p)
        previous.append((p, sign))
    return valid_geometry(result)


def path_geometry(d, matrix=IDENTITY, tolerance=0.2, fill_rule="nonzero"):
    """Flatten curves adaptively in target units; original commands are retained elsewhere."""
    # The read-only review server needs stored geometry, not SciPy's SVG-processing stack.
    from svgpathtools import parse_path, Line
    rings = []
    for subpath in parse_path(d).continuous_subpaths():
        if not subpath.isclosed():
            raise ValueError("Open SVG path is not an extraction boundary")
        ring = []
        for segment in subpath:
            def sample(t):
                z = segment.point(t)
                return point(matrix, (z.real, z.imag))

            def flatten(lo, hi, start, end, depth=0):
                # Quarter points prevent an S curve with a collinear midpoint being lost.
                error = max(math.dist(sample(lo+(hi-lo)*f),
                                      [start[i]+(end[i]-start[i])*f for i in (0, 1)])
                            for f in (0.25, 0.5, 0.75))
                if error <= tolerance or isinstance(segment, Line):
                    return [end]
                if depth >= 20:
                    raise ValueError("Curve flattening tolerance could not be met")
                mid = (lo+hi)/2; center = sample(mid)
                return flatten(lo, mid, start, center, depth+1)+flatten(mid, hi, center, end, depth+1)

            start, end = sample(0), sample(1)
            if not ring:
                ring.append(start)
            ring.extend(flatten(0, 1, start, end))
        rings.append(ring)
    return rings_geometry(rings, fill_rule)


def element_geometry(element, matrix):
    tag = element.tag.removeprefix(NS)
    style = dict(part.split(":", 1) for part in element.get("style", "").split(";") if ":" in part)
    rule = element.get("fill-rule", style.get("fill-rule", "nonzero"))
    if tag == "path":
        return path_geometry(element.get("d", ""), matrix, fill_rule=rule)
    if tag == "polygon":
        nums = [float(n) for n in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", element.get("points", ""))]
        if len(nums) % 2:
            raise ValueError("Odd polygon coordinate count")
        return valid_geometry(Polygon([point(matrix, nums[i:i+2]) for i in range(0, len(nums), 2)]))
    if tag == "rect":
        x, y, w, h = [float(element.get(k, 0)) for k in ("x", "y", "width", "height")]
        if element.get("rx") or element.get("ry"):
            raise ValueError("Rounded SVG rectangles need an explicit path boundary")
        return valid_geometry(Polygon([point(matrix, p) for p in [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]]))
    if tag in ("circle", "ellipse"):
        x, y = float(element.get("cx", 0)), float(element.get("cy", 0))
        rx = float(element.get("r", element.get("rx", 0)))
        ry = float(element.get("r", element.get("ry", 0)))
        d = f"M{x-rx} {y} A{rx} {ry} 0 1 0 {x+rx} {y} A{rx} {ry} 0 1 0 {x-rx} {y}Z"
        return path_geometry(d, matrix)
    raise ValueError(f"Unsupported room boundary element {tag}")


def read_svg(path):
    """Read only explicitly designated spaces/labels layers, never title-block letters."""
    root = ET.parse(path).getroot()
    spaces, labels, seen = [], [], set()
    warnings = []
    boundary_elements = {id(e) for layer in root.iter() if layer.get("id") == "spaces"
                         for e in layer if e.tag.removeprefix(NS) in ("path", "polygon", "rect", "circle", "ellipse")}

    def walk(e, parent=IDENTITY, layer=None):
        matrix = compose(parent, svg_transform(e.get("transform")))
        layer = e.get("id") if e.get("id") in ("spaces", "labels") else layer
        tag = e.tag.removeprefix(NS)
        if id(e) in boundary_elements:
            g = element_geometry(e, matrix)
            # Cellar draws identical white and tinted polygons for styling.
            key = g.normalize().wkb
            if key not in seen:
                spaces.append({"geometry": g, "element": e, "matrix": matrix,
                               "source_index": len(spaces), "source_label": None})
                seen.add(key)
        if layer == "labels" and tag == "text":
            text = "".join(e.itertext()).strip()
            is_code = "zcode" in e.get("class", "").split() or (
                e.get("font-weight") == "bold" and float(e.get("font-size", 0)) >= 20)
            if is_code and re.fullmatch(r"[A-Z]{1,4}", text):
                labels.append({"text": text, "point": point(matrix, [float(e.get("x", 0)), float(e.get("y", 0))])})
        for child in e:
            walk(child, matrix, layer)
    walk(root)
    for label in labels:
        hits = [s for s in spaces if s["geometry"].covers(Point(label["point"]))]
        if len(hits) != 1:
            warnings.append(f"SVG label {label['text']} has {len(hits)} containing boundaries; unresolved")
        elif hits[0]["source_label"] not in (None, label["text"]):
            raise ValueError("Conflicting SVG room identifiers in the same boundary")
        else:
            hits[0]["source_label"] = label["text"]
    return {"view_box": [float(v) for v in root.get("viewBox").split()],
            "spaces": spaces, "labels": labels, "warnings": warnings}


def bbox(geometry, dimensions):
    x0, y0, x1, y1 = valid_geometry(geometry, dimensions).bounds
    return [math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1)]


def raster_mask(geometry, box):
    """Binary mask, native resolution. Pillow scan conversion; no image resampling."""
    x0, y0, x1, y1 = box
    result = Image.new("L", (x1-x0, y1-y0))
    components = list(geometry.geoms) if geometry.geom_type == "MultiPolygon" else [geometry]
    # Union component masks separately so a hole cannot erase another component.
    from PIL import ImageChops
    for polygon in components:
        component = Image.new("L", result.size)
        draw = ImageDraw.Draw(component)
        draw.polygon([(x-x0, y-y0) for x,y in polygon.exterior.coords], fill=255)
        for hole in polygon.interiors:
            draw.polygon([(x-x0, y-y0) for x,y in hole.coords], fill=0)
        result = ImageChops.lighter(result, component)
    return result


def building_bearing(dx, dy, rear_bearing):
    if dx == dy == 0:
        raise ValueError("A zero vector has no bearing")
    return (rear_bearing + math.degrees(math.atan2(dx, dy))) % 360


def geometry_path(g):
    polys = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    return " ".join("M"+" L".join(f"{x:.6f},{y:.6f}" for x,y in ring.coords)+" Z"
                    for p in polys for ring in [p.exterior, *p.interiors])
