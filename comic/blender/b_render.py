# MODO 5 · RENDER (y fotogramas sueltos para la previa): EEVEE, sin interfaz.
#   video:   blender -b 04b_efectos.blend -P b_render.py -- --proyecto DIR --video DIR/render/animacion.mp4 [--vinetas DIR/render/vinetas]
#   previa:  blender -b 04b_efectos.blend -P b_render.py -- --proyecto DIR --fotogramas auto|10,20 --carpeta DIR/previa/iter_1 [--calidad previa]
#   secuencia (estilo parabola): blender -b 04_animacion.blend -P b_render.py -- --proyecto DIR --secuencia CARPETA
#            [--paso 2] [--formato exr|png] [--medir N] [--muestras N]: un archivo por fotograma para postproduccion:
#            CARPETA/exr/fNNNN.exr (OpenEXR multicapa lineal, PIZ: imagen, profundidad, normales y Cryptomatte de objeto
#            y material) y CARPETA/png/fNNNN.png (PNG de 16 bits con la transformada de vista: lo que usa el montaje).
#            Con --paso 2 (la animacion va en dos) renderiza los impares y escribe los pares como enlaces duros al
#            anterior: secuencia completa sin ocupar mas disco. No repite los que ya existen (un render cortado se
#            retoma). Con --medir N solo renderiza N fotogramas repartidos (sin enlaces) y estima el tiempo total.
# El video lleva el audio del secuenciador (voces) en AAC. Las vinetas son un fotograma clave por escena (al 60 %),
# que usan la revision de Gemini y la pagina de comic del montaje.
import os, sys, json, glob, shutil, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import gp_base as GB
import comic_parametros as CP

def fotograma_clave(e, frac=0.6):
    return int(e["inicio"] + (e["fin"] - 1 - e["inicio"]) * frac)

FORMATO_EXR = dict(media_type='MULTI_LAYER_IMAGE', file_format='OPEN_EXR_MULTILAYER', color_depth='16', exr_codec='PIZ')
FORMATO_PNG = dict(media_type='IMAGE', file_format='PNG', color_mode='RGB', color_depth='16', compression=15)

def formato(sc, ajustes):
    im = sc.render.image_settings
    for k, v in ajustes.items(): setattr(im, k, v)           # media_type antes que file_format (Blender 5)

def pasadas_post(sc):
    """Pasadas para componer en postproduccion: profundidad, normales y mascaras Cryptomatte por objeto y material."""
    for vl in sc.view_layers:
        vl.use_pass_z = True; vl.use_pass_normal = True
        vl.use_pass_cryptomatte_object = True; vl.use_pass_cryptomatte_material = True; vl.pass_cryptomatte_depth = 2

def enlazar_pares(carpeta, sub, ext, f_ini, f_fin, renderizados):
    """Los fotogramas que no se renderizan (en dos: los pares) son enlaces duros al ultimo renderizado: la secuencia queda
    completa para el editor sin ocupar mas disco. Se rehacen siempre (un impar renderizado de nuevo cambia de inodo)."""
    d = os.path.join(carpeta, sub); fuente = None; n = 0
    hechos = {f for f in renderizados if os.path.exists(os.path.join(d, f"f{f:04d}{ext}"))}
    primero = min(hechos) if hechos else None
    for f in range(f_ini, f_fin + 1):
        if f in hechos: fuente = f; continue
        src = fuente if fuente is not None else primero
        if src is None: continue
        dst = os.path.join(d, f"f{f:04d}{ext}")
        if os.path.lexists(dst): os.remove(dst)
        os.link(os.path.join(d, f"f{src:04d}{ext}"), dst); n += 1
    return n

def secuencia(sc, a):
    carpeta = a["secuencia"]; fmt = a.get("formato") or "png"; paso = int(a.get("paso") or 1)
    subs = [("png", ".png")] + ([("exr", ".exr")] if fmt == "exr" else [])
    for sub, _ in subs: os.makedirs(os.path.join(carpeta, sub), exist_ok=True)
    inf = dict(dispositivo=GB.gpu_cycles(sc), formato=fmt, muestras=sc.cycles.samples,
               transformada=f"{sc.view_settings.view_transform} / {sc.view_settings.look}")
    sc.render.use_persistent_data = True
    if fmt == "exr": pasadas_post(sc)
    f0 = sc.frame_start + (1 - sc.frame_start % 2 if paso == 2 else 0)
    lista = list(range(f0, sc.frame_end + 1, paso))
    if a.get("medir"):
        n = max(1, int(a["medir"])); lista = [lista[int(i * (len(lista) - 1) / max(1, n - 1))] for i in range(n)]
    hechos, tiempos = 0, []
    rutas = lambda f: [os.path.join(carpeta, sub, f"f{f:04d}{ext}") for sub, ext in subs]
    for f in lista:
        if all(os.path.exists(r) for r in rutas(f)) and not a.get("medir"): continue      # ya hecho: se retoma
        t1 = time.time(); sc.frame_set(f)
        bpy.ops.render.render()
        rr = bpy.data.images["Render Result"]
        for (sub, ext), ruta in zip(subs, rutas(f)):          # .tmp y os.replace: un render cortado no deja medio archivo
            formato(sc, FORMATO_EXR if sub == "exr" else FORMATO_PNG)
            if os.path.lexists(ruta): os.remove(ruta)           # si era un enlace (par), no tocar el impar al que apunta
            rr.save_render(ruta + ".tmp" + ext, scene=sc); os.replace(ruta + ".tmp" + ext, ruta)
        hechos += 1; tiempos.append(time.time() - t1)
        print(f"RENDER f{f:04d} {tiempos[-1]:.1f} s ({hechos}/{len(lista)})", flush=True)
    total = len(range(f0, sc.frame_end + 1, paso))
    inf.update(secuencia=carpeta, renders=hechos, renders_total=total, paso=paso,
               s_por_fotograma=round(sum(tiempos) / len(tiempos), 2) if tiempos else None)
    if lista:
        f = lista[0]; inf["mb_por_fotograma"] = {sub: round(os.path.getsize(r) / 1e6, 1) for (sub, _), r in zip(subs, rutas(f))
                                                 if os.path.exists(r)}
    if tiempos and a.get("medir"):
        inf["estimado_min"] = round(sum(tiempos[1:] or tiempos) / len(tiempos[1:] or tiempos) * total / 60, 1)
    if not a.get("medir") and paso > 1:
        todos = range(f0, sc.frame_end + 1, paso)
        inf["enlaces"] = sum(enlazar_pares(carpeta, sub, ext, sc.frame_start, sc.frame_end, todos) for sub, ext in subs)
    return inf

