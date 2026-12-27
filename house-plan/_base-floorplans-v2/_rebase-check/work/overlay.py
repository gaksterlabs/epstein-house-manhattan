import sys,os,json,sqlite3,numpy as np
sys.path.insert(0,os.path.dirname(__file__))
from warp import apply,OLD,NEW
from PIL import Image,ImageDraw
sp,out=sys.argv[1],sys.argv[2]
geom=json.load(open(sp+'/geom.json'))
db=sqlite3.connect('house-plan/_review-data/annotations.sqlite3')
ann={}
for kind,fk,p in db.execute("select kind,floor_key,payload from annotations where deleted=0"):
    ann.setdefault(fk,[]).append((kind,json.loads(p)))
S=0.5
def draw(im,polys,pts,lines,f):
    im=im.convert('RGB').resize((int(im.width*S),int(im.height*S))); d=ImageDraw.Draw(im,'RGBA')
    for r in polys: d.line([tuple(np.array(p)*S) for p in f(np.array(r))],fill=(255,0,200,255),width=2)
    for l in lines:
        q=f(np.array(l)); d.line([tuple(p*S) for p in q]+([tuple(q[0]*S)] if len(q)>2 else []),fill=(0,120,255,230),width=1)
    for p in pts:
        x,y=f(np.array([p]))[0]*S; d.ellipse([x-3,y-3,x+3,y+3],fill=(255,120,0,230))
    return im
for k in sys.argv[3:]:
    model=json.load(open(f'{sp}/warp_{k}.json'))
    polys=[r for s in geom[k]['spaces'] for r in s['rings']]
    pts=[(p['x_px'],p['y_px']) for kind,p in ann.get(k,[]) if kind=='camera']
    lines=[p['points_px'] for kind,p in ann.get(k,[]) if kind!='camera' and p.get('points_px')]
    A=draw(Image.open(model['old_image']),polys,pts,lines,lambda a:a)
    B=draw(Image.open(model['new_image']),polys,pts,lines,lambda a:apply(model,a))
    C=Image.new('RGB',(A.width+B.width+20,max(A.height,B.height)),'white'); C.paste(A,(0,0)); C.paste(B,(A.width+20,0))
    C.save(f'{out}/{k}-old-vs-v2.png'); print(k,len(polys),'rooms',len(pts),'cameras',len(lines),'shapes')
