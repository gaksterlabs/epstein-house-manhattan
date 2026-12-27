import sys,os; sys.path.insert(0,os.path.dirname(__file__))
import numpy as np,cv2
from v2lib import *
def lines(k,x0,x1,y0,y1):
    c=np.array(crop_ft(load(k),x0,x1,y0,y1).convert('L')).astype(np.float32)
    bg=cv2.GaussianBlur(c,(0,0),25); d=np.clip(bg-c,0,255)   # dark ink relative to local paper
    return cv2.GaussianBlur(d,(0,0),2.0)
def shift(ref,mov,win):
    A=lines(ref,*win); B=lines(mov,*win)
    W=np.eye(2,3,dtype=np.float32)
    try:
        cc,W=cv2.findTransformECC(A,B,W,cv2.MOTION_TRANSLATION,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-5),None,5)
    except cv2.error as e: return None
    return W[0,2]/24*12, -W[1,2]/24*12, cc   # inches: +x right, +y toward rear
wins={'elevator':(36,50,24,38),'svc-stair':(38,51,54,68)}
ref=sys.argv[1]
for name,w in wins.items():
    for k in sys.argv[2:]:
        r=shift(ref,k,w)
        print(f"{name:9s} {k:7s} vs {ref}: " + ("ECC failed" if r is None else f"dx={r[0]:+5.1f}in dy={r[1]:+5.1f}in corr={r[2]:.2f}"))
