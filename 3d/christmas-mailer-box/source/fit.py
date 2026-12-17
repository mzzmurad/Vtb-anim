import numpy as np, json
from scipy.optimize import least_squares
W=H=1254; S=0.30; h=S/2
Z=np.array([0,0,1.])
def camproj(c,P):
    yaw,pitch,dist,f,sx,sy=c[:6]; tx=ty=0
    d=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),-np.sin(pitch)])
    pos=np.array([tx,ty,0])-d*dist
    r=np.cross(d,Z); r/=np.linalg.norm(r); u=np.cross(r,d)
    v=np.asarray(P)-pos; z=v@d
    return np.stack([W/2+(f/36*(v@r)/z+sx)*H, H/2-(f/36*(v@u)/z+sy)*H],-1)
def fold(n,a): return np.array(n)*np.cos(a)+Z*np.sin(a)
def model(p):
    c=p[:6]; h1,a1,h2,a2,hl,al,d1,b1,d2,b2,hy=p[6:]
    L=np.array([-h,hy,0]);F=np.array([-h,-hy,0]);R=np.array([h,-hy,0]);B=np.array([h,hy,0])
    u1=fold((0,1,0),a1); u2=fold((0,1,0),a1+a2); ul=fold((1,0,0),al); f1=fold((-1,0,0),b1); f2=fold((0,-1,0),b2)
    P={'L':L,'F':F,'R':R,'B':B,'LWcL':L+h1*u1,'LWcR':B+h1*u1,'LWtL':L+h1*u1+h2*u2,'LWtR':B+h1*u1+h2*u2,
       'LidL':B+hl*ul,'LidR':R+hl*ul,'FLv':F+d1*f1,'FLfar':L+d1*f1,'FRf':F+d2*f2,'FRr':R+d2*f2}
    return c,P
obs={'L':(350,900),'F':(637,977),'R':(900,831),'B':(635,785),'LWcL':(200,680),'LWcR':(505,600),'LWtL':(192,535),'LWtR':(505,470),
     'LidL':(703,566),'LidR':(955,600),'FLv':(455,1080),'FLfar':(160,985),'FRf':(893,1013),'FRr':(1088,850)}
wt={'FLfar':0.5}
def res(p):
    c,P=model(p); r=[]
    for k,o in obs.items(): r+=list((camproj(c,P[k])-np.array(o))*wt.get(k,1))
    r.append((p[3]-50)*0.05)   # mild prior towards a 50 mm lens
    return r
p0=[np.radians(40),np.radians(30),1.3,50,0,0, 0.2,np.radians(120),0.1,np.radians(-30),0.2,np.radians(100),0.2,0.05,0.2,0.05,0.15]
s=least_squares(res,p0)
p=s.x; names='yaw pitch dist f sx sy h1 a1 h2 a2 hl al d1 b1 d2 b2 hy'.split()
out={n:float(v) for n,v in zip(names,p)}
for n in names: print(n, round(np.degrees(out[n]),1) if n in('yaw','pitch','a1','a2','al','b1','b2') else round(out[n],4))
print('resid px', np.round(np.array(s.fun[:-1]).reshape(-1,2),1).tolist())
json.dump(out,open('box2/fit.json','w'))
