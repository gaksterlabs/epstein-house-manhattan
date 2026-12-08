"""Rectify the redacted second angle without generating or combining content."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source-redacted.png'
QUAD = np.array([[310,124],[500,11],[485,683],[266,630]], dtype=float)

def metric(quad, centre):
    q = np.column_stack([quad, np.ones(4)])
    vh = np.cross(np.cross(q[0],q[1]), np.cross(q[3],q[2])); vh /= vh[2]
    vv = np.cross(np.cross(q[0],q[3]), np.cross(q[1],q[2])); vv /= vv[2]
    f2 = -np.dot(vh[:2]-centre, vv[:2]-centre)
    if f2 <= 0: raise ValueError('No real focal length under these assumptions')
    f = np.sqrt(f2)
    ki = np.linalg.inv(np.array([[f,0,centre[0]],[0,f,centre[1]],[0,0,1]]))
    a,b = ki@vh,ki@vv
    a/=np.linalg.norm(a); b/=np.linalg.norm(b)
    n=np.cross(a,b)
    r=(ki@q.T).T
    p=r@np.array([a,b,n]).T
    p=p[:,:2]/p[:,2,None]
    ratio=np.linalg.norm(p[1]-p[0])/np.linalg.norm(p[3]-p[0])
    return float(ratio),float(f),vh.tolist(),vv.tolist()

def homography(src,dst):
    matrix=[]; values=[]
    for (x,y),(u,v) in zip(src,dst):
        matrix.extend([[x,y,1,0,0,0,-u*x,-u*y], [0,0,0,x,y,1,-v*x,-v*y]])
        values.extend([u,v])
    return np.append(np.linalg.solve(matrix,values),1).reshape(3,3)

def main():
    src=Image.open(SOURCE).convert('RGB')
    centre=np.array(src.size,dtype=float)/2
    ratio,f,vh,vv=metric(QUAD,centre)
    size=(round(900*ratio),900)
    # Pixel-edge coordinates keep the sampled image inside the selected surface.
    dst=np.array([[0,0],[size[0],0],[size[0],size[1]],[0,size[1]]],float)
    h=homography(QUAD,dst)
    inv=np.linalg.inv(h); inv/=inv[2,2]
    coeff=tuple(inv.flatten()[:8])
    for name,mode in [('rectified-nearest.png',Image.Resampling.NEAREST),
                      ('rectified-smooth.png',Image.Resampling.BICUBIC)]:
        src.transform(size,Image.Transform.PERSPECTIVE,coeff,mode).save(ROOT/name)
    # Check every output pixel in bounded rows, not only a sparse sample.
    near=np.array(Image.open(ROOT/'rectified-nearest.png'))
    original=np.array(src)
    checked=0; redaction_checked=0
    for y in range(size[1]):
        dest=np.stack([np.arange(size[0])+.5,np.full(size[0],y+.5),np.ones(size[0])])
        q=inv@dest
        coords=np.floor(q[:2]/q[2]).astype(int)
        xsrc,ysrc=coords
        assert ((xsrc>=0)&(xsrc<src.width)&(ysrc>=0)&(ysrc<src.height)).all()
        assert np.array_equal(near[y],original[ysrc,xsrc])
        # Interior of the photographed redaction remains exactly black.
        red=(xsrc>=343)&(xsrc<=407)&(ysrc>=150)&(ysrc<=211)
        assert (near[y,red]==0).all()
        redaction_checked+=int(red.sum())
        checked+=size[0]
    for a,b in zip(QUAD,dst):
        z=h@np.append(a,1)
        assert np.allclose(z[:2]/z[2],b,atol=1e-8)
    # Deterministic sensitivity exercise, not a probabilistic confidence interval.
    rng=np.random.default_rng(31)
    ratios=[]
    for _ in range(2000):
        perturbed=QUAD+rng.uniform(-3,3,QUAD.shape)
        principal=centre+rng.uniform(-.05,.05,2)*src.size
        try: ratios.append(metric(perturbed,principal)[0])
        except ValueError: pass
    controls=src.copy(); d=ImageDraw.Draw(controls)
    polygon=[tuple(p) for p in QUAD.astype(int)]
    d.line(polygon+[polygon[0]],fill='#00ffcc',width=2)
    for i,(x,y) in enumerate(polygon):
        d.ellipse((x-4,y-4,x+4,y+4),fill='#00ffcc')
        d.text((x+7,max(2,y-16)),['TL','TR','BR','BL'][i],fill='white',stroke_width=1,stroke_fill='black')
    controls.save(ROOT/'geometry-controls.png')
    metadata={
        'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'source_size':src.size,'quad_tl_tr_br_bl':QUAD.tolist(),
        'estimated_full_picture_width_over_height':ratio,
        'conditional_focal_length_pixels':f,'principal_point':centre.tolist(),
        'horizontal_vanishing_point':vh,'vertical_vanishing_point':vv,
        'source_to_output_homography':h.tolist(),'output_size':size,
        'exact_inverse_mapped_pixel_checks':checked,'black_redaction_pixel_checks':redaction_checked,
        'sensitivity_exercise':{'draws':2000,'corner_perturbation_pixels':3,
            'principal_point_perturbation_fraction_of_image_dimensions':.05,
            'observed_min_ratio':min(ratios),'observed_max_ratio':max(ratios),
            'interpretation':'illustrative sampled sensitivity, not confidence bounds or guaranteed extrema'},
        'assumptions':['flat rectangular picture','square pixels','zero skew',
            'principal point at image centre','rectilinear lens with no distortion correction'],
        'limitations':['Manual corner locations are uncertain in dark areas.',
            'Camera intrinsics and original crop are unknown.',
            'Black redaction is retained; no pixels from the first view are inserted.',
            'The first estimate had incomplete boundaries and should be superseded by this one.',
            'No generative processing, brightness correction, sharpening or missing detail recovery.'],
    }
    (ROOT/'geometry.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    print(json.dumps(metadata,indent=2))

if __name__=='__main__': main()
