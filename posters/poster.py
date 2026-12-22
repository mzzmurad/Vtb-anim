# 3D posters in Blender (Cycles). Needs: pip install bpy pillow fonttools brotli, plus ffmpeg.
# python posters/poster.py signal|newyear 1.0 96   -> 2160x2700 PNG in posters/build/
import os, subprocess
from fontTools.ttLib import TTFont
from fontTools.merge import Merger
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(ROOT+'/posters/build',exist_ok=True); os.chdir(ROOT+'/posters/build')
for wt in (600,800):
    parts=[]
    for sub in ('latin','latin-ext'):
        f=TTFont(f'{ROOT}/fonts/inter-tight-{sub}-{wt}-normal.woff2'); f.flavor=None; f.save(f'{sub}{wt}.ttf'); parts.append(f'{sub}{wt}.ttf')
    Merger().merge(parts).save(f'f{wt}.ttf')
subprocess.run(['ffmpeg','-v','error','-y','-ss','1.9','-i',ROOT+'/assets/vtb-logo-sting.mp4','-frames:v','1','logo.png'],check=True)
import bpy, math, random, sys
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
which, scale, samples = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
W,H=1080,1350
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)
M={}
def mat(h,rough=.25,metal=0,emit=0):
    k=(h,rough,metal,emit)
    if k not in M:
        m=bpy.data.materials.new(h); m.use_nodes=True
        b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=lin(h)
        b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
        b.inputs['Coat Weight'].default_value=.4 if not emit else 0
        if emit: b.inputs['Emission Color'].default_value=lin(h); b.inputs['Emission Strength'].default_value=emit
        M[k]=m
    return M[k]
def add(o,m):
    o.data.materials.clear(); o.data.materials.append(m); return o
def smooth():
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
# world units = poster pixels/100; x centred, z up
def P(px,py,y=0): 
    f=(y-CAMY)/(-CAMY)   # perspective compensation
    return Vector(((px-540)/100*f, y, (675-py)/100*f))
CAMY=-60
def box(loc,size,m,bev=.15,rot=(0,0,0),parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object
    o.scale=size; bpy.ops.object.transform_apply(scale=True)
    md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=6
    o.location=loc; o.rotation_euler=rot; o.parent=parent; add(o,m); smooth(); return o
def cyl(a,b,r,m,parent=None):
    a,b=Vector(a),Vector(b); d=b-a
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d.length,vertices=64); o=bpy.context.object
    md=o.modifiers.new('b','BEVEL'); md.width=min(r*.35,.08); md.segments=4
    o.location=(a+b)/2; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); o.parent=parent; add(o,m); smooth(); return o
def sphere(loc,r,m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=64,ring_count=32,location=loc); o=bpy.context.object; add(o,m); bpy.ops.object.shade_smooth(); return o
F8=bpy.data.fonts.load('//f800.ttf' if False else __import__('os').path.abspath('f800.ttf'))
def text(s,size,loc,m,ext=.03,bev=.01,parent=None,rot=(math.pi/2,0,0),offset=0):
    c=bpy.data.curves.new(s,'FONT'); c.body=s; c.font=F8; c.size=size; c.align_x='CENTER'; c.align_y='CENTER'
    c.extrude=ext; c.bevel_depth=bev; c.bevel_resolution=4; c.offset=offset
    o=bpy.data.objects.new(s,c); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; o.parent=parent; c.materials.append(m); return o
def empty(loc,rz=0):
    e=bpy.data.objects.new('e',None); sc.collection.objects.link(e); e.location=loc; e.rotation_euler=(0,0,rz); return e
def area(loc,power,size,col=(1,1,1)):
    l=bpy.data.lights.new('a','AREA'); l.energy=power; l.size=size; l.color=col
    o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False

