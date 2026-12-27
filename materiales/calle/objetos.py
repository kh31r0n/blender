"""Biblioteca de objetos de la calle (plantas, tejas y arquitectura) para el Asset Browser.

    blender -b --factory-startup -P objetos.py -- --salida ../Objetos_calle.blend --dir DIR_MINIATURAS
"""
import os, sys, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
from arquitectura import *
import plantas as pl

A = sys.argv[sys.argv.index("--") + 1:]
def arg(k, d=None): return A[A.index("--" + k) + 1] if "--" + k in A else d
def cat(n): return str(uuid.uuid5(uuid.NAMESPACE_URL, "objetos-calle/" + n))


def junta(nombre, hacer):
    """Une lo que cree hacer(Fachada) en un objeto que mira hacia -Y, con los biseles aplicados."""
    antes = set(bpy.data.objects); hacer(Fachada((0, 0))); obs = [o for o in bpy.data.objects if o not in antes]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); mall = [bpy.data.meshes.new_from_object(o.evaluated_get(dg)) for o in obs]
    for o, m in zip(obs, mall): o.modifiers.clear(); o.data = m; m.transform(o.matrix_world); o.matrix_world = Matrix(); m.transform(Matrix.Rotation(R(-90), 4, "Z"))
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs): bpy.ops.object.join()
    obs[0].name = obs[0].data.name = nombre; return obs[0]


