import numpy as np, json
from scipy.optimize import least_squares
W=H=1024; HW=0.21; Z=np.array([0,0,1.])
def cam(c):
    th,phi,dist,f,sx,sy,tx,ty=c[:8]
    d=np.array([np.cos(th)*np.cos(phi),np.cos(th)*np.sin(phi),-np.sin(th)])
    pos=np.array([tx,ty,0])-d*dist; r=np.cross(d,Z); r/=np.linalg.norm(r); u=np.cross(r,d); return pos,d,r,u,f,sx,sy
def proj(c,P):
    pos,d,r,u,f,sx,sy=cam(c); v=np.asarray(P)-pos; z=v@d
    return np.array([W/2+(f/36*(v@r)/z+sx)*H, H/2-(f/36*(v@u)/z+sy)*H])
back=[(100,560),(390,442),(660,330),(920,215)]
front=[(250,940),(520,800),(880,645)]
roller=((215,535),(753,734))
def res(p):
    c=p[:8]; xs=p[8:]; r=[]; k=0
    for q in back: r+=list(proj(c,(xs[k],HW+0.01,0.02))-q); k+=1
    for q in front: r+=list(proj(c,(xs[k],-HW-0.01,0.02))-q); k+=1
    r+=list(proj(c,(xs[k],HW,0))-roller[0]); r+=list(proj(c,(xs[k],-HW,0))-roller[1])
    r.append((p[3]-50)*0.2); r+= [p[4]*300, p[5]*300]
    return r
best=None
for phi0 in np.radians([-60,-30,0,30,60,120,150]):
  for th0 in np.radians([30,50,70]):
    p0=[th0,phi0,1.5,50,0,0,0,0]+[0.0]*8
    lo=[np.radians(5),-10,0.3,15,-0.5,-0.5,-50,-5]+[-60]*8; hi=[np.radians(89),10,20,250,0.5,0.5,50,5]+[60]*8
    p0=np.clip(p0,np.array(lo)+1e-6,np.array(hi)-1e-6)
    s=least_squares(res,p0,bounds=(lo,hi))
    if best is None or s.cost<best.cost: best=s
p=best.x
print('theta',np.degrees(p[0]),'phi',np.degrees(p[1])%360,'dist',p[2],'f',p[3],'shift',p[4],p[5])
print('target',p[6],p[7]); print('xs',np.round(p[8:],3)); print('resid',np.round(best.fun[:-1],1).reshape(-1,2).tolist())
json.dump(dict(theta=p[0],phi=p[1],dist=p[2],f=p[3],sx=p[4],sy=p[5],tx=p[6],ty=p[7],xs=list(p[8:])),open(__import__('os').path.join(__import__('os').path.dirname(__file__),'fit.json'),'w'))
