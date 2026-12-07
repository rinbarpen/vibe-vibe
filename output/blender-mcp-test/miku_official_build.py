import bpy, math
from mathutils import Vector
from pathlib import Path
OUT=Path('/home/rczx/orca/workspaces/vibe-coding/coral/output/blender-mcp-test')
def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,color):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.diffuse_color=(*color,1); return m
def material(obj,m): obj.data.materials.append(m); return obj
def cube(name,loc,scale,m,bevel=.06):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); mod=o.modifiers.new('Soft edges','BEVEL'); mod.width=bevel; mod.segments=3; o.modifiers.new('Weighted normals','WEIGHTED_NORMAL'); return material(o,m)
def cyl(name,loc,r,depth,m,rot=(0,0,0),vertices=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc,rotation=rot); o=bpy.context.object; o.name=name; mod=o.modifiers.new('Edge bevel','BEVEL'); mod.width=.035; mod.segments=3; o.modifiers.new('Weighted normals','WEIGHTED_NORMAL'); return material(o,m)
def sphere(name,loc,scale,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=loc); o=bpy.context.object; o.name=name; o.scale=scale; bpy.ops.object.shade_smooth(); return material(o,m)
def finish(name,target,campos):
 sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='MATERIAL'; sc.display.shading.show_shadows=True; sc.display.shading.show_cavity=True; sc.display.shading.cavity_type='BOTH'; sc.display.shading.background_type='WORLD'; sc.world.color=(.08,.08,.08)
 bpy.ops.object.camera_add(location=campos); cam=bpy.context.object; cam.name='Camera'; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=7.2; sc.camera=cam; sc.render.resolution_x=900; sc.render.resolution_y=900; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.filepath=str(OUT/(name+'.png'))
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(name+'.blend'))); bpy.ops.render.render(write_still=True); print('CREATED',name,'objects',len(sc.objects),'meshes',sum(o.type=='MESH' for o in sc.objects))
steel=mat('Graphite steel',(.16,.22,.26)); metal=mat('Machined metal',(.48,.57,.60)); pale=mat('Light enamel',(.65,.72,.70)); dark=mat('Recess',(.045,.075,.09)); amber=mat('Safety orange',(.95,.31,.025)); red=mat('Warning red',(.8,.025,.04)); glass=mat('Blue safety glass',(.06,.23,.29)); black=mat('Black',(.035,.045,.055)); teal=mat('Turquoise',(.05,.67,.62)); hair=mat('Turquoise hair',(.045,.52,.49)); skin=mat('Skin',(.91,.69,.59)); white=mat('Silver fabric',(.76,.79,.76)); pink=mat('Pink accent',(.95,.09,.27))
def beam(name,a,b,r,m):
 d=Vector(b)-Vector(a); mid=(Vector(a)+Vector(b))*.5; o=cyl(name,mid,r,d.length,m); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return o
def wire(name,points,r,m):
 curve=bpy.data.curves.new(name,'CURVE'); curve.dimensions='3D'; curve.resolution_u=12; curve.bevel_depth=r; curve.bevel_resolution=3; sp=curve.splines.new('BEZIER'); sp.bezier_points.add(len(points)-1)
 for p,co in zip(sp.bezier_points,points): p.co=co; p.handle_left_type='AUTO'; p.handle_right_type='AUTO'
 obj=bpy.data.objects.new(name,curve); bpy.context.collection.objects.link(obj); material(obj,m); return obj
def display(name,target,cam,scale):
 # finish() saves and renders; adjust camera scale immediately after its construction below via custom implementation
 sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='MATERIAL'; sc.display.shading.show_shadows=True; sc.display.shading.show_cavity=True; sc.display.shading.cavity_type='BOTH'; sc.display.shading.background_type='WORLD'; sc.world.color=(.055,.055,.055)
 bpy.ops.object.camera_add(location=cam); c=bpy.context.object; c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler(); c.data.type='ORTHO'; c.data.ortho_scale=scale; sc.camera=c; sc.render.resolution_x=1200; sc.render.resolution_y=1200; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.filepath=str(OUT/(name+'.png')); bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(name+'.blend'))); bpy.ops.render.render(write_still=True); print('CREATED',name,'objects',len(sc.objects))
