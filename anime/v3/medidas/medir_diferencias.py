"""Mide lo que separa al modelo de los dos dibujos: nariz y mejilla en tres cuartos, contorno de la ropa, líneas de tinta hundidas y brillo del pelo.

    blender -b --factory-startup -P medidas/medir_diferencias.py [-- --ropa construido/ropa_v3.npz]

Lee cabeza.py, la ropa y los renders frontales construidos. No escribe nada. Los valores del dibujo están medidos en píxeles de referencia/*.jpg."""
import json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(AQUI), AQUI]
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
import cabeza as K, resolver_cara as R, ropa

arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RUTA = arg[arg.index("--ropa") + 1] if "--ropa" in arg else os.path.join(AQUI, "..", "construido", "ropa_v3.npz")
CAM = json.load(open(os.path.join(AQUI, "cara.json")))["camaras"]
PUNTA = {"A": (926.9, 376), "B": (1249.6, 367)}                                     # punta de la nariz en el dibujo
MEJILLA = {"A": {320: 944, 340: 943, 360: 938, 380: 934}, "B": {340: 1220.6, 360: 1227.7, 380: 1232.5}}   # contorno de la mejilla lejana, por filas
DERECHA = {245: 531, 260: 562, 280: 573, 300: 584, 330: 592, 360: 604, 400: 615, 450: 629}                # borde del manto, a la derecha de la imagen
IZQUIERDA = {260: 347, 280: 317, 300: 307, 330: 299, 360: 295, 400: 286, 450: 273}                       # borde de la manga, a la izquierda


def fila(nombre, dibujo, modelo): print(f"DIF {nombre:34s} dibujo {dibujo:7.1f}   modelo {modelo:7.1f}   diferencia {modelo - dibujo:+6.1f} px")


o = K.craneo(); v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
q = np.stack([v[:, 0] / K.U, (K.OJO_Z - v[:, 2]) / K.U, (K.OJO_Y - v[:, 1]) / K.U], 1)
for vis, lado in (("A", 1), ("B", -1)):
    s, yaw, pit, rol, tx, ty = CAM[vis]; W = (q @ R.giro(yaw, pit, rol).T) * s + [tx, ty, 0]; f = q[:, 2] > -60
    n = W[(np.abs(q[:, 0]) < 26) & (q[:, 1] > 35) & (q[:, 1] < 75) & f]; fila(f"vista {vis}, punta de la nariz (x)", PUNTA[vis][0], n[(lado * n[:, 0]).argmax()][0])
    for y, d in MEJILLA[vis].items(): fila(f"vista {vis}, mejilla lejana, fila {y}", d, lado * (lado * W[(np.abs(W[:, 1] - y) < 2.5) & f & (lado * q[:, 0] > 40)][:, 0]).max())

D = np.load(RUTA); C = {k: [tuple(int(i) for i in c if i >= 0) for c in D[k + "_f"]] for k in ("manto", "tunica")}
P = np.concatenate([ropa.ver(D[k + "_v"].astype(float)) for k in C])
for lado, tabla, nombre in ((1, DERECHA, "manto, borde derecho"), (-1, IZQUIERDA, "manga, borde izquierdo")):
    for y, d in tabla.items(): m = np.abs(P[:, 1] - y) < 4; fila(f"{nombre}, fila {y}", d, lado * (lado * P[m][:, 0]).max())
for k, grosor in (("manto", .0042), ("tunica", .0030)):
    b = BVHTree.FromPolygons([Vector(p) for p in D[k + "_v"].astype(float)], C[k]); t = D[k + "_tinta_v"].astype(float); c = (t[::2] + t[1::2]) / 2
    h = np.array([(Vector(p) - b.find_nearest(Vector(p))[0]).dot(b.find_nearest(Vector(p))[1]) for p in c]) < grosor
    print(f"DIF tinta de {k}: {h.sum()} de {len(c)} puntos de línea quedan bajo el grosor de la tela ({grosor * 1000:.1f} mm)")

# En el render frontal al doble de resolución se excluyen el fondo transparente y el borde suavizado.
# El recorte cubre la coronilla hasta antes de la frente, en los mismos píxeles para las dos versiones.
for version in ("v2", "v3"):
    ruta = os.path.join(AQUI, "..", "construido", "hoja_" + version, "k F.png")
    if not os.path.exists(ruta):
        continue
    im = bpy.data.images.load(ruta)
    w, h = im.size
    rgba = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(rgba)
    bpy.data.images.remove(im)
    imagen = rgba.reshape(h, w, 4)[::-1]
    pelo = imagen[120:328, 244:854]
    rgb = pelo[pelo[:, :, 3] > .99, :3] * 255
    brillo = np.percentile(rgb @ (.30, .59, .11), 97)
    mejilla = np.median(imagen[636:688, 682:716, :3] * 255, axis=(0, 1))
    print(f"DIF {version} brillo del pelo P97 {brillo:.1f}, mejilla derecha RGB {mejilla.round().astype(int)}")
