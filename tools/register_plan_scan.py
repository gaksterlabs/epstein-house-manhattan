"""Preserve an annotated scan and fit owner-selected control points; never resample evidence."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil

import numpy as np
from PIL import Image
from rooms import ROOT, config, read_json, save_json, sha, evidence_schema


def fit_registration(control_points, kind="affine"):
    minimum=3 if kind=="affine" else 4
    if len(control_points)<minimum:
        raise ValueError(f"{kind} requires at least {minimum} noncollinear corresponding points")
    source=np.asarray([p["scan_px"] for p in control_points],dtype=float)
    target=np.asarray([p["floor_local"] for p in control_points],dtype=float)
    if source.shape!=(len(control_points),2) or target.shape!=source.shape or not np.isfinite(source).all() or not np.isfinite(target).all():
        raise ValueError("Expected finite 2D scan and floor-local control points")
    # Normalize coordinates before least squares to avoid pixel/metre conditioning errors.
    def normalize(points):
        center=points.mean(axis=0);radius=np.sqrt(((points-center)**2).sum(axis=1).mean())
        if radius<1e-12:raise ValueError("Degenerate control points")
        scale=math.sqrt(2)/radius
        matrix=np.array([[scale,0,-center[0]*scale],[0,scale,-center[1]*scale],[0,0,1]])
        homogeneous=np.c_[points,np.ones(len(points))]
        return (matrix@homogeneous.T).T[:,:2],matrix
    src,ns=normalize(source);dst,nt=normalize(target)
    if kind=="affine":
        design=np.c_[src,np.ones(len(src))]
        fitted,_,rank,_=np.linalg.lstsq(design,dst,rcond=None)
        if rank<3:raise ValueError("Collinear control points cannot define an affine registration")
        matrix=np.vstack([fitted.T,[0,0,1]])
    elif kind=="homography":
        rows=[]
        for (x,y),(u,v) in zip(src,dst):
            rows.extend([[-x,-y,-1,0,0,0,u*x,u*y,u],[0,0,0,-x,-y,-1,v*x,v*y,v]])
        design=np.asarray(rows)
        if np.linalg.matrix_rank(design)<8:raise ValueError("Degenerate homography control points")
        _,_,vh=np.linalg.svd(design,full_matrices=True);matrix=vh[-1].reshape(3,3)
    else:
        raise ValueError("Use affine or homography; nonuniform distortion requires an independently reviewed warp model")
    matrix=np.linalg.inv(nt)@matrix@ns
    if abs(matrix[2,2])<1e-12:raise ValueError("Unstable projective registration")
    matrix/=matrix[2,2]
    if abs(np.linalg.det(matrix))<1e-14:raise ValueError("Singular registration")
    def project(points,m):
        projected=(m@np.c_[points,np.ones(len(points))].T).T
        if (abs(projected[:,2])<1e-12).any():raise ValueError("Control point projects to infinity")
        return projected[:,:2]/projected[:,2,None]
    errors_px=np.linalg.norm(project(target,np.linalg.inv(matrix))-source,axis=1)
    errors_floor=np.linalg.norm(project(source,matrix)-target,axis=1)
    return {"matrix":matrix.tolist(),"residual_errors_px":errors_px.tolist(),
            "rms_error_px":float(np.sqrt(np.mean(errors_px**2))),"residual_errors_floor_units":errors_floor.tolist()}


def ingest(root, source, scan_id, floor_key, points_file, kind="affine"):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}",scan_id):raise ValueError("Use a simple stable scan ID")
    floor=next((f for f in config(root)[1] if f["key"]==floor_key),None)
    if not floor:raise ValueError("Unknown floor")
    with Image.open(source) as im:dimensions=list(im.size)
    points=read_json(points_file)
    fit=fit_registration(points,kind)
    relative=f"house-plan/_annotation-scans/originals/{scan_id}{source.suffix.lower()}"
    destination=root/relative
    checksum=sha(source)
    if destination.exists() and sha(destination)!=checksum:raise ValueError("Original scan ID already belongs to different evidence")
    record={"schema_version":"1.0.0","scan_id":scan_id,"original_path":relative,"sha256":checksum,
        "dimensions_px":dimensions,"floor_id":floor["floor_id"],"coordinate_frame":"floor_local",
        "floor_units":"metres" if floor["source_to_floor"] else "unresolved; control-point units must be documented",
        "control_points":points,"transform_type":kind,**fit,"review_status":"unreviewed","derivative_path":None,
        "notes":["Control-point fit does not establish scan accuracy or recover missing details.",
                 "Nonuniform scan distortion is not corrected by a global affine/homography.",
                 "Original evidence retained byte-for-byte; no enhanced or registered derivative generated."]}
    evidence_schema(root,"scan_registration",record)
    metadata=root/f"house-plan/_room-evidence/scan-registrations/{scan_id}.json"
    if metadata.exists() and read_json(metadata)!=record:raise ValueError("Registration exists; use a new revision ID to preserve earlier interpretations")
    destination.parent.mkdir(parents=True,exist_ok=True)
    if not destination.exists():shutil.copyfile(source,destination)
    save_json(metadata,record)
    return record


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("--scan-id",required=True)
    p.add_argument("--floor",required=True);p.add_argument("--points",type=Path,required=True)
    p.add_argument("--kind",choices=["affine","homography"],default="affine");p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    try:print(json.dumps(ingest(a.root,a.source,a.scan_id,a.floor,a.points,a.kind),indent=2))
    except (ValueError,OSError) as exc:p.exit(1,str(exc)+"\n")
