"""Pone la cabeza 3D con las cámaras de las tres vistas del dibujo y la compara: dibujo | 3D | contornos del dibujo sobre el 3D.

    blender -b --factory-startup -P comparar_cara.py -- salida.png [F,A,B] [--blend archivo.blend]
"""
import json, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(AQUI), AQUI]
import bpy
import numpy as np
from mathutils import Matrix, Vector
VISTAS = {"F": (3, 0, 533, 604), "A": (543, 0, 510, 604), "B": (1082, 0, 531, 604)}   # recorte de cada vista en el dibujo


def camara(v, esc=2):
    import cabeza as K, resolver_cara as R
    s, yaw, pit, rol, tx, ty = json.load(open(os.path.join(AQUI, "cara.json")))["camaras"][v]; x0, y0, w, h = VISTAS[v]; M = R.giro(yaw, pit, rol); W = lambda q: Vector((q[0], -q[2], -q[1])); c = M.T @ np.array([(x0 + w / 2 - tx) / s, (y0 + h / 2 - ty) / s, 0]); ex, ey, ez = W(M[0]), -W(M[1]), W(M[2])
    p = Vector(K.mundo(c)) + ez * 2; sc = bpy.context.scene; ca = bpy.data.objects.get("cámara") or bpy.data.objects.new("cámara", bpy.data.cameras.new("c"))
    if not ca.users_collection: sc.collection.objects.link(ca)
    ca.data.type = "ORTHO"; ca.data.ortho_scale = max(w, h) / s * K.U; ca.matrix_world = Matrix((ex, ey, ez)).transposed().to_4x4(); ca.matrix_world.translation = p; sc.camera = ca; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w * esc, h * esc, 100


def acompana():
    """Con el personaje entero, mueve la cámara lo mismo que la pose ha movido la cabeza: las cámaras están resueltas para la cabeza en reposo."""
    r = next((o for o in bpy.data.objects if o.type == "ARMATURE" and "cabeza" in o.pose.bones), None)
    if r: bpy.context.view_layer.update(); b = r.pose.bones["cabeza"]; ca = bpy.context.scene.camera; ca.matrix_world = b.matrix @ b.bone.matrix_local.inverted() @ ca.matrix_world


def lee(p, esc=1): im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3]
def guarda(a, p): h, w = a.shape[:2]; im = bpy.data.images.new("s", w, h); q = np.ones((h, w, 4), np.float32); q[..., :3] = a; im.pixels.foreach_set(q[::-1].ravel()); im.filepath_raw = p; im.file_format = "PNG"; im.save()


def comparar(sal, vistas="FAB", esc=2, muestras=16):
    import tema_anime as T
    sc = bpy.context.scene; T.render(sc, 100, 100, muestras); sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.render.film_transparent = True; ref = lee(os.path.join(AQUI, "../referencia/jesus_cara_tres_vistas.jpg")); tmp = sal + ".tmp.png"; fil = []
    for v in vistas:
        camara(v, esc); acompana(); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(tmp); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4)[::-1]; x0, y0, rw, rh = VISTAS[v]; d = np.repeat(np.repeat(ref[y0:y0 + rh, x0:x0 + rw], esc, 0), esc, 1); f = np.array([.80, .87, .93]); r = a[..., :3] + f * (1 - a[..., 3:])
        L = d @ np.array([.3, .59, .11]); tin = (L < .27)[..., None]; fil.append(np.concatenate([d, r, np.where(tin, np.array([0, .25, 1.0]), r * .75 + .25)], 1))
    an = max(f.shape[1] for f in fil); guarda(np.concatenate([np.pad(f, ((0, 6), (0, an - f.shape[1]), (0, 0)), constant_values=1) for f in fil], 0), sal); os.remove(tmp)


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; t = time.time()
    if "--blend" in A: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(A[A.index("--blend") + 1]))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True); import cabeza, tema_anime as T; cabeza.construir(); T.sol((-.62, -.66, .52)); print("malla", round(time.time() - t, 1), "s")
    comparar(os.path.abspath(A[0]), (A[1] if len(A) > 1 and not A[1].startswith("--") else "F,A,B").split(",")); print("LISTO", round(time.time() - t, 1), "s")
