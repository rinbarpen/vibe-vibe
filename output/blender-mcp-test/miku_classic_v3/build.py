import bpy,math,os
from mathutils import Vector
from pathlib import Path
from math import sin,cos,pi,exp,sqrt
D=Path(os.environ['MIKU_OUT'])
sc=bpy.context.scene; cam=sc.camera
for o in list(sc.objects):
 if o!=cam:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.preferences.filepaths.save_version=0
S=1.58/740
def P(x,v,d):return (x*S,-d*S,(792-v)*S)
def col(h):
 v=[int(h[i:i+2],16)/255 for i in (0,2,4)];return tuple(((i+.055)/1.055)**2.4 if i>.04045 else i/12.92 for i in v)+(1,)
def mat(n,h):
 m=bpy.data.materials.new(n);m.diffuse_color=col(h);m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=col(h);return m
def group(n):
 global G
 G=bpy.data.collections.new(n);sc.collection.children.link(G)
def mesh(n,vs,fs,m):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);G.objects.link(o);me.materials.append(m)
 for p in me.polygons:p.use_smooth=True
 return o
skin=mat('Porcelain • skin','ffe7d8'); mint=mat('Vocal teal','23bcc4');hair=mat('Twin tails • lagoon','21b6c2');h2=mat('Secondary hair','1aa6b5');coal=mat('Graphite weave','30333e');hem=mat('Trim • dark','20232e');silver=mat('Pearl grey twill','b5bfcb');mag=mat('Cyclamen','e42c76');gold=mat('Amber LCD','eab858');white=mat('Pearl','fcfbf4');ink=mat('Ink','33303c')
def interp(rows,t):
 i=min(int(t),len(rows)-2);u=t-i;a,b,c,d=[rows[min(len(rows)-1,max(0,j))] for j in (i-1,i,i+1,i+2)];return [b[k]+.5*u*((c[k]-a[k])+u*((2*a[k]-5*b[k]+4*c[k]-d[k])+u*(3*b[k]-a[k]-3*c[k]+d[k]))) for k in range(len(a))]
def loft(n,rows,m,N=48,mod=None,steps=4):
 vs=[];fs=[];R=(len(rows)-1)*steps+1
 for j in range(R):
  v,x,d,w,r=interp(rows,j/steps)
  for i in range(N):
   a=2*pi*i/N; u=x+max(.1,w)*sin(a); dep=d+max(.1,r)*cos(a); vv=v
   if mod:u,vv,dep=mod(u,vv,dep,a,j/(R-1))
   vs.append(P(u,vv,dep))
 for j in range(R-1):
  for i in range(N):
   a=j*N+i;b=j*N+(i+1)%N;fs.append((a,a+N,b+N,b))
 fs +=[tuple(range(N)),tuple(range(R*N-1,(R-1)*N-1,-1))]
 return mesh(n,vs,fs,m)
def cord(n,pts,r,m,cycle=False):
 c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.resolution_u=10;c.bevel_depth=r*S;c.bevel_resolution=3;s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
 for p,co in zip(s.bezier_points,pts):p.co=P(*co);p.handle_left_type='AUTO';p.handle_right_type='AUTO'
 s.use_cyclic_u=cycle;o=bpy.data.objects.new(n,c);G.objects.link(o);c.materials.append(m);return o
def patch(n,rows,m): # rows: xL, xR, v, depth, central bulge
 vs=[];fs=[]
 for j,(l,r,v,d,b) in enumerate(rows):
  for i in range(11):
   u=i/10;vs.append(P(l+(r-l)*u,v,d+b*sin(pi*u)))
  if j:
   for i in range(10):
    k=(j-1)*11+i;fs.append((k,k+11,k+12,k+1))
 o=mesh(n,vs,fs,m); sol=o.modifiers.new('Fabric thickness','SOLIDIFY');sol.thickness=.0008;return o
def text(n,st,x,v,d,size,m):
 c=bpy.data.curves.new(n,'FONT');c.body=st;c.size=size*S;c.align_x='CENTER';o=bpy.data.objects.new(n,c);G.objects.link(o);o.location=P(x,v,d);o.rotation_euler.x=pi/2;c.materials.append(m);return o
