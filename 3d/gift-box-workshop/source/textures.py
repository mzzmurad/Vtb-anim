# Procedural textures for the gift-box workshop scene (pure PIL/numpy).
import numpy as np, math, random, sys
from PIL import Image, ImageDraw, ImageFilter
OUT=sys.argv[1]
rng=np.random.default_rng(7); random.seed(7)

def save(a,name): Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(f'{OUT}/{name}.png')
def hexc(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],float)
def noise(n,scale,octaves=4):
    out=np.zeros((n,n))
    for o in range(octaves):
        s=max(2,int(n/scale*2**o)); g=rng.random((s+1,s+1))
        img=Image.fromarray((g*255).astype(np.uint8)).resize((n,n),Image.BICUBIC)
        out+=np.asarray(img,float)/255/(2**o)
    return out/out.max()

# 1) striped wrapping paper: pale periwinkle with thin white, slightly wavy pinstripes (tileable horizontally)
N=1024; base=hexc('#8ea3da')
a=np.ones((N,N,3))*base
n=noise(N,8)[...,None]; a=a*(0.94+0.08*n)
img=Image.fromarray(a.astype(np.uint8)); d=ImageDraw.Draw(img)
nstr=8
for i in range(nstr):
    x0=(i+0.5)*N/nstr+random.uniform(-8,8); w=random.choice([2,3,3,4])
    fq=random.choice([1,2]); amp=random.uniform(2,5)
    pts=[(x0+amp*math.sin(y/N*2*math.pi*fq+i),y) for y in range(0,N+16,16)]
    d.line(pts,fill=(246,248,255),width=w)
img=img.filter(ImageFilter.GaussianBlur(0.7)); img.save(f'{OUT}/paper_stripes.png')

# 2) snowflake band: royal blue with white snowflakes (for the flap rims), 2048x256, tiles horizontally
Wb,Hb=2048,256; img=Image.new('RGB',(Wb,Hb),tuple(hexc('#1d4fb6').astype(int))); d=ImageDraw.Draw(img)
def flake(cx,cy,r,w):
    for k in range(6):
        t=k*math.pi/3; ex,ey=cx+r*math.cos(t),cy+r*math.sin(t)
        d.line([(cx,cy),(ex,ey)],fill='white',width=w)
        for f in (0.45,0.72):
            bx,by=cx+r*f*math.cos(t),cy+r*f*math.sin(t); br=r*0.28*(1.2-f)
            for s in (-1,1):
                tt=t+s*math.pi/4; d.line([(bx,by),(bx+br*math.cos(tt),by+br*math.sin(tt))],fill='white',width=max(1,w-1))
x=60
while x<Wb-40:
    big=random.random()<0.45
    if big: flake(x,Hb/2+random.uniform(-25,25),random.uniform(48,62),5); x+=random.uniform(170,230)
    else:
        r=random.uniform(10,18); (lambda yy: d.ellipse([x-r/3,yy-r/3,x+r/3,yy+r/3],fill='white'))(Hb/2+random.uniform(-50,50)) if random.random()<0.4 else flake(x,Hb/2+random.uniform(-60,60),r,2); x+=random.uniform(70,110)
img.filter(ImageFilter.GaussianBlur(0.6)).save(f'{OUT}/snowflake_band.png')

# 3) wood grain (light pine/oak), 1024
def grain(N,c1,c2,freq=40,seed=0):
    g=np.random.default_rng(seed)
    y,x=np.mgrid[0:N,0:N]/N
    warp=noise(N,6,3)*0.6
    rings=np.sin((x*freq+warp*12+np.sin(y*3+seed)*1.5)*math.pi)
    rings=(rings*0.5+0.5)**2
    fine=noise(N,64,2)
    t=np.clip(rings*0.8+fine*0.35-0.1,0,1)[...,None]
    return hexc(c1)*(1-t)+hexc(c2)*t
save(grain(1024,'#e9b773','#c98a45',22,1),'wood_light')
save(grain(1024,'#d99a52','#a8632a',30,2),'wood_medium')

# 4) floor: square parquet tiles of planks, warm honey
N=2048; tiles=8; a=np.zeros((N,N,3))
wl=grain(N,'#f0ad5d','#c77d36',60,3)
ts=N//tiles
for i in range(tiles):
    for j in range(tiles):
        tile=wl[i*ts:(i+1)*ts,j*ts:(j+1)*ts].copy()
        if (i+j)%2: tile=np.rot90(tile)
        tone=rng.uniform(0.86,1.08); tile=tile*tone
        # 3 planks per tile
        for k in range(1,3):
            if (i+j)%2: tile[:,k*ts//3-2:k*ts//3+1]*=0.55
            else: tile[k*ts//3-2:k*ts//3+1,:]*=0.55
        tile[:3,:]*=0.45; tile[:,:3]*=0.45
        a[i*ts:(i+1)*ts,j*ts:(j+1)*ts]=tile
save(a,'floor_parquet')

# 5) pegboard: warm tan board with grid of dark holes
N=1024; a=grain(N,'#eaa95c','#d48e46',8,4)
img=Image.fromarray(a.astype(np.uint8)); d=ImageDraw.Draw(img); s=N/24
for i in range(24):
    for j in range(24):
        cx,cy=(i+0.5)*s,(j+0.5)*s; r=s*0.16; d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(92,48,20))
img.filter(ImageFilter.GaussianBlur(0.8)).save(f'{OUT}/pegboard.png')

# 6) cardboard: kraft brown with faint fibres + corrugation lines
N=512; a=np.ones((N,N,3))*hexc('#c98c55'); a*= (0.9+0.15*noise(N,32,3))[...,None]
for x in range(0,N,10): a[:,x:x+2]*=0.85
save(a,'cardboard')

# 7) nordic sweater: off-white knit with a blue pattern band near the chest
N=512; a=np.ones((N,N,3))*hexc('#eef0f6'); a*=(0.93+0.07*noise(N,128,2))[...,None]
img=Image.fromarray(a.astype(np.uint8)); d=ImageDraw.Draw(img)
blue=(40,70,150)
d.rectangle([0,180,N,196],fill=blue); d.rectangle([0,300,N,316],fill=blue)
for k in range(0,N,48):
    cx,cy=k+24,248
    d.polygon([(cx,cy-36),(cx+20,cy),(cx,cy+36),(cx-20,cy)],fill=blue)
    d.polygon([(cx,cy-16),(cx+9,cy),(cx,cy+16),(cx-9,cy)],fill=(238,240,246))
for k in range(0,N,16): d.rectangle([k,206,k+6,212],fill=blue); d.rectangle([k+8,284,k+14,290],fill=blue)
img.save(f'{OUT}/sweater.png')

# 8) backdrop gradient (for the cyclorama / C4D background): bright royal blue centre, darker edges
W,H=1024,1280; y,x=np.mgrid[0:H,0:W]
cx,cy=W*0.5,H*0.55; r=np.sqrt(((x-cx)/W)**2+((y-cy)/H)**2)
t=np.clip(r/0.75,0,1)[...,None]
a=hexc('#1460d8')*(1-t)+hexc('#022c8c')*t
save(a,'backdrop_gradient')
print('textures ok')
