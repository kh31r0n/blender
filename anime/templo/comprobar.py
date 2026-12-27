"""Abre el archivo guardado y comprueba las tomas. No modifica el original."""
import bpy, math,sys
from mathutils import Vector
from pathlib import Path

archivo=Path(bpy.data.filepath)
destino=archivo.parent
if "--destino" in sys.argv:
    destino=Path(sys.argv[sys.argv.index("--destino")+1]).resolve()
tomas=sorted(bpy.data.scenes,key=lambda s:s.name)
assert len(tomas)==5 and bpy.context.scene==tomas[0]
assert len({s.camera for s in tomas})==5
assert not bpy.data.libraries
ims=[i for i in bpy.data.images if i.source=="FILE" and i.type=="IMAGE"]
assert len(ims)==2 and all(i.packed_file for i in ims)
print("Texturas incluidas",[(i.name,i.packed_file.size) for i in ims])
base=tomas[0].collection.children[0]
assert len(base.children)==10
print("Geometría",len(bpy.data.meshes),"mallas",sum(len(m.vertices) for m in bpy.data.meshes),"vértices")
for i,s in enumerate(tomas,1):
    assert s.collection.children[0]==base and s.camera in s.objects.values()
    assert s.world==tomas[0].world and s.render.engine=="BLENDER_EEVEE"
    assert (s.render.resolution_x,s.render.resolution_y)==(1920,1080)
    assert s.camera.data.type==("ORTHO" if i==4 else "PERSP")
    bpy.context.window.scene=s
    g=bpy.context.evaluated_depsgraph_get()
    p=s.cursor.location
    hit,pt,n,_,obj,_=s.ray_cast(g,p+Vector((0,0,.6)),Vector((0,0,-1)))
    assert hit and abs(pt.z-p.z)<.06,(s.name,hit,pt,p,obj)
    print(s.name,"· cursor sobre",obj.name,flush=True)
    if "--planos" in sys.argv:
        s.render.filepath=str(destino/"planos"/("templo_%02d.png"%i))
        bpy.ops.render.render(scene=s.name,write_still=True)

def alzados():
    # La escena de inspección reutiliza la arquitectura y existe solo en memoria.
    s=bpy.data.scenes.new("Estudio arquitectónico")
    s.render.engine="BLENDER_EEVEE"
    s.eevee.taa_render_samples=24
    s.render.resolution_percentage=100
    s.render.resolution_x=1440
    s.render.resolution_y=756
    s.render.film_transparent=True
    s.render.image_settings.file_format="PNG"
    s.render.image_settings.color_mode="RGBA"
    s.view_settings.view_transform="Standard"
    s.view_settings.look="None"
    s.world=tomas[0].world
    for col in base.children:
        if int(col.name[:2])<5:
            s.collection.children.link(col)
        elif col.name.startswith("05"):
            for o in col.objects:
                s.collection.objects.link(o)
    sol=bpy.data.objects["Sol"].copy()
    s.collection.objects.link(sol)
    d=bpy.data.cameras.new("Alzados")
    d.type="ORTHO"
    d.clip_end=1200
    cam=bpy.data.objects.new("Cámara de estudio",d)
    s.collection.objects.link(cam)
    s.camera=cam
    for i,(n,yaw,pitch,width) in enumerate([("este",0,0,188),("oeste",180,0,188),("sur",-90,0,256),("planta",-90,90,365)],1):
        rot=math.radians(yaw)
        inc=math.radians(pitch)
        d.ortho_scale=width
        cam.rotation_euler=(math.pi/2-inc,0,rot)
        cam.location=Vector((0,3.2,20.2))+cam.rotation_euler.to_matrix()@Vector((0,0,271))
        v=Vector((-.61,-.81,.93))
        if i!=4:
            v=Vector((v.x*math.cos(rot)-v.y*math.sin(rot),v.x*math.sin(rot)+v.y*math.cos(rot),v.z))
        sol.rotation_euler=v.to_track_quat("Z","Y").to_euler()
        s.render.filepath=str(destino/"alzados"/(n+".png"))
        bpy.ops.render.render(scene=s.name,write_still=True)

if "--alzados" in sys.argv:
    alzados()
print("Comprobaciones correctas")
