"""Jerusalén · Generador del decorado de anime. Se ejecuta con Blender en segundo plano."""
from pathlib import Path
import sys,argparse,math
import bpy

DIR=Path(__file__).resolve().parent
sys.path[:0]=[str(DIR),str(DIR.parents[1]),str(DIR.parents[1]/"valle")]
import tema_anime as T
import pigmentos as P
import canteria as C
import recinto as A
import ciudad
import ambiente
from relieve import coleccion,objeto

def camara(s,n,p,grados,f,h,despl=0,ortho=0,picado=0):
    d=bpy.data.cameras.new(n)
    o=objeto("Cámara · "+n,d,s.collection,p)
    d.sensor_fit="HORIZONTAL"
    d.sensor_width=36
    d.lens=f*36/1344
    d.shift_y=(h-378)/1344
    d.shift_x=despl/1344
    d.clip_start=.08
    d.clip_end=1900
    d.passepartout_alpha=1
    if ortho:
        d.type="ORTHO"
        d.ortho_scale=ortho
    o.rotation_euler=(math.radians(90-picado),0,math.radians(grados))
    s.camera=o
    return o

def ordenar(arbol):
    niveles={}
    entradas={n:[] for n in arbol.nodes}
    for link in arbol.links:
        entradas[link.to_node].append(link.from_node)
    cola=[(n,0) for n in arbol.nodes if n.type in ("OUTPUT_MATERIAL","OUTPUT_WORLD","GROUP_OUTPUT")]
    while cola:
        n,k=cola.pop()
        if k>niveles.get(n,-1):
            niveles[n]=k
            cola.extend((q,k+1) for q in entradas[n])
    filas={}
    for n in arbol.nodes:
        k=niveles.get(n,0)
        n.location=(-245*k,filas.get(k,0))
        filas[k]=n.location.y-(500 if n.type in ("TEX_IMAGE","TEX_BRICK","MAP_RANGE") else 346)

def vista_inicial(sc):
    bpy.context.window.scene=sc
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!="VIEW_3D":
                continue
            sp=area.spaces.active
            sp.clip_start=.065
            sp.clip_end=2100
            sp.shading.color_type="MATERIAL"
            sp.region_3d.view_distance=198
            sp.region_3d.view_location=(0,0,11.8)
            sp.overlay.show_overlays=False
            if screen.name=="Layout":
                sp.shading.type="MATERIAL"
                sp.shading.use_scene_world=True
                sp.shading.use_scene_lights=True
                sp.region_3d.view_perspective="CAMERA"
                sp.region_3d.view_camera_zoom=12

def construir(op):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene
    P.preparar()
    base=coleccion("JERUSALÉN  ·  Decorado",s.collection)
    C.perimetro(base)
    A.galerias(base)
    A.interior(base)
    A.santuario(base)
    A.fortaleza(base)
    print("Arquitectura lista",flush=True)
    ciudad.exterior(base)
    ambiente.peregrinos(base)
    ambiente.incienso(base)
    sol=T.sol((-.47,-.89,.78),blando=1.52)
    sol.data.use_shadow_jitter=True
    sol.data.shadow_jitter_overblur=1
    base.objects.link(sol)
    s.collection.objects.unlink(sol)
    mundo=P.cielo()
    tomas=[
        ("01  Jerusalén",(138.2,-160.2,43.0),44.15,1051,225,18),
        ("02  Puerta oriental",(0,-207,17.2),0,929,402),
        ("03  El santuario",(6.2,-7.27,10.42),9.1,467,370,0,0,-20.5),
        ("04  El recinto",(0,4,310),-90,1000,378,0,406,90),
        ("05  El pórtico",(-51.22,-57,9.21),-17.5,884,451)]
    escenas=[]
    for i,(n,*params) in enumerate(tomas):
        sc=s if i==0 else bpy.data.scenes.new(n)
        if i:
            sc.collection.children.link(base)
        sc.name=n
        T.render(sc,1920,1080,48)
        sc.world=mundo
        sc.render.fps=24
        sc.frame_end=240
        sc.unit_settings.system="METRIC"
        sc.cursor.location=[(0,-61,7.2),(0,-112,-.03),(1,-.1,7.2),(0,-62,7.2),(-47,-49,7.2)][i]
        sc.render.filepath="//renders/"+n[:2]+"_"
        sc.render.image_settings.color_mode="RGB"
        camara(sc,n,*params)
        escenas.append(sc)
    vista_inicial(s)
    for m in P.M.values():
        ordenar(m.node_tree)
    ordenar(mundo.node_tree)
    ordenar(P.AIRE)
    if op.blend:
        bpy.data.texts.new("LEER · Jerusalén").write((DIR/"README.md").read_text())
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    if op.blend:
        ruta=Path(op.blend).resolve()
        if ruta.exists():
            raise FileExistsError("Usa otro nombre para conservar el archivo anterior.")
        bpy.ops.wm.save_as_mainfile(filepath=str(ruta),compress=True)
    if op.ver:
        for k in op.ver.split(","):
            sc=escenas[int(k)-1]
            sc.render.resolution_x=op.ancho
            sc.render.resolution_y=round(op.ancho*9/16)
            sc.eevee.taa_render_samples=op.muestras
            sc.render.filepath=str(Path(op.prefijo+str(k)+".png").resolve())
            bpy.ops.render.render(scene=sc.name,write_still=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--blend")
    p.add_argument("--ver")
    p.add_argument("--prefijo",default="/tmp/templo")
    p.add_argument("--ancho",type=int,default=1152)
    p.add_argument("--muestras",type=int,default=6)
    construir(p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []))
