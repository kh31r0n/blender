"""Compara el cuerpo entero con la imagen de referencia: dibujo | 3D | contornos del dibujo sobre el 3D. Escala: 1 píxel = 1,66 mm; el suelo está en y = 1088 y el eje, en x = 433; la cámara, a 5,8 m y a 1,55 m de alto.

    blender -b archivo.blend --factory-startup -P comparar_cuerpo.py -- salida.png [--zona x0,y0,ancho,alto] [--esc 1]
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(AQUI), AQUI]
import bpy
import numpy as np
from mathutils import Vector
MM, EJE, SUELO = .00166, 433, 1088


def camara(x0, y0, w, h, esc, dist=5.8, alto=1.55):
    """Perspectiva suave desde el frente: el plano de la figura (y = 0) conserva la escala del dibujo."""
    sc = bpy.context.scene; c = bpy.data.objects.get("cámara") or bpy.data.objects.new("cámara", bpy.data.cameras.new("c"))
    if not c.users_collection: sc.collection.objects.link(c)
    c.location = (0, -dist, alto); c.rotation_euler = (np.pi / 2, 0, 0); d = c.data; d.type = "PERSP"; m = max(w, h) * MM; d.sensor_fit = "AUTO"; d.sensor_width = 36; d.lens = 36 * dist / m; d.shift_x = ((x0 + w / 2 - EJE) * MM) / m; d.shift_y = ((SUELO - y0 - h / 2) * MM - alto) / m; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = int(w * esc), int(h * esc), 100


if __name__ == "__main__":
    import tema_anime as T, comparar_cara as CC
    A = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d: A[A.index("--" + k) + 1] if "--" + k in A else d
    x0, y0, w, h = map(int, arg("zona", "180,40,520,1100").split(",")); esc = float(arg("esc", "1")); sal = os.path.abspath(A[0]); tmp = sal + ".tmp.png"; sc = bpy.context.scene; T.render(sc, 100, 100, 16); sc.render.film_transparent = True; camara(x0, y0, w, h, esc); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(tmp); W, H = im.size; a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(H, W, 4)[::-1]; ref = CC.lee(os.path.join(AQUI, "../referencia/jesus_cuerpo.jpg"))[y0:y0 + h, x0:x0 + w]; iy = np.minimum((np.arange(H) / esc).astype(int), h - 1); ix = np.minimum((np.arange(W) / esc).astype(int), w - 1); d = ref[iy][:, ix]; r = a[..., :3] + np.array([.62, .80, .93]) * (1 - a[..., 3:])
    L = d @ np.array([.3, .59, .11]); CC.guarda(np.concatenate([d, r, np.where((L < .24)[..., None], np.array([0, .25, 1.0]), r * .75 + .25)], 1), sal); os.remove(tmp)