group('01 • Anatomy and boots')
for s in (-1,1):
 def LR(n,rows,m):return loft(n,[(v,s*x,d,w,r) for v,x,d,w,r in rows],m)
 LR('Thigh',[(373,31,0,29,27),(410,32,0,30,28),(449,32,0,25,24),(465,32,0,23,23)],skin)
 LR('Overknee boot',[(449,32,0,25,24),(456,32,0,25,24),(505,31,0,19,20),(538,30,3,15,18),(573,31,-1,19,22),(614,31,-3,20,22),(664,29,-1,14,15),(700,25,0,11,13),(730,24,2,14,16)],coal)
 LR('Boot welting',[(449,32,0,25.5,24.7),(454,32,0,25.5,24.7)],mint)
 LR('Ankle boot',[(697,25,0,9,10),(709,25,0,12,15),(738,23,5,15,20),(763,22,11,19,29),(779,21,13,19,31),(787,21,12,16,27)],coal)
 LR('Turquoise outsole',[(781,21,13,19,31),(786,21,13,18,30),(792,21,12,13,25)],mint)
 for k in range(6):cord('Tonal stocking rib',[(s*40,466+k*7,21-k*.65),(s*47,464+k*7,18-k*.65),(s*51,463+k*7,12-k*.65)],.7,hem)
 LR('Shoulder to elbow',[(185,29,0,5,7),(190,39,0,12,15),(199,46,0,19,17),(207,55,1,18,18),(227,61,0,17,17),(246,68,0,15,15),(263,73,0,14,15)],skin)
 LR('Palm',[(382,137,0,9,9),(393,142,1,13,8),(404,148,2,10,6)],skin)
 for k in range(4):
  x=144+k*4;v=400-k*2;dx=10+k*3;dy=23-k*4
  LR('Tapered finger',[(v,x,2,3,3),(v+dy*.5,x+dx*.55,3,2.6,2.7),(v+dy,x+dx,3,1.3,1.4)],skin)
 LR('Thumb',[(394,135,4,4,4),(402,132,6,3.6,3.6),(417,129,6,1.4,1.5)],skin)
loft('Neck',[(154,0,-1,13,13),(170,0,0,12,13),(190,0,0,17,15),(198,0,0,21,15)],skin)
group('02 • CV01 tailoring')
def pleat(x,v,d,a,t):
 k=1+.039*(.3+.7*t)*cos(24*a);return x*k,v+2*cos(2*a)*t,d*k
sk=loft('Knife pleats • continuous shell',[(333,0,0,43,22),(353,0,0,53,25),(386,0,0,75,37),(410,0,0,81,43),(418,0,0,82,44)],coal,192,pleat)
sk.data.materials.append(mint);sk.data.materials.append(hem)
for p in sk.data.polygons:
 j,i=divmod(p.index,192)
 if j>=12:p.material_index=1
 elif i%8 in (1,2):p.material_index=2
for i in range(24):
 a=2*pi*i/24
 for j in range(3):
  v=378+j*5;rx=74+(v-378)*.27;ry=39+(v-378)*.15
  cord('Sequencer • pleat glyph',[(rx*1.05*sin(a+t),v,ry*1.05*cos(a+t)) for t in [-.039,0,.039 if j!=1 else .008]],.65,gold)
def blouse(x,v,d,a,t):
 f=max(0,(t-.63)/.37);return x,v+25*f*abs(sin(2*a))**1.1,d
loft('Split hem vest',[(178,0,0,17,13),(187,0,0,29,16),(196,0,0,34,19),(231,0,0,45,27),(253,0,1,43,27),(282,0,0,40,23),(304,0,0,40,21),(324,0,0,55,27),(346,0,0,65,41),(356,0,0,65,44)],silver,96,blouse)
cord('Vest edge binding',[(65*sin(a),356+25*abs(sin(2*a))**1.1,44*cos(a)) for a in [2*pi*i/96 for i in range(96)]],1,mint,True)
for s in (-1,1):
 patch('Folded collar',[(min(1*s,15*s),max(1*s,15*s),177,14,1),(min(3*s,28*s),max(3*s,28*s),188,19,2),(min(14*s,16*s),max(14*s,16*s),210,24,1)],silver)
 cord('Collar stitch',[(s*28,188,20),(s*15,210,25),(s*4,183,19)],.85,mint)
