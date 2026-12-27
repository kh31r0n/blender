"""Construye el decorado del olivar en un archivo nuevo. Ejecutar con Blender en segundo plano."""
import sys, argparse, tempfile
from pathlib import Path
from math import radians
import bpy
AQUI=Path(__file__).resolve().parent
sys.path[:0]=[str(AQUI),str(AQUI.parent)]
import tema_anime as T
import pintura
import relieve as R
import olivar as O

def camara(sc,c,nombre,x,y,z,f,horizonte,giro=0):
    d=bpy.data.cameras.new(nombre)
    d.sensor_fit="HORIZONTAL"
    d.sensor_width=36
    d.lens=36*f/1344
    d.shift_y=(horizonte-378)/1344
    d.clip_start=.05
    d.clip_end=1600
    d.passepartout_alpha=1
    o=R.objeto(nombre,d,c,(x,y,z))
    o.rotation_euler=(radians(90),0,radians(giro))
    sc.camera=o
    return o

def miniaturas(sol):
    """Renderiza cada recurso aislado. Las vistas previas forman parte del .blend."""
    s=bpy.data.scenes.new("Estudio de miniaturas")
    px=256
    T.render(s,px,px,12)
    s.render.film_transparent=True
    s.render.image_settings.color_mode="RGBA"
    s.collection.objects.link(sol)
    cam=camara(s,s.collection,"Cámara de estudio",0,-6,0,1100,378)
    cam.data.type="ORTHO"
    cam.rotation_euler.x=radians(80)
    recursos=[(bpy.data.collections["Olivo viejo · Raíz, cruz y copa"],9.30,2.37),
              (bpy.data.collections["Lentisco 41"],2.9,.58),
              (bpy.data.objects["Caliza 01"],3.49,.24),
              (bpy.data.objects["Espigas"],1.89,.45)]
    with tempfile.TemporaryDirectory(prefix="olivar_") as tmp:
        for i,(asset,ancho,centro) in enumerate(recursos):
            if isinstance(asset,bpy.types.Collection):
                modelo=O.plantar(s.collection,asset,"Muestra",0,0,z=0)
            else:
                modelo=asset.copy()
                modelo.asset_clear()
                s.collection.objects.link(modelo)
                modelo.location=(0,0,0)
            cam.location=(0,-6,centro+1.058)
            cam.data.ortho_scale=ancho
            s.render.filepath=str(Path(tmp)/f"recurso{i}.png")
            bpy.ops.render.render(scene=s.name,write_still=True)
            with bpy.context.temp_override(id=asset):
                bpy.ops.ed.lib_id_load_custom_preview(filepath=s.render.filepath)
            bpy.data.objects.remove(modelo,do_unlink=True)
    bpy.data.scenes.remove(s)

def ordenar(arbol):
    # Los nodos se agrupan por distancia a la salida para poder editar cada receta.
    pendientes=[(n,0) for n in arbol.nodes if n.type in {"OUTPUT_MATERIAL","OUTPUT_WORLD","GROUP_OUTPUT"}]
    previos={n:[] for n in arbol.nodes}
    for link in arbol.links:
        previos[link.to_node].append(link.from_node)
    alturas={}
    while pendientes:
        n,a=pendientes.pop()
        if a>alturas.get(n,-1):
            alturas[n]=a
            pendientes.extend((prev,a+1) for prev in previos[n])
    filas={}
    for n in arbol.nodes:
        a=alturas.get(n,0)
        n.location=(-245*a,filas.get(a,0))
        filas[a]=n.location.y-(480 if n.type in {"TEX_IMAGE","TEX_NOISE","MAP_RANGE"} else 335)