def cierra(T, sc):
    """Retrata cada asset, los reparte en fila y guarda el archivo."""
    # retratos
    s = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); s.data.energy = 3.75; s.data.angle = .008; s.rotation_euler = Vector((-.55, .55, -.75)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(s); w = bpy.data.worlds.new("Sin luz ambiente"); w.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.world = w
    c = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); c.data.type = "ORTHO"; c.data.clip_end = 500; sc.collection.objects.link(c); sc.camera = c; sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 24; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 384; D = os.path.abspath(arg("dir")); os.makedirs(D, exist_ok=True)
    M = Matrix.Rotation(R(-24), 4, "Z") @ Matrix.Rotation(R(76), 4, "X")
    for o in T:
        for p in T: p.hide_render = p is not o
        bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); pts = [e.matrix_world @ Vector(b) for b in e.bound_box]
        if o.name.startswith("Tejado"): pts = [o.matrix_world @ Vector((x, y, z)) for x in (0, 4.2) for y in (0, 2.6) for z in (0, .2)]
        if o.name.endswith("caen"): pts = [o.matrix_world @ Vector((x, y, z)) for x in (-1.1, 1.1) for y in (-1.1, 1.1) for z in (-1.1, 1.1)]   # sus instancias no cuentan en la caja
        L = [M.inverted() @ p for p in pts]; lo, hi = [min(q[i] for q in L) for i in range(3)], [max(q[i] for q in L) for i in range(3)]; c.data.ortho_scale = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.06; c.matrix_world = M @ Matrix.Translation(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + 60)); sc.render.filepath = os.path.join(D, o.name + ".png"); bpy.ops.render.render(write_still=True)
        with bpy.context.temp_override(id=o): bpy.ops.ed.lib_id_load_custom_preview(filepath=sc.render.filepath)
    for o in T: o.hide_render = False
    x = 0
    for o in T: an = max(o.dimensions.x, 1); o.location.x = x + an / 2 if not o.name.startswith("Tejado") else x; x += max(an, 4.4 if o.name.startswith("Tejado") else 0) + .6
    for o in (s, c): bpy.data.objects.remove(o)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("salida")), compress=True); print("OBJETOS", len(T), "sin miniatura:", [o.name for o in T if not (o.preview and o.preview.image_size[0])])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene; T = []; ab = pl.arbusto
    def mas(o, c, d): o.name = o.data.name = o.name.split(".")[0]; o.asset_mark(); o.asset_data.description = d; o.asset_data.catalog_id = cat(c); o.asset_data.author = "Calle colorida"; T.append(o); return o
    P_ = "Plantas"; mas(pl.areca(alto=1.30, r=4, frondas=22, tiesto=(.30, .55)).hecho(), P_, "Palmera areca en maceta, 1,9 m"); mas(ab("Arbusto de hoja ancha", .74, .42, 22, 10, .30, .155, "lanza", "Hoja arbusto", ("jarra", .245, .56), 2, .9, .22).hecho(), P_, "Arbusto de hoja ancha en tinaja")
    mas(ab("Mata clara", .46, .42, 34, 11, .22, .058, "lanza", "Hoja arbusto", ("cono", .22, .48), 3, 1.0, .15).hecho(), P_, "Mata de hoja fina en maceta"); mas(ab("Arbolito de maceta", 1.06, .55, 11, 10, .20, .125, "oval", "Hoja arbolito", ("cono", .24, .52), 5, .7, .28, 5).hecho(), P_, "Arbolito de tallos leñosos en maceta")
    mas(ab("Arbusto redondo", .70, .46, 24, 10, .23, .135, "oval", "Hoja arbolito", ("cono", .22, .48), 7, .8, .15).hecho(), P_, "Arbusto redondo en maceta"); mas(ab("Planta de hoja grande", 1.42, .46, 11, 11, .44, .246, "oval", "Hoja grande", ("cono", .235, .42), 7, .8, .26, 0, "Terracota en sombra", .011).hecho(), P_, "Planta alta de hoja grande")
    m = pl.Malla("Enredadera colgante"); pl.mata(m, [(0, 0, 0, .28), (.25, 0, -.05, .22), (-.25, .02, -.04, .22)], 90, 3, .13, .105); [pl.enredadera(m, [(x, 0, .05), (x + .02, -.12, -.1), (x + .05, -.14, -.1 - l * .5), (x, -.13, -.1 - l)], i, .055, .15, .115, frente=Vector((.2, -1, .2))) for i, (x, l) in enumerate(((-.36, .5), (-.18, .95), (.0, .6), (.15, 1.15), (.32, .75)))]; mas(m.hecho(), P_, "Mata con tiras que cuelgan; el origen va en el borde del balcón")
    m = pl.Malla("Rama con hojas"); pl.rama(m, [(-1.1, 0, .2), (-.4, 0, .3), (.4, 0, .15), (1.1, 0, -.15)], .03, 11, .24, .13, .098, "Hoja rama", 40, Vector((0, -1, 0)), "oval", 7, .55, .05, .7); mas(m.hecho(), P_, "Rama para primer plano")
    mas(pl.cocotero("Cocotero", 8.5, 3.0, 19, 2).hecho(), P_, "Cocotero de 11 m"); mas(pl.arbol(hojas=520).hecho(), P_, "Árbol de copa redonda, 6 m")
    for t, n in (("jarra", "Tinaja de barro"), ("cono", "Maceta de barro")): m = pl.Malla(n); pl.tierra_y_tiesto(m, t, .25, .52); mas(m.hecho(), P_, n + " vacía")
    pe = R(32); o = tejado("Tejado de tejas árabes", Matrix.Rotation(pe, 4, "X"), 4.0, 2.4, "Teja", (.25, .40), tabla=False); mas(o, "Tejas", "Tejado de tejas sueltas. En el modificador: Ancho, Faldón, Paso, Desorden y cortes para limatesas")
    for k, n in (("cobija", "Teja cobija"), ("canal", "Teja canal")): s = bpy.data.objects["Teja " + k]; q = bpy.data.objects.new(n + " suelta", s.data); sc.collection.objects.link(q); q.asset_mark(); q.asset_data.catalog_id = cat("Tejas"); q.asset_data.description = "Una teja suelta"; T.append(q)
    q = "Arquitectura"; mas(junta("Portal de medio punto", lambda f: portal(f, -.83, .83, .32, 2.60, 3.41, -1.19, 1.25, 3.62)), q, "Portal con puerta de cuarterones y abanico; mira hacia -Y"); mas(junta("Balcón de forja", lambda f: balcon(f, -1.6, 1.6, .92, 0, .26)), q, "Balcón con baranda de volutas; origen en el muro, bajo la losa")
    mas(junta("Ventana con reja", lambda f: ventana(f, -.55, .55, 0, 1.74, .17, .21)), q, "Ventana con marco de cal y reja; el hueco del muro es de 1,10 × 1,74 m"); mas(junta("Ventana con persiana", lambda f: ventana(f, -.45, .45, 0, 1.5, .1, .2, "persiana")), q, "Ventana con persiana de madera"); mas(junta("Farol de pared", lambda f: farol(f, 0, 0, .42, .85)), q, "Farol de forja con brazo; origen en el muro")
    cierra(T, sc)


if __name__ == "__main__": main()