patch('Woven tie', [(-4,4,185,20,2),(-5,5,199,24,3),(-7,7,237,29,2),(-10,10,282,26,2),(-14,14,347,44,2),(-.3,.3,367,48,0)],mint)
for v in [317,323]:patch('Tie clip',[(-14,2,v,35,0),(-14,2,v+2,35,0)],hem)
patch('Nameplate',[(14,32,227,25,1),(14,32,233,26,1)],gold)
for s in (-1,1):
 rows=[(245,67,0,15.8,16),(259,73,0,16,16),(299,89,0,16.5,17),(342,109,0,19,20),(372,126,0,22,22),(398,140,0,25,22)]
 def tilt(x,v,d,a,t):return x,v-12*s*sin(a),d
 o=loft('Bell sleeve',[(v,s*x,d,w,r) for v,x,d,w,r in rows],coal,48,tilt);o.data.materials.append(mint)
 for p in o.data.polygons:
  if p.index//48 in (0,19):p.material_index=1
 # display conforms to sleeve oblique axis
 patch('Synth control surface',[(min(s*103,s*118),max(s*103,s*118),323,19,1),(min(s*127,s*145),max(s*127,s*145),381,23,1)],hem)
 for k in range(10):
  for l in range(3):
   x=s*(107+k*2.65+l*3.6);v=328+k*5.1
   cord('LCD pixels',[(x,v,21+k*.46),(x+s*(1.3+(k+l)%3*.6),v,21+k*.46)],.7,gold)
text('CV01 left arm','01',67,232,20.5,13,mag)
cord('Hip strap',[(62,363,9),(84,410,16),(80,441,14),(55,410,8)],3.1,mint)
group('03 • Head and expression')
# A single face shell. Nose and muzzle displacements are part of its surface.
head=[(64,0,-2,13,15),(72,0,-2,32,29),(87,0,-2,39,35),(109,0,-2,40,35),(132,0,-1,37,32),(146,0,0,32,29),(158,0,2,21,24),(166,0,4,7,15),(167,0,4,2,7)]
def deform(x,v,d,a,t):return x,v,d+max(0,cos(a))**4*(4.5*exp(-(x/5.5)**2-((v-141)/8)**2)+2*exp(-(x/12)**2-((v-154)/7)**2))
o=loft('Face • sculpted profile',head,skin,120,deform,8)
def depth(x,v):
 rows=[interp(head,i/8) for i in range((len(head)-1)*8+1)]
 _,_,d,w,r=min(rows,key=lambda a:abs(a[0]-v));k=sqrt(max(.001,1-(x/w)**2));return deform(x,v,d+r*k,math.acos(k),0)[2]
def oval(n,cx,cy,rx,ry,d,m):
 vs=[P(cx,cy,depth(cx,cy)+d)];fs=[]
 for j in range(1,6):
  for i in range(48):
   a=2*pi*i/48;x=cx+rx*j/5*cos(a);v=cy+ry*j/5*sin(a);vs.append(P(x,v,depth(x,v)+d))
 for i in range(48):fs.append((0,1+(i+1)%48,1+i))
 for j in range(4):
  for i in range(48):
   k=1+j*48+i;b=1+j*48+(i+1)%48;fs.append((k,b,b+48,k+48))
 return mesh(n,vs,fs,m)
for s in (-1,1):
 x=s*19.3
 oval('Almond sclera',x,128,10.9,10,1,white);oval('Limbal ring',x,129,8.5,10,1.55,ink);oval('Marine iris',x,129.5,7.7,9,2,iris if 'iris' in globals() else mint);oval('Deep iris',x,127.9,5.6,6.7,2.5,mat('Deep marine','126075'));oval('Cel catchlight',x-2.6,124,2.3,2,3,white)
 for nm,coords,w,m in [('Upper lashes',[(8,123),(15,119),(22,118.5),(27,120),(30,121),(31.5,119.8)],1.35,ink),('Brow',[(10,111),(18,108),(27,109)],.9,h2)]:
  cord(nm,[(s*xx,v,depth(s*xx,v)+2) for xx,v in coords],w,m)
cord('Mouth line',[(x,v,depth(x,v)+.65) for x,v in [(-6,153.7),(0,154.7),(6,153.5)]],.55,ink)
# Tailored V panels, chest darts and contrast stitching.
for sign in (-1,1):
 cord('Princess dart',[(sign*37,245,16),(sign*32,254,20),(sign*21,258,24)],.55,hem)
 cord('Waist dart',[(sign*37,307,11),(sign*26,310,19),(sign*14,313,23)],.52,hem)
 cord('Armhole seam',[(sign*27,187,8),(sign*30,202,13),(sign*35,218,15),(sign*40,230,14)],.8,mint)
for x in [-4.5,4.5]:
 cord('Tie knot piping',[(x*.5,186,21),(x,191,24),(x*.7,198,27)],.65,h2)