from mathutils import Vector
clear()
# References: https://piapro.net/intl/images/official_cos_miku.jpg , art by KEI.
# Front is -Y; unit dimensions are an artistic approximation.
black=mat('01 Charcoal fabric',(.052,.060,.073)); teal=mat('02 Teal accents',(.02,.57,.58)); hair=mat('03 Hair turquoise',(.012,.49,.52)); hair2=mat('04 Hair highlights',(.025,.61,.62)); skin=mat('05 Skin',(.88,.70,.64)); gray=mat('06 Silver grey blouse',(.50,.55,.58)); ivory=mat('07 Eye white',(.91,.93,.89)); iris=mat('08 Teal iris',(.02,.43,.46)); ink=mat('09 Dark lines',(.025,.035,.05)); pink=mat('10 Magenta',(.78,.04,.23)); gold=mat('11 Gold',(.76,.59,.23)); screen=mat('12 Display',(.17,.24,.24))
def loft(name,rings,material_,n=32):
 # rings: (z,cx,cy,rx,ry)
 verts=[]; faces=[]
 for z,x,y,rx,ry in rings:
  for i in range(n):
   a=2*math.pi*i/n; verts.append((x+rx*math.cos(a),y+ry*math.sin(a),z))
 for j in range(len(rings)-1):
  for i in range(n): a=j*n+i;b=j*n+(i+1)%n;faces.append((a,b,b+n,a+n))
 faces.append(tuple(reversed(tuple(range(n))))); faces.append(tuple((len(rings)-1)*n+i for i in range(n)))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj); material(obj,material_)
 for p in mesh.polygons:p.use_smooth=True
 return obj
def ribbon(name,points,widths,depths,m):
 return loft(name,[(z,x,y,w,d) for (x,y,z),w,d in zip(points,widths,depths)],m,16)
def taper_between(name,a,b,r1,r2,m):
 v=Vector(b)-Vector(a); mid=(Vector(a)+Vector(b))/2; bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=r1,radius2=r2,depth=v.length,location=mid); o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();material(o,m)
 for p in o.data.polygons:p.use_smooth=True
 return o
def line(name,pts,r,m): return wire(name,pts,r,m)
# stage
cyl('Display pedestal',(0,0,.045),1.10,.09,black); cyl('Stage cyan ring',(0,0,.10),1.02,.025,teal)
# shoes, long fitted boots, upper legs
for side in (-1,1):
 x=side*.215
 loft('Long fitted boot',[(.18,x,-.01,.125,.135),(.25,x,0,.115,.125),(.43,x,.01,.105,.12),(.75,x,.015,.13,.14),(1.04,x,0,.145,.15),(1.19,x,0,.148,.15)],black)
 loft('Boot top trim',[(1.18,x,0,.15,.155),(1.22,x,0,.151,.155)],teal)
 sphere('Shoe toe',(x,-.12,.18),(.14,.26,.11),black);cube('Shoe sole accent',(x,-.13,.11),(.25,.42,.026),teal,.01)
 for j in range(4): cube('Boot seam',(x,-.151,1.10-j*.065),(.19,.012,.018),gray,.004)
 loft('Upper leg',[(1.22,x,0,.145,.15),(1.32,x,0,.15,.155),(1.53,x*.90,0,.17,.17),(1.72,x*.84,0,.165,.17)],skin)
# skirt skirt core and a pleated flared skirt, individual facets
loft('Skirt underlayer',[(1.60,0,0,.52,.32),(1.68,0,0,.49,.30),(1.95,0,0,.35,.24)],black,48)
for i in range(24):
 a=math.tau*i/24; da=math.tau/24; verts=[]
 for z,rx,ry in [(1.58,.55,.345),(1.93,.36,.245)]:
  for angle in (a,a+da*.45,a+da*.95): verts.append((rx*math.cos(angle),ry*math.sin(angle),z))
 mesh=bpy.data.meshes.new('Pleat');mesh.from_pydata(verts,[],[(0,1,4,3),(1,2,5,4)]);mesh.update(); ob=bpy.data.objects.new('Skirt pleat %02d'%i,mesh);bpy.context.collection.objects.link(ob);material(ob,black);sol=ob.modifiers.new('Cloth thickness','SOLIDIFY');sol.thickness=.012
 # short turquoise hem on each pleat
 line('Skirt turquoise hem',[(.55*math.cos(a),.345*math.sin(a),1.59),(.55*math.cos(a+da*.48),.345*math.sin(a+da*.48),1.59),(.55*math.cos(a+da*.95),.345*math.sin(a+da*.95),1.59)],.012,teal)