def hacer(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    sc=bpy.context.scene
    base=R.coleccion("VALLE  |  Terreno e iluminación",sc.collection)
    mt=pintura.preparar()
    print("Pintura lista",flush=True)
    guia=R.suelo(R.coleccion("01   Sendero",base),mt)
    R.montanas(R.coleccion("02   Cordilleras",base),mt)
    R.paredes(R.coleccion("03   Escarpes",base),mt)
    print("Relieve listo",flush=True)
    R.pedregal(R.coleccion("08   Pedregal",base),mt)
    O.flora(base,mt)
    O.cornisas(base)
    olivo=O.olivo(mt)
    print("Olivo listo", flush=True)
    O.plantar(base,olivo,"Olivo junto a la cámara",-4.52,2.41,.81,-1.1)
    sol=T.sol((-.89,-.038,.91),blando=2.35)
    sol.data.use_shadow_jitter=True
    sol.data.shadow_jitter_overblur=1
    base.objects.link(sol)
    sc.collection.objects.unlink(sol)
    cielo=pintura.cielo()
    tomas=[
        ("01  Olivo a la derecha",0,0,1.64,1100,312,0),
        ("02  Olivo a la izquierda",0,0,1.64,1100,312,0),
        ("03  La garganta",5.36,30,1.6,1000,335,0),
        ("04  Vista del valle",9.07,57,3.00,1050,299,1.64)]
    escenas=[]
    for i,(n,*params) in enumerate(tomas):
        s=sc if i==0 else bpy.data.scenes.new(n)
        s.name=n
        if i:
            s.collection.children.link(base)
        T.render(s,1920,1080,32)
        s.world=cielo
        s.render.fps=24
        s.frame_end=240
        s.unit_settings.system="METRIC"
        y=(7.5,7.5,37.5,79)[i]
        s.cursor.location=(R.eje(y),y,R.rasante(y))
        s.view_layers[0].update()
        guia.hide_set(True,view_layer=s.view_layers[0])
        s.eevee.taa_samples=16
        s.render.filepath="//renders/"+n[:2]+"_"
        s.render.image_settings.color_mode="RGB"
        camara(s,s.collection,"Cámara "+n,*params)
        if i==0:
            for x,y,tam in [(-3.54,8.96,1.09),(-2.05,8.62,.69),(-1.65,9.6,.41)]:
                O.plantar(s.collection,bpy.data.collections["Lentisco 43"],"Lentisco del paso",x,y,tam,.5*x)
            O.plantar(s.collection,olivo,"Olivo de la curva · Este",3.85,10.52,1.0,0)
        if i==1:
            O.plantar(s.collection,olivo,"Olivo de la curva · Oeste",-3.42,11.6,1.0,3.17)
            R.bloque(s.collection,mt,3.37,7.36,.97,.85,1.07,277,n="Peña de levante")
            O.plantar(s.collection,bpy.data.collections["Lentisco 42"],"Lentisco tras la peña",3.21,9.88,.98,.32)
        escenas.append(s)
    bpy.context.window.scene=sc
    if args.blend:
        miniaturas(sol)
        for m in mt.values():
            ordenar(m.node_tree)
        ordenar(cielo.node_tree)
        ordenar(pintura.BRUMA)
        bpy.data.texts.new("LEER · Valle del olivo").write((AQUI/"README.md").read_text())
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                sp=area.spaces.active
                sp.clip_end=1800
                sp.clip_start=.04
                sp.shading.color_type="MATERIAL"
                sp.region_3d.view_distance=11
                sp.region_3d.view_location=(.32,9.7,1.74)
                if screen.name=="Layout":
                    sp.shading.type="MATERIAL"
                    sp.shading.use_scene_world=True
                    sp.shading.use_scene_lights=True
                sp.overlay.show_overlays=False
                sp.region_3d.view_perspective="CAMERA"
                sp.region_3d.view_camera_zoom=14
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    if args.blend:
        if Path(args.blend).exists():
            raise FileExistsError("Elige otro nombre para conservar el archivo existente")
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.blend).resolve()),compress=True)
    if args.ver:
        for k in args.ver.split(","):
            s=escenas[int(k)-1]
            s.render.resolution_x=args.ancho
            s.render.resolution_y=round(args.ancho*9/16)
            s.eevee.taa_render_samples=args.muestras
            s.render.filepath=str(Path(args.prefijo+str(k)+".png").resolve())
            bpy.ops.render.render(scene=s.name,write_still=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--blend")
    p.add_argument("--ver")
    p.add_argument("--prefijo",default="/tmp/valle")
    p.add_argument("--ancho",type=int,default=960)
    p.add_argument("--muestras",type=int,default=4)
    hacer(p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []))
