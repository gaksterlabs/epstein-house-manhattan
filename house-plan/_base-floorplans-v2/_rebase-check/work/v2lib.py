import numpy as np
from PIL import Image, ImageDraw
V='house-plan/_base-floorplans-v2/'
FLOORS={'cellar':'9E71-cellar','floor1':'9E71-1st-fbimarkup','floor2':'9E71-2nd-fbimarkup','floor3':'9E71-3rd-fbimarkup','floor4':'9E71-4th-fbimarkup','floor5':'9E71-5th-fbimarkup','floor6':'9E71-6th-fbimarkup','floor7':'9E71-7th','roof':'9E71-roof','subcellar':'9E71-subcellar'}
OX,OY,PPF=199.5,2603.5,24.0
def ft2px(x,y): return OX+PPF*x, OY-PPF*y
def load(k,guides=False): return Image.open(V+FLOORS[k]+('-guides' if guides else '-noguides')+'.png').convert('RGB')
def crop_ft(im,x0,x1,y0,y1,scale=1.0,grid=None):
    l,t=ft2px(x0,y1); r,b=ft2px(x1,y0)
    c=im.crop((int(l),int(t),int(r),int(b)))
    if grid:
        d=ImageDraw.Draw(c)
        import math
        for gx in np.arange(math.ceil(x0/grid)*grid,x1+1e-6,grid):
            px=ft2px(gx,0)[0]-int(l); d.line([(px,0),(px,c.height)],fill=(0,160,255) if gx%5 else (255,0,0),width=1)
        for gy in np.arange(math.ceil(y0/grid)*grid,y1+1e-6,grid):
            py=ft2px(0,gy)[1]-int(t); d.line([(0,py),(c.width,py)],fill=(0,160,255) if gy%5 else (255,0,0),width=1)
    if scale!=1: c=c.resize((int(c.width*scale),int(c.height*scale)))
    return c
def strip(ims,labels,gap=8):
    h=max(i.height for i in ims); W=sum(i.width for i in ims)+gap*(len(ims)-1)
    S=Image.new('RGB',(W,h+18),'white'); d=ImageDraw.Draw(S); x=0
    for im,l in zip(ims,labels): S.paste(im,(x,18)); d.text((x+2,2),l,fill='black'); x+=im.width+gap
    return S
