"""Cuerpo de adulto con esqueleto para el tema anime: malla CC0 de Blender Studio sin la cabeza, huesos con dedos y pesos.

Mundo en metros. La figura mira hacia -Y; su izquierda es +X. La cabeza la hace cabeza.py y la ropa, ropa.py.
"""
import math, os
import bpy, bmesh
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(AQUI, "descargas/human_base_meshes/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend")
R = math.radians
CUELLO = ((0, -.045, 1.425), (0, -.55, 1))   # plano que corta el cuello bajo la mandíbula: el borde queda dentro de la cabeza


def malla():
    with bpy.data.libraries.load(BASE) as (a, b): b.objects = ["GEO-body_male_realistic"]
    o = b.objects[0]; bpy.context.scene.collection.objects.link(o); o.name = o.data.name = "Cuerpo"; o.asset_clear(); o.modifiers.clear(); o.parent = None; o.matrix_world = Matrix()
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=CUELLO[0], plane_no=CUELLO[1], clear_outer=True)
    # fuera los trozos sueltos (interior de la boca) y se tapa el corte
    vistos = set(); islas = []
    for v in bm.verts:
        if v in vistos: continue
        pila, isla = [v], []; vistos.add(v)
        while pila:
            q = pila.pop(); isla.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in vistos: vistos.add(w); pila.append(w)
        islas.append(isla)
    islas.sort(key=len, reverse=True)
    for i in islas[1:]: bmesh.ops.delete(bm, geom=i, context="VERTS")
    # el cuello sigue unos centímetros hacia arriba, dentro de la cabeza, para que no quede hueco bajo la barba
    for dy, dz, k in ((.004, .022, .97), (.006, .026, .90)):
        q = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary])["geom"]; vs = [v for v in q if isinstance(v, bmesh.types.BMVert)]; ce = sum((v.co for v in vs), Vector()) / len(vs)
        for v in vs: v.co = ce + (v.co - ce) * k + Vector((0, dy, dz))
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    for a in [a.name for a in o.data.attributes if a.name.startswith(".sculpt")]: o.data.attributes.remove(o.data.attributes[a])
    return o


