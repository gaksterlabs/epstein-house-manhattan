"""Old trace frame -> v2 frame warp: homography + smoothed residual grid."""
import json,sys,os,cv2,numpy as np
from PIL import Image
OLD={'cellar':'cellar_editor_base','floor1':'floor1_editor_base','floor2':'floor2_editor_base','floor3':'floor3_editor_base','floor4':'floor4_editor_base','floor5':'floor5_editor_base','floor6':'floor6_editor_base','floor7':'floor7_editor_base','roof':'roof_editor_base','subcellar':'subcellar_editor_base'}
NEW={'cellar':'9E71-cellar','floor1':'9E71-1st-fbimarkup','floor2':'9E71-2nd-fbimarkup','floor3':'9E71-3rd-fbimarkup','floor4':'9E71-4th-fbimarkup','floor5':'9E71-5th-fbimarkup','floor6':'9E71-6th-fbimarkup','floor7':'9E71-7th','roof':'9E71-roof','subcellar':'9E71-subcellar'}
STEP,SIG,MIN_W=40,90.0,3.0
def matches(old,new):
    A=cv2.imread(old,0);B=cv2.imread(new,0); s=cv2.SIFT_create(30000)
    ka,da=s.detectAndCompute(A,None);kb,db=s.detectAndCompute(B,None)
    m=[x for x,y in cv2.BFMatcher().knnMatch(da,db,k=2) if x.distance<0.7*y.distance]
    pa=np.float64([ka[g.queryIdx].pt for g in m]);pb=np.float64([kb[g.trainIdx].pt for g in m])
    return pa,pb,A.shape[::-1]
def hom(H,p): q=np.c_[p,np.ones(len(p))]@H.T; return q[:,:2]/q[:,2:]
def grid_field(pa,res,size):
    w,h=size; gx=np.arange(0,w+STEP,STEP); gy=np.arange(0,h+STEP,STEP)
    G=np.zeros((len(gy),len(gx),2)); W=np.zeros((len(gy),len(gx)))
    for j,y in enumerate(gy):
        dy=(pa[:,1]-y)**2
        for i,x in enumerate(gx):
            wt=np.exp(-((pa[:,0]-x)**2+dy)/(2*SIG*SIG)); s=wt.sum(); W[j,i]=s
            G[j,i]=(wt[:,None]*res).sum(0)/max(s,1e-9)*min(1.0,s/MIN_W)  # fade to 0 where unsupported
    return gx,gy,G,W
def apply(model,p):
    H=np.array(model['homography']); q=hom(H,p)
    gx=np.array(model['grid_x']); gy=np.array(model['grid_y']); G=np.array(model['residual'])
    fx=np.clip((p[:,0]-gx[0])/STEP,0,len(gx)-1.001); fy=np.clip((p[:,1]-gy[0])/STEP,0,len(gy)-1.001)
    i=fx.astype(int); j=fy.astype(int); u=(fx-i)[:,None]; v=(fy-j)[:,None]
    r=(1-u)*(1-v)*G[j,i]+u*(1-v)*G[j,i+1]+(1-u)*v*G[j+1,i]+u*v*G[j+1,i+1]
    return q+r
def build(k,sp):
    old=f'house-plan/_base-floorplans/{OLD[k]}.png'; new=f'house-plan/_base-floorplans-v2/{NEW[k]}-noguides.png'
    pa,pb,size=matches(old,new); cv2.setRNGSeed(7)
    H,m=cv2.findHomography(pa,pb,cv2.RANSAC,8.0); m=m.ravel().astype(bool); pa,pb=pa[m],pb[m]
    # cross-validation: 80/20 split
    rng=np.random.default_rng(1); te=rng.random(len(pa))<0.2
    Ht,_=cv2.findHomography(pa[~te],pb[~te],0); rt=pb[~te]-hom(Ht,pa[~te])
    gx,gy,G,W=grid_field(pa[~te],rt,size)
    mt={'homography':Ht.tolist(),'grid_x':gx.tolist(),'grid_y':gy.tolist(),'residual':G.tolist()}
    e_h=np.linalg.norm(pb[te]-hom(Ht,pa[te]),axis=1); e_w=np.linalg.norm(pb[te]-apply(mt,pa[te]),axis=1)
    res=pb-hom(H,pa); gx,gy,G,W=grid_field(pa,res,size)
    model={'floor_key':k,'old_image':old,'new_image':new,'old_size_px':list(size),'new_size_px':[1600,2800],
           'homography':H.tolist(),'grid_step_px':STEP,'grid_x':gx.tolist(),'grid_y':gy.tolist(),'residual':np.round(G,3).tolist(),
           'support':np.round(W,2).tolist(),'inliers':int(m.sum()),
           'holdout_error_px':{'homography_median':float(np.median(e_h)),'homography_p95':float(np.percentile(e_h,95)),
                               'warp_median':float(np.median(e_w)),'warp_p95':float(np.percentile(e_w,95)),'warp_max':float(e_w.max())}}
    json.dump(model,open(f'{sp}/warp_{k}.json','w'))
    he=model['holdout_error_px']; print(f"{k:9s} inliers={model['inliers']:5d}  holdout homography med/p95={he['homography_median']:.2f}/{he['homography_p95']:.2f}px  warp med/p95/max={he['warp_median']:.2f}/{he['warp_p95']:.2f}/{he['warp_max']:.1f}px")
if __name__=='__main__':
    for k in sys.argv[2:]: build(k,sys.argv[1])