group('04 • Hair and headset')
def capmod(x,v,d,a,t):return x,v+(1-cos(a))*35*t**1.6,d
loft('Seamless crown and nape',[(53,0,-2,3,4),(55,0,-2,18,15),(61,0,-3,34,29),(77,0,-4,46,39),(87,0,-4,49,41),(99,0,-6,46,41)],hair,80,capmod)
# Art-directed smooth fringe: varying width and depth, clean tapered points
for pts in [[(68,-11,26,19,6),(83,-18,36,16,5),(101,-27,33,11,4),(118,-32,24,5,3),(136,-35,18,.3,.3)],[(62,0,19,13,7),(82,-3,36,11,6),(101,-6,36,6,4),(118,-3,36,3,2),(131,3,36,.35,.3)],[(63,13,20,16,6),(77,17,32,18,6),(91,25,33,15,5),(104,32,27,9,4),(126,36,20,4,3),(146,34,18,.3,.4)]]:
 loft('Swept forelock',pts,hair)
for s in (-1,1):
 def outer(n,rows,m,**kw):return loft(n,[(v,s*x,d,w,r) for v,x,d,w,r in rows],m,**kw)
 outer('Temple lock',[(72,30,6,9,9),(87,39,12,10,9),(108,41,14,10,8),(130,40,13,8,7),(148,37,12,5,4),(161,31,14,.25,.25)],hair)
 outer('Twin tail • primary sweep',[(59,48,-16,6,8),(63,53,-20,13,13),(92,62,-28,18,20),(179,86,-32,26,24),(275,119,-35,34,29),(377,144,-37,47,37),(450,155,-40,53,43),(525,155,-47,51,39),(600,143,-45,38,31),(650,117,-20,22,18),(686,73,2,.8,1)],hair)
 outer('Loose inner blade',[(170,85,-33,11,10),(310,114,-30,23,16),(429,116,-23,32,23),(533,107,-19,26,19),(598,92,-9,12,10),(645,71,8,.5,1)],h2)
 # rectangular tilted open hair band, side plane
 pts=[(s*32,48,-3),(s*37,47,17),(s*50,96,10),(s*44,99,-14)]
 for j in range(4):cord('Headset frame',[pts[j],pts[(j+1)%4]],3.3,hem)
 cord('Magenta inset',[(s*37,48,19),(s*49,94,12)],1.6,mag)
 outer('Monitor earpiece',[(111,38,-3,5,7),(120,39,-4,8,12),(143,39,-5,7,12),(150,38,-4,5,8)],coal)
cord('Boom microphone',[(-39,137,2),(-35,152,20),(-27,158,30),(-19,157,32)],1.5,hem)
# Conform small embroidery to actual ridges, including the folds seen edge-on.
for motif in [a for a in bpy.context.scene.objects if a.name.startswith('Sequencer •')]:
 for point in motif.data.splines[0].bezier_points:
  q=point.co.copy(); direction=Vector((q.x,q.y,0)).normalized()
  hit,loc,norm,_=sk.ray_cast(Vector((direction.x,direction.y,q.z)),-direction)
  if hit:point.co=loc+norm*.00085
# camera and lighting: composed neutral Workbench studio material colors
sc.render.engine='BLENDER_WORKBENCH';sh=sc.display.shading;sh.color_type='MATERIAL';sh.light='STUDIO';sh.studio_light='paint.sl';sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False;sh.background_type='WORLD';sc.world.color=(.15,.18,.21);sc.view_settings.view_transform='Standard';sc.render.resolution_x=780;sc.render.resolution_y=1000;sc.render.resolution_percentage=100;cam.data.type='ORTHO';cam.data.clip_start=.01
def camera(pos,target,scale):
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
for n,pos,target,scale in [('front',(0,-4,.805),(0,0,.805),1.72),('three_quarter',(1.65,-4,.90),(0,0,.805),1.72),('profile',(4,-.01,.805),(0,0,.805),1.72),('portrait',(.31,-3,1.39),(0,0,1.39),.58)]:
 camera(pos,target,scale);sc.render.filepath=str(D/(n+'.png'));bpy.ops.render.render(write_still=True)
camera((.85,-4,.87),(0,0,.805),1.72);sc.render.filepath='//preview.png'
sc['reference']='Crypton Future Media / piapro.net • classic Hatsune Miku • official costume sheet, KEI';sc['source_url']='https://piapro.net/intl/images/official_cos_miku.jpg'
for screen in bpy.data.screens:
 for ar in screen.areas:
  if ar.type=='VIEW_3D':ar.spaces.active.region_3d.view_perspective='CAMERA';ar.spaces.active.overlay.show_overlays=False;ar.spaces.active.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(D/'MIKU_classic_v3.blend'))
