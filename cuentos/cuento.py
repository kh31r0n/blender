"""Renderiza las páginas de un cuento: escenario, personajes y objeto juntos, con luz y sombras comunes.

    blender -b --factory-startup -P cuento.py -- <cuento.json> <carpeta de salida> [--calidad gratis|hd] [--paginas 1,3]

cuento.json: {"estilo", "protagonista": {genero, piel, peinado, ropa}, "paginas": [{"escenario", "actores": [{quien, pose, x, y, espejo}], "objeto": {id, x, y} | null}]}
Salidas por página: pagina-N.mp4 (bucle) y pagina-N.jpg (imagen fija para el PDF y la carátula del vídeo).
"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decorados import *
from selvas import *

CALIDAD = {"gratis": dict(ancho=1280, fps=12, muestras=12, fija=1600, crf="MEDIUM"), "hd": dict(ancho=1920, fps=24, muestras=32, fija=3000, crf="HIGH")}

PASO = 26   # distancia entre un personaje y el siguiente: más que el grueso de uno


def pagina(q, prota, estilo, cal):
    k = CALIDAD[cal]; sc = escena(estilo, k["ancho"], k["ancho"] * 3 // 4, k["muestras"], False); encuadre(sc); grupos = []
    def grupo(n): c = bpy.data.collections.new(n); sc.collection.children.link(c); grupos.append(c); return c
    d = Decorado(q["escenario"], estilo, grupo("Decorado")); act = []; hondo = 20
    for i, a in enumerate(q["actores"]):
        p = PersonajeM(prota if a["quien"] == "protagonista" else a["quien"], a["pose"], estilo, grupo(f"Personaje {i}"))
        act.append((p, Matrix.Translation((a["x"], -hondo, a["y"])) @ Matrix.Diagonal((-1 if a.get("espejo") else 1, 1, 1, 1)), i * .37)); hondo += max(PASO, p.grueso + 6)
    ob = q.get("objeto"); o = Objeto(ob["id"], estilo, grupo("Objeto")) if ob else None; soles(sc, grupos); enfoque(sc, estilo, not d.aire)
    def pon(t):   # la cámara no se mueve: un zoom en bucle, por leve que sea, marea
        d.pose(t)
        for p, M, f0 in act: p.pose(M, t, f0)
        if o: o.pose(ob["x"], ob["y"], -hondo, t)
        bpy.context.view_layer.update()
    return sc, pon


CALIDAD2 = {"gratis": dict(ancho=1600, fps=12, muestras=10, fija=2000, crf="MEDIUM"), "hd": dict(ancho=2560, fps=24, muestras=24, fija=4000, crf="HIGH")}


def pagina2(q, prota, estilo, cal):
    """Una doble página del cuento. Cada actor trae su sitio y su tamaño (k)."""
    k = CALIDAD2[cal]; sc = escena2(estilo, k["ancho"], k["ancho"] // 2, k["muestras"], False); encuadre2(sc); grupos = []
    def grupo(n): c = bpy.data.collections.new(n); sc.collection.children.link(c); grupos.append(c); return c
    lado = "vineta" if q.get("plano") == "vineta" else q["lado"]
    d = paisaje(q["escenario"], estilo, lado, grupo("Decorado"), grupo("Suelo")); act = []; hondo = 20
    for i, a in enumerate(q["actores"]):
        p = PersonajeM(prota if a["quien"] == "protagonista" else a["quien"], a["pose"], estilo, grupo(f"Personaje {i}")); e = a["k"]
        if q["escenario"] == "cuarto": p.ambiente(d.zona["fondo"], .20)
        act.append((p, Matrix.Translation((a["x"], -hondo, a["y"])) @ Matrix.Diagonal((-e if a.get("espejo") else e, e, e, 1)), 0 if estilo in GIGANTES else i * .37)); hondo += (max(PASO, p.grueso * e + 8) if estilo in GIGANTES else PASO) * max(1, e)   # quien va montado se mece con su amigo
    ob = q.get("objeto"); o = ObjetoM(ob["id"], estilo, grupo("Objeto")) if ob else None; soles(sc, grupos); enfoque2(sc, estilo, d.dentro, q.get("plano") == "cerca")
    def pon(t):
        d.pose(t)
        for p, M, f0 in act: p.pose(M, t, f0)
        if o: e = q["actores"][-1]["k"]; o.pose(ob["x"], ob["y"], -hondo + (PASO - 24) * max(1, e), t, ob["k"])
        bpy.context.view_layer.update()
    return sc, pon


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, x=None: A[A.index("--" + n) + 1] if "--" + n in A else x
    C = json.load(open(A[0])); sal = A[1]; cal = arg("calidad", "gratis"); mayor = C["estilo"] in PAGINAS_DOBLES; k = (CALIDAD2 if mayor else CALIDAD)[cal]; alto = lambda w: w // 2 if mayor else w * 3 // 4; monta = pagina2 if mayor else pagina; os.makedirs(sal, exist_ok=True); cuales = [int(x) for x in arg("paginas", ",".join(str(i + 1) for i in range(len(C["paginas"])))).split(",")]; t0 = time.time()
    for n in cuales:
        t = time.time(); sc, pon = monta(C["paginas"][n - 1], C["protagonista"], C["estilo"], cal); r = sc.render; N = int(D["bucle"] * k["fps"])
        # imagen fija, en el momento más expresivo del bucle
        pon(.12); r.resolution_x, r.resolution_y = k["fija"], alto(k["fija"]); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92; r.filepath = os.path.join(sal, f"pagina-{n}.jpg"); bpy.ops.render.render(write_still=True)
        r.resolution_x, r.resolution_y = k["ancho"], alto(k["ancho"]); r.fps = k["fps"]; r.image_settings.media_type = "VIDEO"; r.image_settings.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = k["crf"]; r.ffmpeg.ffmpeg_preset = "GOOD"; r.ffmpeg.audio_codec = "NONE"; r.ffmpeg.gopsize = N
        sc.frame_start, sc.frame_end = 0, N - 1; r.use_file_extension = False; r.filepath = os.path.join(sal, f"pagina-{n}.mp4")
        bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(lambda s, dg=None: pon(s.frame_current / N)); bpy.ops.render.render(animation=True); bpy.app.handlers.frame_change_pre.clear()
        print("PAGINA", n, C["paginas"][n - 1]["escenario"], round(time.time() - t, 1), "s", os.path.getsize(r.filepath) // 1024, "KB", flush=True)
    print("CUENTO", cal, round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__": main()
