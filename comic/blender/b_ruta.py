"""Genera el archivo de maqueta y dos vistas de revisión."""
import argparse
import json
from pathlib import Path
import sys
import time

aqui = Path(__file__).resolve().parent
sys.path[:0] = [str(aqui),str(aqui.parent)]
import bpy
import numpy as np
import mapa_3d as mapa
import tema_mapa as tema


def escena(sc,op,d,g):
    # Enlace al mapa versionado. Las luces y la cámara pertenecen a cada escena.
    with bpy.data.libraries.load(str(op.mapa),link=True) as (src,dst):
        dst.objects = list(src.objects)
    for ob in dst.objects:
        if ob.name=="Pueblos":
            # Atenuar solo las manzanas próximas al vehículo en esta escena.
            ob = ob.copy()
            ob.data = ob.data.copy()
            bloques = np.empty(len(ob.data.vertices)*3,dtype="f")
            ob.data.vertices.foreach_get("co",bloques)
            bloques = bloques.reshape(-1,8,3)
            from mathutils.kdtree import KDTree
            camino = mapa.remuestrear(np.array(d["camino"],float)[:,:2],.008)
            kd = KDTree(len(camino))
            for i,(x,y) in enumerate(camino):
                kd.insert((x,y,0),i)
            kd.balance()
            dist = np.array([kd.find((x,y,0))[2] for x,y in bloques[:,:,:2].mean(axis=1)])
            alto = bloques[:,:,2]
            base = alto.min(axis=1)[:,None]
            escala = .22+.78*np.clip((dist/d["ancho"]-.009)/.015,0,1)
            alto[:] = base+(alto-base)*escala[:,None]
            ob.data.vertices.foreach_set("co",bloques.ravel())
            ob.data.update()
        if ob.type=="MESH" and not ob.name.startswith("Prototipo"):
            sc.collection.objects.link(ob)
    tema.preparar(sc,d["ancho"])
    tema.encuadrar(sc,*tema.vista_general(d),46,4)
    sc.camera.data.clip_start = .01
    sc.render.fps = g["fps"]
    sc.frame_end = g["escenas"][-1]["fin"]
    tema.indicadores(sc,g,json.loads(op.proyecto.read_text())["parametros"])
    sc["mapa"] = op.mapa.name
    sc["datos"] = op.datos.name
    sc["guion"] = op.guion.name
    return dict(fotogramas=sc.frame_end,planos=len(g["escenas"]))