def main():
    a = GB.argumentos(); dirp = a["proyecto"]
    proy, params = GB.proyecto(dirp)
    if a.get("calidad"): params["calidad"] = a["calidad"]
    tiempos = GB.leer_json(os.path.join(dirp, "tiempos.json"))
    sc = bpy.context.scene
    w, h, pct = CP.resolucion(params)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, pct
    if a.get("muestras") and sc.render.engine == 'CYCLES': sc.cycles.samples = int(a["muestras"])
    informe = dict(resolucion=f"{w * pct // 100}x{h * pct // 100}")
    t0 = time.time()
    if a.get("fotogramas"):
        carpeta = a["carpeta"]; os.makedirs(carpeta, exist_ok=True)
        if a["fotogramas"] == "auto":
            lista = [(e["id"], fotograma_clave(e)) for e in tiempos["escenas"]]
        else:
            lista = [(None, int(x)) for x in str(a["fotogramas"]).split(",") if x]
        salidas = []; escenas = {}
        if a.get("metricas"):
            import tecnico, b_tecnico
            tecnico.aplicar_tema(params); arte = b_tecnico.arte_escenas(dirp)
            for e in GB.leer_json(os.path.join(dirp, "guion.json"))["escenas"]:
                escenas[e["id"]] = dict(e, camara=dict(e["camara"], **{k: v for k, v in arte.get(e["id"], {}).items() if k in ("plano", "objetivo", "objetivos", "movimiento")}))
        for eid, f in lista:
            ruta = os.path.join(carpeta, f"escena_{eid}.png" if eid is not None else f"fotograma_{f:05d}.png")
            GB.render_fotograma(ruta, f); salidas.append(dict(escena=eid, fotograma=f, png=ruta))
            if eid is not None and a.get("metricas") and "comic_indice" in sc:             # arte.fallos: composicion medida
                import metricas
                salidas[-1]["metricas"] = metricas.medir(sc, escenas[eid], f)
        informe["imagenes"] = salidas
    if a.get("secuencia"):
        informe.update(secuencia(sc, a))
    if a.get("vinetas"):
        os.makedirs(a["vinetas"], exist_ok=True); informe["vinetas"] = []
        for e in tiempos["escenas"]:
            ruta = os.path.join(a["vinetas"], f"escena_{e['id']}.png")
            GB.render_fotograma(ruta, fotograma_clave(e)); informe["vinetas"].append(ruta)
    if a.get("video"):
        destino = a["video"]; os.makedirs(os.path.dirname(destino), exist_ok=True)
        tmp = os.path.join(os.path.dirname(destino), "_tmp_video_")
        r = sc.render
        r.image_settings.media_type = 'VIDEO'; r.image_settings.file_format = 'FFMPEG'
        r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'
        r.ffmpeg.constant_rate_factor = 'HIGH'; r.ffmpeg.ffmpeg_preset = 'GOOD'
        r.ffmpeg.audio_codec = 'AAC'; r.ffmpeg.audio_bitrate = 192; r.ffmpeg.audio_channels = 'STEREO'; r.ffmpeg.audio_mixrate = 48000
        r.use_sequencer = True        # solo hay tiras de sonido: la imagen sigue siendo la de la camara
        r.filepath = tmp
        for viejo in glob.glob(tmp + "*"): os.remove(viejo)     # restos de un render interrumpido: no son el resultado
        informe["dispositivo"] = GB.gpu_cycles(sc)                # Cycles en la GPU en ESTE proceso (no viaja en el .blend)
        bpy.ops.render.render(animation=True)
        hechos = sorted(glob.glob(tmp + "*"), key=os.path.getmtime)
        if not hechos: raise SystemExit("el render de video no produjo archivo")
        if os.path.exists(destino): os.remove(destino)
        shutil.move(hechos[-1], destino)
        informe.update(video=destino, fotogramas=sc.frame_end - sc.frame_start + 1)
    informe["segundos"] = round(time.time() - t0, 1)
    print("INFORME " + json.dumps(informe, ensure_ascii=False))

if __name__ == "__main__":
    main()
