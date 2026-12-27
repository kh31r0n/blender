"""Comprueba un archivo ya guardado y genera las vistas sin volver a guardarlo."""
from pathlib import Path
import bpy,sys
from mathutils import Vector as V
destino=Path(bpy.data.filepath).parent/"planos"
tomas=sorted(bpy.data.scenes,key=lambda s:s.name)
assert len(tomas)==21 and tomas[5]==bpy.context.scene
assert len({sc.camera for sc in tomas})==21
assert not bpy.data.libraries
texturas=[i for i in bpy.data.images if i.source=="FILE" and i.type=="IMAGE"]
LAMINAS={"cielo.jpg","ruido.png","velo.png","velo_cenefa.png","relieve_palmera.png","relieve_querubin.png"}
assert {i.name for i in texturas}==LAMINAS and all(i.packed_file for i in texturas)
print("Texturas",[(i.name,i.packed_file.size) for i in texturas])
base=bpy.data.collections["JERUSALÉN  ·  Decorado"]
assert len(base.children)==19
print("Geometría",len(bpy.data.meshes),"mallas",sum(len(m.vertices) for m in bpy.data.meshes),"vértices")
print("Cámara de Layout",[(a.spaces.active.camera.name if a.spaces.active.camera else None,a.spaces.active.region_3d.view_perspective) for a in bpy.data.screens["Layout"].areas if a.type=="VIEW_3D"])
problemas=[]
for i,sc in enumerate(tomas,1):
    assert sc.name.startswith("%02d"%i)
    assert sc.collection.children[0]==base and sc.camera in sc.objects.values()
    assert sc.render.engine=="BLENDER_EEVEE" and sc.world==tomas[0].world
    assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.fps)==(1920,1080,24)
    if i>=6:
        assert sc.compositing_node_group
        assert next(n for n in sc.compositing_node_group.nodes if n.type=='R_LAYERS').scene==sc
    bpy.context.window.scene=sc
    dg=bpy.context.evaluated_depsgraph_get()
    p=sc.cursor.location
    hit,pt,n,_,o,_=sc.ray_cast(dg,p+V((0,0,.45)),V((0,0,-1)))
    # La malla translúcida de un haz de luz no es un obstáculo.
    while hit and o.name.startswith("Haz de luz"):
        hit,pt,n,_,o,_=sc.ray_cast(dg,pt-V((0,0,.001)),V((0,0,-1)))
    if not hit or abs(p.z-pt.z)>.061:
        problemas.append((sc.name,pt[:],p[:],str(o)))
    print(sc.name,"· apoyo",o.name if o else "?",flush=True)
print("Incidencias de suelo",problemas,flush=True)
sc=tomas[5]
bpy.context.window.scene=sc
ctrl=bpy.data.objects["Velo · control de rasgado"]
assert ctrl["Rasgado"]==0.
for prop in (0.,.5,1.,0.):
    ctrl["Rasgado"]=prop
    ctrl.update_tag()
    bpy.context.view_layer.update()
    for lado in ["norte","sur"]:
        o=bpy.data.objects["Velo · "+lado]
        vs=[v.value for v in o.data.shape_keys.key_blocks[1:]]
        print("Velo",lado,prop,vs,flush=True)
        assert all(abs(x-y)<.001 for x,y in zip(vs,[1.]*round(6*prop)+[0.]*(6-round(6*prop))))
    if prop==1 and "--planos" in sys.argv:
        sc.render.filepath=str(destino/"velo_rasgado.png")
        bpy.ops.render.render(scene=sc.name,write_still=True)
if "--planos" in sys.argv:
    for i,sc in enumerate(tomas,1):
        if i<=5 and "--todos" not in sys.argv:
            continue
        sc.render.filepath=str(destino/("toma_%02d.png"%i))
        bpy.ops.render.render(scene=sc.name,write_still=True)
assert not problemas,problemas
print("Verificación terminada")