def ejecutar(op):
    import gp_base as GB
    if op.etapa=="escena":
        bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    g = json.loads(op.guion.read_text())
    d = json.loads(op.datos.read_text())
    if op.etapa!="escena" and (sc["guion"],sc["mapa"],sc["datos"])!=(op.guion.name,op.mapa.name,op.datos.name):
        raise ValueError("Cambió el guion, el mapa o los datos. Regenera la escena.")
    if op.etapa=="render":
        import os, subprocess
        dispositivo = GB.gpu_cycles(sc)
        sc.render.resolution_percentage = 100
        sc.cycles.samples = 8
        sc.render.image_settings.file_format = "PNG"
        sc.render.film_transparent = False
        sc.render.filepath = str(op.salida.parent/"frames"/"frame_")
        os.makedirs(op.salida.parent/"frames",exist_ok=True)
        sc.frame_start,sc.frame_end = 1,g["escenas"][-1]["fin"]
        bpy.ops.render.render(animation=True)
        frames = sorted((op.salida.parent/"frames").glob("frame_*.png"))
        # H.264 a calidad alta con pixeles cuadrados y perfil compatible con redes.
        cmd = ["ffmpeg","-v","error","-y","-framerate",str(g["fps"]),"-i",
               str(op.salida.parent/"frames"/"frame_%04d.png"),"-c:v","libx264",
               "-preset","slow","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",
               "-an",str(op.salida)]
        subprocess.run(cmd,check=True)
        return dict(video=str(op.salida),fotogramas=len(frames),fps=g["fps"],
                    duracion=len(frames)/g["fps"],dispositivo=dispositivo)
    if op.etapa=="render":
        import os, subprocess
        dispositivo = GB.gpu_cycles(sc)
        sc.render.resolution_percentage = 100
        sc.cycles.samples = 8
        sc.render.image_settings.file_format = "PNG"
        sc.render.film_transparent = False
        carpeta = op.salida.parent/"frames"
        carpeta.mkdir(exist_ok=True)
        sc.render.filepath = str(carpeta/"frame_")
        sc.frame_start,sc.frame_end = 1,g["escenas"][-1]["fin"]
        # Render en bloques: conserva los PNG completos si el controlador gráfico reinicia
        # el proceso de Blender después de una tanda larga.
        inicio = max([0]+[int(p.stem.split("_")[-1]) for p in carpeta.glob("frame_*.png")])
        for f0 in range(inicio+1,sc.frame_end+1,2):
            sc.frame_start=f0
            sc.frame_end=min(sc.frame_end,f0+1)
            bpy.ops.render.render(animation=True)
            sc.frame_end=g["escenas"][-1]["fin"]
        frames = sorted(carpeta.glob("frame_*.png"))
        cmd = ["ffmpeg","-v","error","-y","-framerate",str(g["fps"]),"-i",
               str(carpeta/"frame_%04d.png"),"-c:v","libx264","-preset","slow",
               "-crf","17","-pix_fmt","yuv420p","-movflags","+faststart","-an",str(op.salida)]
        subprocess.run(cmd,check=True)
        return dict(video=str(op.salida),fotogramas=len(frames),fps=g["fps"],
                    duracion=len(frames)/g["fps"],dispositivo=dispositivo)
    if op.etapa=="previa":
        dispositivo = GB.gpu_cycles(sc)
        fotos = []
        carpeta = op.salida.with_suffix("")
        carpeta.mkdir(exist_ok=True)
        for i,e in enumerate(g["escenas"]):
            f = (e["inicio"]+e["fin"])//2
            sc.frame_set(f)
            sc.render.filepath = str(carpeta/f"{i:02d}.png")
            bpy.ops.render.render(write_still=True)
            fotos.append((sc.render.filepath,round((f-1)/g["fps"],1),e["tarjeta"]["nombre"]))
        return dict(fotos=fotos,dispositivo=dispositivo)
    if op.etapa=="escena":
        inf = escena(sc,op,d,g)
    else:
        from animar_ruta import animar
        inf = animar(sc,g,d,np.load(op.mapa.with_suffix(".npy")),op.km)
    bpy.ops.wm.save_as_mainfile(filepath=str(op.salida),compress=True)
    return inf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--etapa",choices=["mapa","escena","animacion","previa","render"],required=True)
    parser.add_argument("--datos",type=Path,required=True)
    parser.add_argument("--salida",type=Path,required=True)
    for k in ("mapa","guion","proyecto","km"):
        parser.add_argument("--"+k,type=Path)
    op = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if op.etapa!="mapa":
        print("INFORME "+json.dumps(ejecutar(op)))
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    d = json.loads(op.datos.read_text())
    ancho = d["ancho"]
    mat = tema.preparar(sc,ancho)
    d["terreno"] = op.salida.with_suffix(".npy").name
    informe = mapa.construir(d,op.datos.parent,mat)
    informe["terreno"] = d["terreno"]
    sc["datos"] = op.datos.name
    k = ancho/10
    fin = np.array(d["lugares"][-1]["xy"])
    z = np.load(op.datos.parent/d["terreno"])
    detalle = (*fin,mapa.interpolar(z,fin,ancho))
    lateral = (-1,0,.65) if d.get("norte_izquierda")=="todos" else (-.75,-1,.53)
    for plano,p,dir_,dist,lente,f in [
            ("general",*tema.vista_general(d),46,4.5),
            ("detalle",detalle,lateral,2.65*k,52,3.2)]:
        tema.encuadrar(sc,p,dir_,dist,lente,f)
        archivo = op.salida.with_suffix("."+plano+".png")
        sc.render.filepath = str(archivo)
        if plano=="general":
            bpy.ops.wm.save_as_mainfile(filepath=str(op.salida),compress=True)
        t = time.monotonic()
        bpy.ops.render.render(write_still=True)
        informe[plano] = dict(archivo=archivo.name,segundos=round(time.monotonic()-t,2))
    print("INFORME "+json.dumps(informe))


if __name__=="__main__":
    main()