# waist and fitted top, shaped toward shoulders
loft('Fitted sleeveless blouse',[(1.85,0,0,.39,.24),(1.98,0,0,.33,.22),(2.16,0,0,.31,.22),(2.37,0,0,.37,.25),(2.53,0,0,.39,.22),(2.62,0,0,.31,.17)],gray,48)
loft('Waist band',[(1.90,0,0,.40,.245),(1.96,0,0,.36,.23)],black,48)
# split lower blouse triangular panels
def panel(name,vertices,m):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],[tuple(range(len(vertices)))]);mesh.update();ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);material(ob,m);mod=ob.modifiers.new('Thickness','SOLIDIFY');mod.thickness=.012;return ob
for side in (-1,1):
 panel('Blouse pointed hem',[(side*.02,-.245,1.93),(side*.34,-.21,1.95),(side*.47,-.24,1.77),(side*.29,-.29,1.58),(side*.07,-.265,1.78)],gray)
 line('Blouse turquoise piping',[(side*.02,-.258,1.93),(side*.07,-.278,1.78),(side*.29,-.302,1.58),(side*.47,-.252,1.77)],.008,teal)
loft('Neck',[(2.57,0,0,.105,.11),(2.76,0,0,.105,.10)],skin)
# collar, necktie
for side in (-1,1):
 panel('Angular collar',[(0,-.17,2.64),(side*.19,-.16,2.67),(side*.24,-.21,2.49),(side*.11,-.245,2.40)],gray)
 line('Collar edge',[(side*.02,-.185,2.63),(side*.11,-.26,2.40),(side*.24,-.225,2.49)],.008,teal)
panel('Long teal tie',[(-.058,-.252,2.55),(.058,-.252,2.55),(.085,-.267,1.94),(0,-.27,1.82),(-.085,-.267,1.94)],teal)
cube('Tie clasp',(0,-.28,2.02),(.15,.022,.045),black,.006); cube('Blouse badge',(.21,-.234,2.39),(.13,.018,.06),gold,.008)
# arms slightly apart, tapered black detached sleeves; hand and fingers
for side in (-1,1):
 shoulder=(side*.40,0,2.50); elbow=(side*.60,-.01,2.05); wrist=(side*.78,-.03,1.61)
 sphere('Shoulder',shoulder,(.14,.14,.15),skin);taper_between('Upper arm',shoulder,elbow,.13,.105,skin)
 taper_between('Detached sleeve',elbow,wrist,.125,.18,black);taper_between('Upper sleeve teal trim',(side*.60,-.01,2.04),(side*.615,-.01,2.01),.13,.135,teal);taper_between('Flared sleeve cuff',(side*.76,-.03,1.65),(side*.80,-.03,1.58),.17,.19,teal)
 # sleeve display panels
 ob=cube('Sleeve display',(side*.72,-.135,1.83),(.16,.027,.30),screen,.018);ob.rotation_euler.y=side*.33
 for i in range(5):
  ob=cube('Sleeve equalizer',(side*.72+(i-2)*.024,-.155,1.83),(.012,.01,.10+(i%3)*.035),gold,.003);ob.rotation_euler.y=side*.33
 sphere('Palm',(side*.82,-.035,1.52),(.105,.07,.10),skin)
 for j in range(4):
  x=side*(.76+j*.04); beam('Finger',(x,-.04,1.50),(x+side*(j-1.3)*.015,-.045,1.35-(.03 if j in (1,2) else 0)),.018,skin)
 beam('Thumb',(side*.75,-.04,1.53),(side*.69,-.05,1.40),.021,skin)
