import numpy as np
from scipy.optimize import least_squares
Wimg,Himg=1122,1402
W=4.4
def cam(params):
    yaw,pitch,dist,f,sx,sy,D=params[:7]
    # camera looks toward origin target(0,0,tz)
    tz=0.0
    d=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),-np.sin(pitch)])
    pos=np.array([0,0,tz])-d*dist
    right=np.cross(d,[0,0,1]); right/=np.linalg.norm(right)
    up=np.cross(right,d)
    return pos,d,right,up
def proj(params,P):
    pos,d,right,up=cam(params); f=params[3]; sx,sy=params[4],params[5]
    v=np.asarray(P)-pos
    z=v@d; x=v@right; y=v@up
    u=f/36*x/z+sx; w=f/36*y/z+sy
    return np.stack([Wimg/2+u*Himg, Himg/2-w*Himg],-1)
obs={'L':(160,1005),'F':(585,1163),'R':(935,975)}
bench=[(205,1000),(405,978)]
def res(p):
    D=p[6]; xs=p[7:9]
    pts=[(-W/2,D/2,0),(-W/2,-D/2,0),(W/2,-D/2,0)]
    r=list((proj(p,pts)-np.array(list(obs.values()))).ravel())
    bp=[(xs[0],D/2-0.6,0),(xs[1],D/2-0.6,0)]
    r+=list((proj(p,bp)-np.array(bench)).ravel())
    r.append((p[3]-50)*0.5)  # soft prior focal ~50
    return r
p0=[np.radians(40),np.radians(25),16,50,0,-0.2,4.4,-1.5,0.3]
s=least_squares(res,p0)
p=s.x
print('yaw',np.degrees(p[0]),'pitch',np.degrees(p[1]),'dist',p[2],'f',p[3],'shift',p[4],p[5],'D',p[6],'bench x',p[7:9])
print('resid',np.round(s.fun,1))
np.save('/tmp/claude-0/s/044527415873/scratchpad/build/cam.npy',p)