def poly(pts,y,m,grow=0,parent=None):
    cu=bpy.data.curves.new('p','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=.02; cu.offset=grow
    sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for i,(x,z) in enumerate(pts): sp.points[i].co=(x,z,0,1)
    sp.use_cyclic_u=True
    o=bpy.data.objects.new('p',cu); sc.collection.objects.link(o); o.parent=parent; o.location=(0,y,0); o.rotation_euler=(math.pi/2,0,0); cu.materials.append(m); return o

if which=='signal':
    yellow=mat('FFB412',.22); black=mat('0A0C12',.3); steel=mat('C9D2DE',.22,1); white=mat('FFFFFF',.3); navy=mat('04378F',.3)
    pole=P(540,0).x
    cyl(P(540,470),P(540,1600),.55,steel)
    sphere(P(540,470),.55,steel)
    for py in (1040,1110): cyl(P(540,py),P(540,py+22),.6,steel)
    for py in (575,915):
        cyl(P(215,py,-.5),P(865,py,-.5),.13,yellow)
        cyl(P(540,py-22,-.4),P(540,py+22,-.4),.66,black)
    cyl(P(540,575,-.65),P(540,915,-.65),.19,yellow)
    for cx,rz,screen in ((255,math.radians(32),False),(815,math.radians(-28),True)):
        e=empty(P(cx,728,-.9),rz)
        box((0,0,0),(3.55,2.0,3.5),yellow,.3,parent=e)
        box((0,0,1.86),(3.8,2.15,.2),yellow,.09,parent=e)
        cyl((0,0,-1.75),(0,0,-2.0),.38,yellow,e)
        for i in range(9): box((0,0,-1.77),(3.0-abs(i-4)*.05,.0+.1,.1),yellow,.03,parent=e).location.y=-.72+i*.18
        front=-1.0
        if screen:
            box((0,front-.04,0),(3.25,.16,3.2),yellow,.14,parent=e)
            box((0,front-.13,0),(2.9,.06,2.85),black,.05,parent=e)
            dot=mat('1B2233',.5)
            for i in range(29):
                for j in range(29): box((-1.35+i*.097,front-.17,-1.35+j*.097),(.035,.01,.035),dot,0,parent=e)
            led=mat('7FD0FF',.4,0,3.5); w=mat('FFFFFF',.4,0,3.0); y=front-.2
            text('nağd kredit',.47,(0,y,.95),w,.01,0,e)
            text('100 000',.8,(0,y,.05),led,.01,0,e)
            text('AZN-dək',.6,(0,y,-.85),w,.01,0,e)
        else:
            def sticker(x,z,w,h,col,tilt):
                s=empty((x,front-.03,z)); s.parent=e; s.rotation_euler=(0,tilt,0)
                box((0,0,0),(w+.16,.05,h+.16),white,.02,parent=s); box((0,-.035,0),(w,.04,h),mat(col,.3),.01,parent=s); return s
            s=sticker(-.25,.75,2.1,1.05,'C9B6FF',math.radians(-4))
            text('100 ₼',.5,(.15,-.08,0),navy,.008,0,s); box((-.8,-.07,0),(.22,.02,.8),navy,.04,parent=s)
            s=sticker(.3,-.5,2.3,.55,'8FE3FF',math.radians(7)); text('GÖZLƏMƏ',.38,(0,-.08,0),navy,.008,0,s)
            c=empty((-.6,front-.06,-1.15)); c.parent=e
            body=[(-.8,-.15),(-.8,.12),(-.5,.18),(-.27,.48),(.3,.48),(.55,.18),(.8,.12),(.8,-.15)]
            poly(body,0,white,.09,c); poly(body,-.04,mat('8FD0FF',.3),0,c)
            poly([(-.34,.2),(-.2,.39),(-.04,.39),(-.04,.2)],-.07,navy,0,c); poly([(.06,.2),(.06,.39),(.24,.39),(.4,.2)],-.07,navy,0,c)
            for wx in (-.45,.47):
                cyl((wx,-.05,-.17),(wx,-.11,-.17),.2,navy,c); cyl((wx,-.11,-.17),(wx,-.14,-.17),.08,white,c)
        if screen:
            t=empty((1.82,0,.15),math.pi/2); t.parent=e
            plane=[(0,.75),(.11,.62),(.12,.2),(.75,-.18),(.75,-.34),(.12,-.14),(.1,-.48),(.3,-.66),(.3,-.76),(0,-.66),(-.3,-.76),(-.3,-.66),(-.1,-.48),(-.12,-.14),(-.75,-.34),(-.75,-.18),(-.12,.2),(-.11,.62)]
            poly(plane,0,white,.08,t); poly(plane,-.04,mat('BFE4FF',.3),0,t)
    world=('0250BF','67C6FF')
else:
    blue=mat('0A5BE0',.18); chrome=mat('D8E4F5',.16,1); white=mat('FFFFFF',.25)
    def ring(cx,py,rx,rz,th,depth,n=9):
        c=P(cx,py)
        def band(y,d,m,grow,bev):
            cu=bpy.data.curves.new('r','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=d; cu.bevel_depth=bev; cu.bevel_resolution=5; cu.resolution_u=64
            for sx,sz in ((rx+grow,rz+grow),(rx-th-grow,rz-th-grow)):
                s=cu.splines.new('POLY'); N=160; s.points.add(N-1)
                for i in range(N):
                    a=2*math.pi*i/N; s.points[i].co=(sx*math.cos(a),sz*math.sin(a),0,1)
                s.use_cyclic_u=True
            o=bpy.data.objects.new('r',cu); sc.collection.objects.link(o); o.parent=e; o.location=(0,y,0); o.rotation_euler=(math.pi/2,0,0); cu.materials.append(m)
        e=empty(c,math.radians(-22))
        band(-depth/2,.1,blue,-.04,.06)
        for i in range(n): band(-depth/2+.2+i*depth/n,depth/n*.28,chrome,0,.035)
        return e
    ring(445,785,2.35,2.75,1.05,1.5)
    ring(718,850,.68,.68,.36,.6,4); ring(850,1010,.68,.68,.36,.6,4)
    cyl(P(880,795,-.6),P(690,1065,-.6),.19,blue); cyl(P(880,795,-.25),P(690,1065,-.25),.19,chrome)
    gift=mat('1546C8',.3); rib=mat('67C6FF',.25,.3)
    for cx,py,w,h,rz in ((300,1225,4.6,2.3,18),(760,1210,3.4,1.7,-14)):
        e=empty(P(cx,py),math.radians(rz))
        box((0,0,-.2),(w,3,h),gift,.12,parent=e); box((0,0,h/2-.1),(w+.25,3.2,.5),gift,.1,parent=e)
        box((0,0,-.1),(.55,3.25,h+.35),rib,.05,parent=e)
        for sx in (-1,1):
            bpy.ops.mesh.primitive_torus_add(major_radius=.45,minor_radius=.14,major_segments=64); o=bpy.context.object
            o.parent=e; o.location=(sx*.45,-1.3,h/2+.3); o.rotation_euler=(math.radians(75),sx*math.radians(22),0); o.scale=(1.25,.75,1); add(o,rib); bpy.ops.object.shade_smooth()
    def bauble(px,py,r,col,y):
        p=P(px,py,y); sphere(p,r,mat(col,.16,.55)); cyl(p+Vector((0,0,r-.02)),p+Vector((0,0,r+.22)),r*.22,mat('E8C36A',.25,1))
        cyl(p+Vector((0,0,r+.2)),p+Vector((0,0,14)),.018,white)
    bauble(95,720,.62,'8A3CF0',5); bauble(805,545,.85,'1B50D8',7); bauble(995,1180,1.15,'10A6DA',-3); bauble(75,330,.4,'67C6FF',10)
    random.seed(4)
    for i in range(130):
        sphere(P(random.uniform(0,1080),random.uniform(0,1100),random.uniform(3,14)),random.uniform(.015,.06),mat('FFFFFF',.5,0,1.2))
    world=('0A55C4','3FA9F5')

cam=bpy.data.cameras.new('c'); cam.sensor_fit='VERTICAL'; cam.sensor_height=36; cam.lens=36*60/13.5
cam.dof.use_dof=which!='signal'; cam.dof.focus_distance=59; cam.dof.aperture_fstop=.12
co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(0,CAMY,0); co.rotation_euler=(math.pi/2,0,0); sc.camera=co
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True
bg=wd.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(.35,.55,.9,1); bg.inputs['Strength'].default_value=.55
area((-12,-16,12),3800,9); area((14,-10,3),1500,6,(.75,.88,1)); area((8,8,9),2500,5); area((0,-18,-9),700,12)
sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=True
sc.render.film_transparent=True
sc.view_settings.view_transform='Standard'
sc.render.resolution_x=int(W*2*scale); sc.render.resolution_y=int(H*2*scale)
sc.render.filepath=__import__('os').path.abspath(which+'_3d.png')
bpy.ops.render.render(write_still=True)

# 2D: gradient sky, soft clouds / glow, type
from PIL import ImageFilter
fg=Image.open(which+'_3d.png').convert('RGBA'); w,h=fg.size; k=w/1080
a,b=[tuple(int(c[i:i+2],16) for i in (0,2,4)) for c in world]
bgim=Image.new('RGB',(1,h))
for y in range(h): bgim.putpixel((0,y),tuple(int(a[i]+(b[i]-a[i])*y/h) for i in range(3)))
bgim=bgim.resize((w,h)).convert('RGBA')
random.seed(9); cl=Image.new('L',(270,338),0); d=ImageDraw.Draw(cl)
if which=='signal':
    for _ in range(70):
        x,y,r=random.uniform(0,270),random.uniform(90,338),random.uniform(8,24); d.ellipse((x-r*1.6,y-r*.6,x+r*1.6,y+r*.6),fill=random.randint(15,55))
else: d.ellipse((35,110,235,290),fill=110)
cl=cl.filter(ImageFilter.GaussianBlur(12 if which=='signal' else 35)).resize((w,h))
bgim.paste(Image.new('RGBA',(w,h),(150,215,255,255)),(0,0),cl)
bgim.alpha_composite(fg); d=ImageDraw.Draw(bgim)
def T(x,y,s,size,wt=800,anchor='ls',fill='white',maxw=900):
    f=ImageFont.truetype(f'f{wt}.ttf',int(size*k))
    while f.getlength(s)>maxw*k: size-=1; f=ImageFont.truetype(f'f{wt}.ttf',int(size*k))
    d.text((x*k,y*k),s,font=f,fill=fill,anchor=anchor)
logo=Image.open('logo.png').convert('RGB')
# white-on-navy sting frame -> white logo with alpha
g=logo.convert('L'); base=g.getpixel((5,5)); al=g.point(lambda v:max(0,min(255,int((v-base-25)*255/(225-base)))))
al=al.crop(al.getbbox()); lw=int(170*k); al=al.resize((lw,int(al.height*lw/al.width)),Image.LANCZOS)
bgim.paste(Image.new('RGBA',al.size,'white'),(int(90*k),int(62*k)),al)
if which=='signal':
    T(90,252,'YAŞIL İŞIQ',150); T(90,345,'PLANLARINA',92,600)
else:
    T(990,205,'YENİ İL KAMPANİYASI',52,600,'rs'); T(90,322,'NAĞD KREDİT',120); T(90,450,'0% KOMİSSİYA',120)
T(90,1290,'İllik faiz dərəcəsi 9.9%-dən. [FİFD, müddət, şərtlər]',22,600)
T(90,1320,'[Lisenziya nömrəsi və ünvan — hüquq şöbəsindən]',22,600)
bgim.convert('RGB').resize((int(1080*2*scale),int(1350*2*scale)),Image.LANCZOS).save(which+'.png')