# head: shaped chin, cheeks, forehead rather than a sphere
loft('Face and head',[(2.70,0,-.01,.05,.11),(2.74,0,-.01,.16,.16),(2.82,0,0,.23,.20),(2.96,0,0,.28,.225),(3.12,0,.005,.285,.23),(3.25,0,.01,.25,.21),(3.34,0,.01,.15,.15)],skin,48)
# ears and headphones
for side in (-1,1):
 x=side*.28; sphere('Ear',(x,0,3.02),(.07,.07,.115),skin); sphere('Headphone cup',(side*.305,.025,3.04),(.075,.14,.18),black); cube('Headphone magenta detail',(side*.36,-.07,3.05),(.025,.09,.13),pink,.01)
 # iris and eye shapes on forward face; thin geometry
 sphere('Eye white',(side*.123,-.204,3.035),(.10,.026,.13),ivory); sphere('Iris',(side*.123,-.226,3.035),(.066,.018,.102),iris); sphere('Pupil',(side*.123,-.242,3.035),(.031,.012,.072),ink); sphere('Eye highlight',(side*.102,-.254,3.078),(.023,.008,.025),ivory)
 line('Upper lashes',[(side*.03,-.219,3.10),(side*.10,-.235,3.17),(side*.19,-.20,3.12),(side*.235,-.18,3.09)],.013,ink)
 line('Eyebrow',[(side*.055,-.218,3.20),(side*.13,-.23,3.225),(side*.205,-.19,3.20)],.008,hair)
line('Mouth',[(-.05,-.196,2.84),(0,-.214,2.83),(.05,-.196,2.84)],.006,ink)
sphere('Nose',(0,-.222,2.92),(.024,.025,.027),skin)
# cap and asymmetrical tapered bangs
loft('Hair cap',[(3.06,0,.08,.29,.19),(3.17,0,.04,.30,.23),(3.29,0,.025,.27,.22),(3.39,0,.025,.16,.14),(3.42,0,.025,.025,.025)],hair,48)
for j in range(7):
 x=-.25+j*.08; endx=x-.075; ribbon('Tapered fringe',[(endx,-.218,3.07+(j%3)*.035),(x-.035,-.235,3.19),(x,-.17,3.33)],[.008,.055,.046],[.009,.022,.025],hair2 if j%3==0 else hair)
for side in (-1,1):
 ribbon('Side hair lock',[(side*.22,-.13,2.75),(side*.29,-.12,2.91),(side*.29,-.10,3.12),(side*.23,-.04,3.30)],[.006,.045,.062,.045],[.008,.03,.045,.04],hair)
 # long, broad curved twin-tails, taper at both ends; multiple overlapping locks
 for j in range(4):
  offset=(j-1.5)*.10
  pts=[(side*(.47+offset*.8),.17+j*.018,.27+(j%2)*.10),(side*(.68+offset),.20+j*.018,.65),(side*(.76+offset),.25+j*.018,1.25),(side*(.67+offset),.24+j*.018,1.90),(side*(.55+offset*.8),.17+j*.018,2.55),(side*(.34+offset*.3),.10,3.30)]
  ribbon('Twin tail tapered lock',pts,[.008,.10,.14,.14,.11,.045],[.01,.055,.075,.08,.07,.04],hair2 if j==0 else hair)
 cube('Hair mount',(side*.34,.08,3.34),(.13,.16,.22),black,.02);ob=cube('Magenta hair clip',(side*.35,-.01,3.39),(.045,.035,.25),pink,.008);ob.rotation_euler.y=side*.25
# left shoulder 01 marking as text geometry, facing front
bpy.ops.object.text_add(location=(-.49,-.125,2.42),rotation=(math.pi/2,0,0));ob=bpy.context.object;ob.name='Shoulder 01';ob.data.body='01';ob.data.size=.10;ob.data.extrude=.001;material(ob,pink)
# turntable cameras and saved front/quarter/rear render
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sh=sc.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='WORLD';sc.world.color=(.10,.10,.10);sc.render.resolution_x=1000;sc.render.resolution_y=1200;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
bpy.ops.object.camera_add(location=(0,-8,2.1)); cam=bpy.context.object;cam.name='Review camera';cam.data.type='ORTHO';cam.data.ortho_scale=4.35;sc.camera=cam
for label,pos in [('front',(0,-8,2.05)),('quarter',(5,-8,3.2)),('back',(0,8,2.05))]:
 cam.location=pos;cam.rotation_euler=(Vector((0,0,1.82))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(OUT/('miku_official_study_'+label+'.png'));bpy.ops.render.render(write_still=True)
cam.location=(0,-8,2.05);cam.rotation_euler=(Vector((0,0,1.82))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(OUT/'miku_official_study_front.png');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'miku_official_study.blend'));print('MIKU_STUDY objects',len(sc.objects),'meshes',sum(o.type=='MESH' for o in sc.objects),'curves',sum(o.type=='CURVE' for o in sc.objects))
