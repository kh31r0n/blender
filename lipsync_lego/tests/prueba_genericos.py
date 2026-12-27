# Prueba de los adaptadores genericos con objetos sinteticos: shape keys (nombres propios y de Oculus), objetos de
# recambio, secuencia de imagenes y propiedad. Lee el valor de las curvas en varios fotogramas.
#   blender -b --factory-startup -P tests/prueba_genericos.py -- PISTA.json CARPETA_TMP
import bpy, sys, os, json
argv = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, os.path.expanduser("~/blender/lipsync_lego"))
from lipsync_lego import servicio as SV, nucleo as N, adaptadores as AD, claves as CL

datos = N.cargar(argv[0]); tmp = argv[1]; os.makedirs(tmp, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 24
pista = N.pista(datos, 24, 101)
muestras = [f for f, _ in pista][::4][:5]; esperado = {f: v for f, v in pista}
res = {}

def malla_con_claves(nombre, claves):
    bpy.ops.mesh.primitive_plane_add(); ob = bpy.context.object; ob.name = nombre
    ob.shape_key_add(name="Basis")
    for k in claves: ob.shape_key_add(name=k)
    return ob

# 1. shape keys con nombres propios y 2. con nombres de Oculus
for nombre, claves in (("caja_propia", N.VISEMAS), ("caja_oculus", ["viseme_sil", "viseme_PP", "viseme_FF", "viseme_aa", "viseme_E",
                                                                   "viseme_I", "viseme_O", "viseme_U", "viseme_DD", "viseme_SS"])):
    ob = malla_con_claves(nombre, claves)
    aid = AD.detectar(ob); inf = SV.aplicar(ob, datos, 101, 24)
    mapa = AD.crear(aid, ob).mapa(); sk = ob.data.shape_keys; ok = True
    for f in muestras:
        v = esperado[f]
        for vis, kb in mapa.items():
            val = CL.valores(sk, f'key_blocks["{kb}"].value', 0, [f])[0]
            if val != (1.0 if vis == v else 0.0): ok = False
    antes = [CL.valores(sk, f'key_blocks["{kb}"].value', 0, [100])[0] for kb in mapa.values()]
    res[nombre] = dict(adaptador=aid, mapeados=len(mapa), valores_ok=ok, antes_de_la_pista=sorted(set(antes)))

# 3. objetos de recambio (hijos boca_<visema>)
bpy.ops.object.empty_add(); padre = bpy.context.object; padre.name = "cabeza_recambio"
for v in N.VISEMAS:
    bpy.ops.mesh.primitive_cube_add(size=0.2); o = bpy.context.object; o.name = f"boca_{v}"; o.parent = padre
aid = AD.detectar(padre); SV.aplicar(padre, datos, 101, 24); ok = True
for f in muestras:
    for v in N.VISEMAS:
        o = bpy.data.objects[f"boca_{v}"]
        if CL.valores(o, "hide_render", 0, [f])[0] != (0.0 if esperado[f] == v else 1.0): ok = False
res["objetos"] = dict(adaptador=aid, valores_ok=ok)

# 4. secuencia de imagenes: 10 PNG de 4x4 en una carpeta
for i in range(1, 11):
    im = bpy.data.images.new(f"b{i}", 4, 4); im.filepath_raw = os.path.join(tmp, f"boca_{i:04d}.png"); im.file_format = 'PNG'; im.save()
bpy.ops.mesh.primitive_plane_add(); pl = bpy.context.object; pl.name = "plano_secuencia"
m = bpy.data.materials.new("boca_seq"); pl.data.materials.append(m); nt = m.node_tree
tex = nt.nodes.new('ShaderNodeTexImage'); img = bpy.data.images.load(os.path.join(tmp, "boca_0001.png")); img.source = 'SEQUENCE'; tex.image = img
aid = AD.detectar(pl); SV.aplicar(pl, datos, 101, 24)
vals = CL.valores(nt, f'nodes["{tex.name}"].image_user.frame_offset', 0, muestras)
res["imagen"] = dict(adaptador=aid, valores_ok=vals == [float(N.VISEMAS.index(esperado[f])) for f in muestras])

# 5. propiedad propia
bpy.ops.object.empty_add(); e = bpy.context.object; e.name = "control"; e["lipsync_visema"] = 0.0
aid = AD.detectar(e); SV.aplicar(e, datos, 101, 24)
vals = CL.valores(e, '["lipsync_visema"]', 0, muestras)
res["propiedad"] = dict(adaptador=aid, valores_ok=vals == [float(N.VISEMAS.index(esperado[f])) for f in muestras])

# 6. dos pistas en el mismo objeto: la segunda no borra la primera
ob = bpy.data.objects["caja_propia"]; SV.aplicar(ob, datos, 301, 24)
p2 = N.pista(datos, 24, 301); sk = ob.data.shape_keys
ok1 = all(CL.valores(sk, f'key_blocks["{esperado[f]}"].value', 0, [f])[0] == 1.0 for f in muestras)
ok2 = all(CL.valores(sk, f'key_blocks["{v}"].value', 0, [f])[0] == 1.0 for f, v in p2[::4][:5])
res["dos_pistas"] = dict(primera_intacta=ok1, segunda_ok=ok2)
# 7. quitar el tramo de la segunda deja la primera
AD.crear("shape_keys", ob).quitar(p2[0][0], p2[-1][0] + 1)
ok1b = all(CL.valores(sk, f'key_blocks["{esperado[f]}"].value', 0, [f])[0] == 1.0 for f in muestras)
res["quitar_segunda"] = dict(primera_intacta=ok1b)
print("GENERICOS " + json.dumps(res))
