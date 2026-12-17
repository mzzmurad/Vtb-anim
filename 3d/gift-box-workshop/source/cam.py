import numpy as np
Wimg,Himg=1122,1402
YAW,PITCH,DIST,F,SX,SY=np.radians(41.04),np.radians(18.0),10.62,35.0,-0.0026,-0.2072
W,D=4.4,4.23
d=np.array([np.cos(PITCH)*np.cos(YAW),np.cos(PITCH)*np.sin(YAW),-np.sin(PITCH)])
POS=-d*DIST
RIGHT=np.cross(d,[0,0,1]); RIGHT/=np.linalg.norm(RIGHT); UP=np.cross(RIGHT,d)
def proj(P):
    v=np.asarray(P,float)-POS; z=v@d
    u=F/36*(v@RIGHT)/z+SX; w=F/36*(v@UP)/z+SY
    return np.round([Wimg/2+u*Himg, Himg/2-w*Himg],1)
def ray(px,py):
    u=(px-Wimg/2)/Himg-SX; w=(Himg/2-py)/Himg-SY
    r=d+RIGHT*u*36/F+UP*w*36/F; return r/np.linalg.norm(r)
def hit(px,py,n,c):
    """plane n.x=c"""
    r=ray(px,py); n=np.asarray(n,float); t=(c-n@POS)/(n@r); return np.round(POS+r*t,3)
def floor(px,py,z=0): return hit(px,py,(0,0,1),z)
def height(px,py,xy):
    n=np.array([d[0],d[1],0]); n/=np.linalg.norm(n)
    return hit(px,py,n,n@np.array([xy[0],xy[1],0]))
