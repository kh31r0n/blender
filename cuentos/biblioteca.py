"""Renderiza la biblioteca de los cuentos: fondos, los 160 protagonistas y los secundarios, en todas las poses y estilos.

    ./biblioteca.sh                                 # todo
    SOLO=oscura blender …                           # solo los personajes de esa piel (para retocar o repartir una tanda)
    blender -b --factory-startup -P biblioteca.py -- <estilo> <protagonistas|secundarios|amigos|objetos|fondos> [pose o fondo] <carpeta temporal>

Cada fotograma es una rejilla con todos los personajes a la vez; recortar.py la separa en un WebP animado por personaje.
"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decorados import *
from selvas import *

N = 24                       # fotogramas del bucle de 2 s
PX = 4                       # píxeles por unidad: a 1280 de ancho de página, tamaño real
CEL2 = {"protagonistas": (116, 146, 16), "secundarios": (160, 180, 6)}   # las de 7 a 10; iguales en `lamina2` de cuentos.js


_de = lambda d, c: {k: (w, h, c.get(k), pie, px) for k, (w, h, pie, px) in d["celdas"].items()}   # ancho, alto (unidades), columnas, pie y píxeles por unidad
CEL3 = _de(DG, {"protagonistas": 16, "amigos": 5, "secundarios": 3}); CEL = _de(D, {"protagonistas": 16, "secundarios": 6})   # las de «Amigos gigantes» y 3 a 6 salen de sus JSON


def todos(D=D):
    return [dict(genero=g, piel=pi, peinado=pe, ropa=ro) for g, P in D["protagonista"].items() for pi in D["pieles"] for pe in P["peinados"] for ro in P["ropas"]]


def elige(est, tipo):
    """Los personajes de una tanda; con SOLO, los de esa piel."""
    d = datos(est); solo = os.environ.get("SOLO"); qs = todos(d) if tipo == "protagonistas" else list(d[tipo])
    return qs if not solo else [q for q in qs if (q["piel"] == solo if tipo == "protagonistas" else d[tipo][q]["piel"] == d["pieles"][solo]["color"])]


def rejilla(quienes, tipo, pose, est, tmp, desfase=0.0):
    mayor = est in DOBLES; w, h, c, pie, PX = CEL3[tipo] if est in GIGANTES else (*CEL2[tipo], 6, 4) if mayor else CEL[tipo]; c = min(c, len(quienes)); filas = -(-len(quienes) // c); sc = (escena2 if mayor else escena)(est, c * w * PX, filas * h * PX, 8); cam = camara(sc, 1, (c * w / 2 - w / 2, filas * h / 2 - pie))
    cam.data.ortho_scale = max(c * w, filas * h); cam.location.x, cam.location.z = (c - 1) * w / 2, filas * h / 2 - pie
    ps = [(PersonajeM(q, pose, est), Matrix.Translation(((i % c) * w, 0, (filas - 1 - i // c) * h))) for i, q in enumerate(quienes)]
    for k in range(N):
        for p, M in ps: p.pose(M, k / N)
        guarda(sc, tmp, k)
    json.dump({"tipo": tipo, "pose": pose, "estilo": est, "n": N, "cel": [w * PX, h * PX], "col": c, "claves": [p.clave for p, _ in ps]}, open(os.path.join(tmp, "rejilla.json"), "w"))


def objetos(est, tmp):
    """La sombra se renderiza junto con las piezas, pero se queda en el suelo."""
    w, h, pie, px = DG["celdas"]["objetos"] if est in GIGANTES else (72, 60, 8, 6)
    doble = est in DOBLES
    claves = list(datos(est)["objetos"])
    c = 5
    filas = -(-len(claves) // c)
    sc = (escena2 if doble else escena)(est, c*w*px, filas*h*px, 16)
    camara(sc, max(c*w, filas*h), ((c-1)*w/2, filas*h/2-pie))
    piezas = [Objeto(n,est) for n in claves]
    for k in range(N):
        for i, p in enumerate(piezas):
            p.pose(i%c*w, (filas-1-i//c)*h, 0, k/N)
        guarda(sc,tmp,k)
    json.dump({"tipo":"objetos","pose":"","estilo":est,"n":N,"cel":[w*px,h*px],"col":c,"claves":claves}, open(os.path.join(tmp,"rejilla.json"),"w"))


def guarda(sc, tmp, k):
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.compression = 5; sc.render.filepath = os.path.join(tmp, f"{k:03d}.png"); bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)


def fondo2(n, est, tmp):
    """n = escenario-lado, por ejemplo bosque-arriba."""
    esc, lado = n.split("-"); sc = escena2(est, 1600, 800, 24, False); c = bpy.data.collections.new("Suelo"); sc.collection.children.link(c); q = bpy.data.collections.new("Decorado"); sc.collection.children.link(q); d = paisaje(esc, est, lado, q, c); soles(sc, [q, c]); encuadre2(sc); enfoque2(sc, est, d.dentro)
    for k in range(N): d.pose(k / N); guarda(sc, tmp, k)
    json.dump({"tipo": "fondos", "pose": n, "estilo": est, "n": N, "cel": [1600, 800], "col": 1, "claves": [n]}, open(os.path.join(tmp, "rejilla.json"), "w"))


def fondo(n, est, tmp):
    sc = escena(est, ANCHO * PX, ALTO * PX, 32, False); d = Decorado(n, est); encuadre(sc); enfoque(sc, est, not d.aire)
    for k in range(N): d.pose(k / N); guarda(sc, tmp, k)
    json.dump({"tipo": "fondos", "pose": n, "estilo": est, "n": N, "cel": [ANCHO * PX, ALTO * PX], "col": 1, "claves": [n]}, open(os.path.join(tmp, "rejilla.json"), "w"))


if __name__ == "__main__":
    est, tipo, cual, tmp = sys.argv[sys.argv.index("--") + 1:]; t = time.time(); os.makedirs(tmp, exist_ok=True)
    if tipo == "fondos": (fondo2 if est in PAGINAS_DOBLES else fondo)(cual, est, tmp)
    elif tipo == "objetos": objetos(est,tmp)
    elif est == "cuaderno" and tipo == "protagonistas":
        # Evitar tener 160 × 24 fotogramas RGBA en memoria a la vez al recortar.
        actores = elige(est, tipo)
        for i in range(0, len(actores), 32):
            sub = os.path.join(tmp, f"grupo-{i:03d}")
            os.makedirs(sub, exist_ok=True)
            rejilla(actores[i:i + 32], tipo, cual, est, sub)
    else: rejilla(elige(est, tipo), tipo, cual, est, tmp)
    print("HECHO", est, tipo, cual, round(time.time() - t, 1), "s")
