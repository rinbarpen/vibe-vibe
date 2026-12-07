import bpy, math
from pathlib import Path
from mathutils import Vector
OUT=Path('/home/rczx/orca/workspaces/vibe-coding/coral/output/blender-mcp-test')
bpy.ops.wm.open_mainfile(filepath=str(OUT/'miku_official_study.blend'))
hair=bpy.data.materials['03 Hair turquoise']
# Smooth the formed tapered locks while retaining their distinct silhouettes.
for ob in bpy.context.scene.objects:
 if ob.type=='MESH' and (ob.name.startswith('Twin tail tapered lock') or ob.name.startswith('Tapered fringe') or ob.name.startswith('Side hair lock')):
  mod=ob.modifiers.new('Soft sculpted hair','SUBSURF'); mod.levels=2; mod.render_levels=2
# Back hair surface follows the head rather than exposing the rear of the skin mesh.
rings=[(2.74,.16,.11),(2.82,.23,.19),(2.96,.285,.23),(3.12,.29,.235),(3.25,.25,.215),(3.34,.16,.15)]
verts=[];faces=[]; N=24
for z,rx,ry in rings:
 for i in range(N+1):
  a=math.pi*i/N; verts.append((rx*math.cos(a),.012+ry*math.sin(a),z))
for j in range(len(rings)-1):
 for i in range(N):
  a=j*(N+1)+i;faces.append((a,a+1,a+N+2,a+N+1))
mesh=bpy.data.meshes.new('Back hair surface');mesh.from_pydata(verts,[],faces);mesh.update();obj=bpy.data.objects.new('Back hair surface',mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(hair)
for p in mesh.polygons:p.use_smooth=True
mod=obj.modifiers.new('Hair surface thickness','SOLIDIFY');mod.thickness=.015
mod=obj.modifiers.new('Hair surface smooth','SUBSURF');mod.levels=2
sc=bpy.context.scene;cam=sc.camera
for label,pos in [('front',(0,-8,2.05)),('quarter',(5,-8,3.2)),('back',(0,8,2.05))]:
 cam.location=pos;cam.rotation_euler=(Vector((0,0,1.82))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(OUT/('miku_official_refined_'+label+'.png'));bpy.ops.render.render(write_still=True)
cam.location=(0,-8,2.05);cam.rotation_euler=(Vector((0,0,1.82))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(OUT/'miku_official_refined_front.png');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'miku_official_refined.blend'));print('REFINED objects',len(sc.objects))
