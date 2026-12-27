"""Añade las cámaras interiores al templo abierto en segundo plano."""
from pathlib import Path
import sys,argparse
import bpy
DIR=Path(__file__).resolve().parent
sys.path[:0]=[str(DIR),str(DIR.parent),str(DIR.parents[1]),str(DIR.parents[1]/"valle")]
import templo
import color
color.pintar()

from taller import *
import santuario,salas,oficios,levitas,portico
base=bpy.data.collections["JERUSALÉN  ·  Decorado"]
mundo=bpy.context.scene.world
bpy.context.preferences.filepaths.save_version=0

def escena(datos):
    n,p,fin,mm,cursor,shift=datos
    sc=bpy.data.scenes.new(n)
    sc.collection.children.link(base)
    T.render(sc,1920,1080,32)
    sc.eevee.shadow_pool_size="1024"
    sc.eevee.shadow_resolution_scale=.62
    sc.world=mundo
    sc.frame_end=240
    sc.render.fps=24
    sc.unit_settings.system="METRIC"
    sc.cursor.location=cursor
    sc.render.filepath="//renders/"+n[:2]+"_"
    sc.render.image_settings.color_mode="RGB"
    d=bpy.data.cameras.new(n)
    cam=objeto("Cámara · "+n,d,sc.collection,p)
    cam.rotation_euler=(fin-p).to_track_quat("-Z","Y").to_euler()
    d.lens=mm
    d.clip_start=.035
    d.clip_end=1200
    d.shift_y=shift
    d.passepartout_alpha=1
    sc.camera=cam
    g=bpy.data.node_groups.new("Luz en el aire · "+n[:2],"CompositorNodeTree")
    sc.compositing_node_group=g
    g.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    src=g.nodes.new("CompositorNodeRLayers")
    src.scene=sc
    src.location=(-400,160)
    dest=g.nodes.new("NodeGroupOutput")
    dest.location=(200,160)
    gl=g.nodes.new("CompositorNodeGlare")
    gl.location=(-110,160)
    gl.inputs["Type"].default_value="Fog Glow"
    gl.inputs["Size"].default_value=.58
    gl.inputs["Strength"].default_value=.49
    gl.inputs["Threshold"].default_value=1.12
    g.links.new(src.outputs[0],gl.inputs[0])
    g.links.new(gl.outputs[0],dest.inputs[0])
    return sc

def construir(op):
    estancias=[santuario.nave(base),salas.consejo(base),salas.tesoro(base),salas.ofrenda(base),salas.hogar(base),oficios.panaderia(base),oficios.aljibe(base),levitas.coro(base),portico.salomon(base)]
    for c in base.children:
        if c.name.startswith("09"):
            for o in c.all_objects:
                x,y,z=o.location
                if 30<x<51 and -31<y<64:
                    o.location.x+=21 if x<36 else 13
                if -49.8<x<-31 and -25<y<45:
                    o.location.x=-50.26+(x+42)*.097
    escenas={s.name[:2]:s for s in bpy.data.scenes}
    for sala in estancias:
        for plano in sala.tomas:
            sc=escena(plano)
            escenas[sc.name[:2]]=sc
    sc=escenas["06"]
    templo.vista_inicial(sc)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                sp=area.spaces.active
                sp.region_3d.view_distance=7
                sp.region_3d.view_location=sc.cursor.location
                if screen.name=="Layout":
                    sp.camera=sc.camera
                    sp.region_3d.view_perspective="CAMERA"
                    sp.region_3d.view_camera_zoom=9
                    sp.shading.use_compositor="CAMERA"
    bpy.data.orphans_purge(do_recursive=True)
    if op.blend:
        path=Path(op.blend).resolve()
        if path.exists():
            raise FileExistsError(path)
        notas=bpy.data.texts.get("LEER · Jerusalén") or bpy.data.texts.new("LEER · Jerusalén")
        notas.clear()
        notas.write((DIR/"README.md").read_text())
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    if op.ver:
        for k in op.ver.split(","):
            sc=escenas[k.zfill(2)]
            sc.render.resolution_x=op.ancho
            sc.render.resolution_y=round(op.ancho*9/16)
            sc.eevee.taa_render_samples=op.muestras
            sc.render.filepath=str(Path(op.prefijo+str(k)+".png").resolve())
            bpy.ops.render.render(scene=sc.name,write_still=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--blend")
    p.add_argument("--ver")
    p.add_argument("--prefijo",default="/tmp/interior")
    p.add_argument("--ancho",type=int,default=960)
    p.add_argument("--muestras",type=int,default=6)
    construir(p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []))

