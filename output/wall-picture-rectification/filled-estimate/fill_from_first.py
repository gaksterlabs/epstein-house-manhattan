"""Project actual first-view pixels into the second view's redacted region."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates, binary_dilation, binary_erosion
from scipy.optimize import least_squares

ROOT=Path(__file__).resolve().parent
PARENT=ROOT.parent

def fit(src,dst):
    a=[]; b=[]
    for (x,y),(u,v) in zip(src,dst):
        a.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
        b.extend([u,v])
    return np.append(np.linalg.lstsq(a,b,rcond=None)[0],1).reshape(3,3)

def matrix(p): return np.append(p,1).reshape(3,3)
def points(h,xy):
    p=h@np.column_stack([xy,np.ones(len(xy))]).T
    return (p[:2]/p[2]).T

def texture(im,sigma):
    g=np.asarray(im.convert('L'),dtype=float)/255
    g=gaussian_filter(g,1.5)
    avg=gaussian_filter(g,sigma)
    std=np.sqrt(np.maximum(gaussian_filter(g*g,sigma)-avg*avg,0)+.004)
    return (g-avg)/std

def main():
    old=Image.open(PARENT/'rectified-preview.png').convert('RGB')
    new=Image.open(PARENT/'second-angle/rectified-smooth.png').convert('RGB')
    osize=np.array(old.size); nsize=np.array(new.size)
    # Approximate manually identified landmarks, used only for initialization.
    a=np.array([[146,326],[205,320],[151,377],[209,369],[112,414],
                [150,443],[248,410],[199,595],[159,800],[212,850]],float)
    b=np.array([[153,264],[251,284],[181,337],[252,325],[138,373],
                [178,396],[325,374],[241,550],[194,734],[242,770]],float)
    init=fit(b/nsize,a/osize)
    src_tex=texture(old,12)
    dst_tex=texture(new,16)
    yy,xx=np.mgrid[270:795:3,85:345:3]
    xy=np.column_stack([xx.ravel(),yy.ravel()])
    strength=np.abs(dst_tex[yy,xx]).ravel()
    # Omit redaction, background and smooth areas; use shared visible content.
    raw=np.asarray(new)
    keep=(strength>.2)&(raw[yy,xx].mean(axis=2).ravel()>20)
    xy=xy[keep]
    target=dst_tex[xy[:,1],xy[:,0]]
    normxy=xy/nsize
    def residual(p):
        q=points(matrix(p),normxy)*osize
        sampled=map_coordinates(src_tex,[q[:,1],q[:,0]],order=1,mode='constant',cval=0)
        return sampled-target
    result=least_squares(residual,init.flatten()[:8],loss='soft_l1',f_scale=.3,
                         max_nfev=400,diff_step=1e-5,ftol=1e-5,xtol=1e-5,gtol=1e-5)
    normalized=matrix(result.x)
    h=np.diag([*osize,1])@normalized@np.diag([*(1/nsize),1])
    alignment=points(h,b)
    # Compose directly with the first room-photo transform; no repeated resampling.
    old_geometry=json.loads((PARENT/'geometry.json').read_text())
    old_h=np.array(old_geometry['room_to_output_homography'])
    new_to_room=np.linalg.inv(old_h)@h
    new_to_room/=new_to_room[2,2]
    first=Image.open(PARENT/'source-room.webp').convert('RGB')
    second_source=Image.open(PARENT/'second-angle/source-redacted.png').convert('RGB')
    second_geometry=json.loads((PARENT/'second-angle/geometry.json').read_text())
    new_h=np.array(second_geometry['source_to_output_homography'])
    new_inv=np.linalg.inv(new_h); new_inv/=new_inv[2,2]
    # Source-space black box, conservatively including its antialiased rim.
    source_mask=Image.new('L',second_source.size)
    ImageDraw.Draw(source_mask).rectangle((337,143,414,219),fill=255)
    mask=source_mask.transform(new.size,Image.Transform.PERSPECTIVE,
          tuple(new_inv.flatten()[:8]),Image.Resampling.NEAREST)
    mask_array=np.asarray(mask)>0
    mask_array=binary_dilation(mask_array,iterations=1)
    mask=Image.fromarray((mask_array*255).astype('uint8'))
    mask.save(ROOT/'replacement-mask.png')
    # The approximation has a hard source boundary, deliberately not inpainted.
    for mode,name in [(Image.Resampling.NEAREST,'nearest'),(Image.Resampling.BICUBIC,'smooth')]:
        background=Image.open(PARENT/f'second-angle/rectified-{name}.png').convert('RGB')
        patch=first.transform(new.size,Image.Transform.PERSPECTIVE,
                             tuple(new_to_room.flatten()[:8]),mode)
        background.paste(patch,(0,0),mask)
        background.save(ROOT/f'filled-{name}.png')
    # Exact provenance check for every replaced nearest-neighbour output pixel.
    ys,xs=np.nonzero(mask_array)
    q=new_to_room@np.stack([xs+.5,ys+.5,np.ones(len(xs))])
    sx,sy=np.floor(q[:2]/q[2]).astype(int)
    assert ((sx>=0)&(sx<first.width)&(sy>=0)&(sy<first.height)).all()
    filled=np.array(Image.open(ROOT/'filled-nearest.png'))
    assert np.array_equal(filled[ys,xs],np.array(first)[sy,sx])
    untouched=np.array(Image.open(PARENT/'second-angle/rectified-nearest.png'))
    assert np.array_equal(filled[~mask_array],untouched[~mask_array])
    # Label the estimate in the image itself, including a visible region outline.
    panel=Image.open(ROOT/'filled-smooth.png').convert('RGB')
    edge=mask_array & ~binary_erosion(mask_array,iterations=2)
    ar=np.array(panel); ar[edge]=[244,177,59]; panel=Image.fromarray(ar)
    card=Image.new('RGB',(panel.width,970),'#f3f1eb')
    card.paste(panel,(0,70))
    draw=ImageDraw.Draw(card)
    font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',18)
    small=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',15)
    draw.text((12,10),'Approximate fill from the first photograph',font=font,fill='#222222')
    draw.text((12,38),'Gold outline = transferred, low-detail source area',font=small,fill='#333333')
    card.save(ROOT/'filled-estimate-labelled.png')
    # Save a registration overlay to review continuity outside the replacement.
    projected=first.transform(new.size,Image.Transform.PERSPECTIVE,
                             tuple(new_to_room.flatten()[:8]),Image.Resampling.BICUBIC)
    Image.blend(projected,new,.5).save(ROOT/'alignment-review.png')
    metadata={'initial_old_landmarks':a.tolist(),'initial_new_landmarks':b.tolist(),
       'optimized_old_positions_at_new_landmarks':alignment.tolist(),
       'optimization_success':bool(result.success),'optimizer_message':result.message,
       'initial_texture_residual_rms':float(np.sqrt(np.mean(residual(init.flatten()[:8])**2))),
       'final_texture_residual_rms':float(np.sqrt(np.mean(result.fun**2))),
       'visible_texture_samples':len(xy),'new_rectified_to_first_room_homography':new_to_room.tolist(),
       'source_redaction_mask_xyxy':[337,143,414,219],
       'replacement_pixel_checks':len(xs),'unique_first_photo_pixels_in_patch':len(set(zip(sx.tolist(),sy.tolist()))),
       'source_patch_bbox_xyxy':[int(sx.min()),int(sy.min()),int(sx.max()),int(sy.max())],
       'limitations':['A source-pixel transplant, not recovery of pixels underneath the redaction.',
        'Registration uses visible surrounding features; hidden-region placement remains approximate.',
        'The first photograph is severely foreshortened and supplies very little facial detail.',
        'Source lighting, glare and blur are retained; no identity inference or invented facial detail.',
        'Nearest output copies exact first-source RGB values; smooth preview interpolates.']}
    (ROOT/'provenance.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    print(json.dumps(metadata,indent=2))

if __name__=='__main__': main()