def dedos(o):
    """Eje de cada dedo de la mano izquierda: anillos de aristas desde la punta hasta la palma."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    muneca = Vector((.385, -.045, .845)); mano = [v for v in bm.verts if v.co.x > .30 and v.co.z < .90]; d = {v: (v.co - muneca).length for v in mano}
    puntas = [v for v in mano if d[v] > .09 and sum(d.get(w, 0) > d[v] for w in {w for f in v.link_faces for w in f.verts}) <= 2]; ejes = []
    for p in puntas:
        ani, vis, cen = [p], {p}, [p.co.copy()]
        for _ in range(40):
            sig = {e.other_vert(v) for v in ani for e in v.link_edges} - vis
            if not sig: break
            c = sum((v.co for v in sig), Vector()) / len(sig); r = max((v.co - c).length for v in sig)
            if r > .0165: break
            cen.append(c); vis |= sig; ani = list(sig)
        if len(cen) > 5: ejes.append(cen)
    bm.free(); unicos = []   # varias puntas del mismo dedo: se queda el eje más largo
    for c in sorted(ejes, key=len, reverse=True):
        if all((c[0] - q[0]).length > .016 for q in unicos): unicos.append(c)
    return unicos


def centro(o, p, eje, grosor=.012, radio=.11):
    e = Vector(eje).normalized(); p = Vector(p); q = [v.co for v in o.data.vertices if abs((v.co - p).dot(e)) < grosor and (v.co - p).length < radio]
    a = [min(v[i] for v in q) for i in range(3)]; b = [max(v[i] for v in q) for i in range(3)]; return (Vector(a) + Vector(b)) / 2


def por_largo(c, f):
    """Punto a la fracción f de una polilínea."""
    L = [(b - a).length for a, b in zip(c, c[1:])]; t = f * sum(L)
    for (a, b), l in zip(zip(c, c[1:]), L):
        if t <= l: return a.lerp(b, t / l)
        t -= l
    return c[-1].copy()


NOMBRES = ("menique", "anular", "corazon", "indice", "pulgar")


def esqueleto(o):
    ej = dedos(o); ej.sort(key=lambda c: c[0].y, reverse=True)   # del meñique (atrás) al pulgar (delante)
    assert len(ej) == 5, len(ej)
    J = {"hombro": Vector((.168, .005, 1.345)), "codo": centro(o, (.28, .0, 1.08), (.35, -.05, -1), .015, .08), "muneca": centro(o, (.375, -.05, .865), (.35, -.2, -1), .012, .06), "cadera": Vector((.088, -.005, .835)), "rodilla": centro(o, (.115, 0, .44), (0, 0, 1), .015, .12), "tobillo": centro(o, (.16, .03, .085), (0, 0, 1), .012, .09)}
    pie = [v.co for v in o.data.vertices if v.co.x > 0 and v.co.z < .06]; pu = min(p.y for p in pie); J["bola"] = Vector((sum(p.x for p in pie if p.y < pu + .07) / max(1, sum(1 for p in pie if p.y < pu + .07)), pu + .065, .018)); J["punta"] = Vector((J["bola"].x + .012, pu, .012))
    ar = bpy.data.armatures.new("Esqueleto"); r = bpy.data.objects.new("Esqueleto", ar); bpy.context.scene.collection.objects.link(r); bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT"); E = ar.edit_bones
    def h(n, a, b, padre=None, une=False, roll=None, deforma=True):
        e = E.new(n); e.head, e.tail = a, b; e.use_deform = deforma
        if padre: e.parent = E[padre]; e.use_connect = une
        if roll is not None: e.align_roll(Vector(roll))
        return e
    ad = (0, -1, 0); h("raiz", (0, 0, 0), (0, .25, 0), deforma=False); h("pelvis", (0, .01, .86), (0, .005, .98), "raiz", roll=ad); h("columna", (0, .005, .98), (0, .02, 1.14), "pelvis", True, ad); h("pecho", (0, .02, 1.14), (0, .03, 1.375), "columna", True, ad); h("cuello", (0, .03, 1.375), (0, .008, 1.468), "pecho", True, ad); h("cabeza", (0, .008, 1.468), (0, .008, 1.72), "cuello", True, ad)
    for L, s in (("L", 1), ("R", -1)):
        m = lambda p: Vector((p[0] * s, p[1], p[2])); q = lambda n: f"{n}.{L}"
        h(q("clavicula"), m((.025, -.03, 1.365)), m((.155, .005, 1.375)), "pecho", roll=(0, 0, 1)); h(q("brazo"), m(J["hombro"]), m(J["codo"]), q("clavicula"), roll=ad); h(q("antebrazo"), m(J["codo"]), m(J["muneca"]), q("brazo"), True, ad)
        cor = m(por_largo(ej[2], 1)); h(q("mano"), m(J["muneca"]), m(J["muneca"]).lerp(cor, .75), q("antebrazo"), True); nor = None
        a, b = m(ej[3][-1]) - m(J["muneca"]), m(ej[0][-1]) - m(J["muneca"]); nor = a.cross(b).normalized() * (1 if s > 0 else -1)   # hacia el dorso: el eje Z de la mano y de los dedos
        E[q("mano")].align_roll(nor)
        for n, c in zip(NOMBRES, ej):
            c = [m(p) for p in c]; c = c[::-1]   # de la palma a la punta
            if n == "pulgar": base = c[0].lerp(m(J["muneca"]), .45); pts = [base, por_largo(c, .10), por_largo(c, .55), c[-1]]
            else: base = c[0].lerp(m(J["muneca"]), .16); pts = [base, por_largo(c, .36), por_largo(c, .68), c[-1]]
            pa = q("mano")
            for i in range(3): e = h(q(f"{n}{i + 1}"), pts[i], pts[i + 1], pa, i > 0); e.align_roll(nor if n != "pulgar" else (nor + (m(ej[0][-1]) - pts[0]).normalized()).normalized()); pa = e.name
        h(q("muslo"), m(J["cadera"]), m(J["rodilla"]), "pelvis", roll=ad); h(q("pierna"), m(J["rodilla"]), m(J["tobillo"]), q("muslo"), True, ad); h(q("pie"), m(J["tobillo"]), m(J["bola"]), q("pierna"), True, (0, 0, 1)); h(q("dedos"), m(J["bola"]), m(J["punta"]), q("pie"), True, (0, 0, 1))
        # controles de cinemática inversa
        for c, b in (("ctrl mano", "mano"), ("ctrl pie", "pie")): e = h(q(c), (0, 0, 0), (0, 0, .1), "raiz", deforma=False); e.matrix = E[q(b)].matrix.copy(); e.length = .12   # misma orientación que el hueso al que manda
        h(q("ctrl codo"), m(J["codo"]) + Vector((0, .45, 0)), m(J["codo"]) + Vector((0, .52, 0)), "raiz", deforma=False)
        h(q("ctrl rodilla"), m(J["rodilla"]) + Vector((0, -.50, 0)), m(J["rodilla"]) + Vector((0, -.57, 0)), "raiz", deforma=False)
    bpy.ops.object.mode_set(mode="OBJECT"); return r


def pesos(o, r):
    E = r.data.bones; fuera = [b.name for b in E if b.use_deform and b.name == "cabeza"]
    for n in fuera: E[n].use_deform = False
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); r.select_set(True); bpy.context.view_layer.objects.active = r; bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    for n in fuera: E[n].use_deform = True
    sin = [v.index for v in o.data.vertices if not v.groups]; assert not sin, len(sin); return len(o.vertex_groups)


def cinematica(r):
    """IK de brazos y piernas con un interruptor por miembro: propiedades «ik_…» del hueso raiz (0 = huesos libres, 1 = controles)."""
    for L in "LR":
        for n, hueso, ctrl, polo, pie, ang in (("brazo", "antebrazo", "ctrl mano", "ctrl codo", "mano", 0), ("pierna", "pierna", "ctrl pie", "ctrl rodilla", "pie", 0)):
            k = f"ik_{n}_{L}"; b = r.pose.bones["raiz"]; b[k] = 0.0; b.id_properties_ui(k).update(min=0, max=1, description=f"1: {n} {L} sigue a su control")
            def driver(c):
                d = c.driver_add("influence").driver; v = d.variables.new(); v.name = "v"; v.targets[0].id = r; v.targets[0].data_path = f'pose.bones["raiz"]["{k}"]'; d.expression = "v"
            pb = r.pose.bones[f"{hueso}.{L}"]; c = pb.constraints.new("IK"); c.name = "IK"; c.target = r; c.subtarget = f"{ctrl}.{L}"; c.pole_target = r; c.pole_subtarget = f"{polo}.{L}"; c.chain_count = 2; driver(c)
            c = r.pose.bones[f"{pie}.{L}"].constraints.new("COPY_ROTATION"); c.name = "Sigue al control"; c.target = r; c.subtarget = f"{ctrl}.{L}"; driver(c)


def ajustar_polos(r):
    """Ángulo de polo de cada IK, medido: con él la articulación apunta justo a su control."""
    vl = bpy.context.view_layer; lim = lambda a: (a + math.pi) % (2 * math.pi) - math.pi
    for L in "LR":
        for n, a, b, p in (("brazo", "brazo", "antebrazo", "ctrl codo"), ("pierna", "muslo", "pierna", "ctrl rodilla")):
            k = f"ik_{n}_{L}"; ra = r.pose.bones["raiz"]; ra[k] = 1.0; c = r.pose.bones[f"{b}.{L}"].constraints["IK"]; pb = r.pose.bones
            def desvio(an):
                c.pole_angle = lim(an); r.update_tag(); vl.update(); A, C, B = pb[f"{a}.{L}"].head, pb[f"{a}.{L}"].tail, pb[f"{b}.{L}"].tail; e = (B - A).normalized(); u, v = C - A, pb[f"{p}.{L}"].head - A; u -= e * u.dot(e); v -= e * v.dot(e); return math.atan2(e.dot(u.cross(v)), u.dot(v))
            d = desvio(0); m = min((d, -d), key=lambda x: abs(desvio(x))); print("POLO", k, round(math.degrees(m)), "error", round(math.degrees(desvio(m)), 2)); ra[k] = 0.0
    r.update_tag(); vl.update()


HOMBROS = .022   # lo que entra cada hombro (m), para la anchura de la imagen de cuerpo entero


def estrechar(o, r):
    """Mete los hombros y los brazos, malla y huesos a la vez: los brazos se trasladan enteros y el tronco se ajusta entre el cuello y la axila."""
    s = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (v - a) / (b - a))))
    for v in o.data.vertices:
        x, z = abs(v.co.x), v.co.z; brazo = s(x - .19 - (1.2 - z) * .2, -.015, .015) * (z > .60); v.co.x -= math.copysign(HOMBROS, v.co.x) * max(brazo, s(z, 1.10, 1.28) * s(x, .05, .14))
    bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT")
    antes = {e.name: (e.head.copy(), e.tail.copy()) for e in r.data.edit_bones}   # con los de antes: los huesos unidos se arrastran entre sí
    for e in r.data.edit_bones:
        n, _, L = e.name.partition("."); d = Vector((-HOMBROS if L == "L" else HOMBROS, 0, 0)); a, b = antes[e.name]
        if n == "clavicula": e.tail = b + d
        elif n in ("brazo", "antebrazo", "mano", "ctrl mano", "ctrl codo") or n[-1:].isdigit(): e.head, e.tail = a + d, b + d
    bpy.ops.object.mode_set(mode="OBJECT")


def construir():
    o = malla(); r = esqueleto(o); n = pesos(o, r); estrechar(o, r); cinematica(r); ajustar_polos(r); print("CUERPO", len(o.data.vertices), "vértices,", n, "grupos,", len(r.data.bones), "huesos"); return o, r
