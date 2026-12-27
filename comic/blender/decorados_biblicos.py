# DECORADOS BIBLICOS DE LEGO (estilo parabola) con piezas LDraw reales, para Blender 5.2 sin interfaz.
# - Terreno: mapa de alturas en placas (8 LDU) sobre una rejilla de studs (20 LDU), con llanos donde ocurre la accion y
#   caminos de tiles. Por capa y color, las celdas se agrupan en rectangulos de las medidas de placa que existen
#   (1x1 ... 8x8) y solo se ponen las placas que se ven (la cara de arriba o un lado al aire): el interior queda hueco.
# - Piezas sueltas (prefabricados): redil de piedra (ladrillos 1x2 con relieve 98283 a matajunta), olivo (tronco de
#   ladrillos redondos y copa de hojas 2423/2417), arbustos 6064b, hierba 15279, flores 3742 y rocas 42291/42284.
# - Todo se instancia con Geometry Nodes: un objeto de puntos por (pieza, color, acabado) con los atributos 'rot' y
#   'esc'; los prototipos estan ocultos en la coleccion "Prototipos".
# - Luz: cielo fisico (Sky Texture, dispersion multiple) + sol con el color y la altura del momento (LUCES).
# Prueba: blender -b --factory-startup -P decorados_biblicos.py -- --prueba --salida DIR
import bpy, math, random, os, sys, json, time
from collections import defaultdict
from mathutils import Vector, Matrix, noise

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path: sys.path.insert(0, AQUI)
import minifig as MF

R = math.radians
LDU = MF.LDU; STUD = 20 * LDU; PLACA = 8 * LDU; LADRILLO = 24 * LDU
PLACAS = {(1, 1): "3024", (1, 2): "3023b", (1, 3): "3623", (1, 4): "3710", (1, 6): "3666", (1, 8): "3460",
          (2, 2): "3022", (2, 3): "3021", (2, 4): "3020", (2, 6): "3795", (2, 8): "3034", (4, 4): "3031",
          (4, 6): "3032", (4, 8): "3035", (6, 6): "3958", (6, 8): "3036", (8, 8): "41539"}
TILES = {(1, 1): "3070b", (1, 2): "3069b", (2, 2): "3068b", (2, 4): "87079"}
COLORES = dict(hierba=330, hierba2=378, seca=28, arena=19, tierra=28, tierra2=70, roca=71, roca2=72, camino=19,
               base=330, piedra=(19, 28, 71, 19, 28, 72), hoja=(330, 378, 330), tronco=70, flor=(4, 14, 4, 191, 15))

def suave(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)

# obstaculos para la camara (rocas, copas de arbol, casas): cilindros dict(x, y, r, z0, z1) o cajas dict(x0, y0, x1, y1, z0, z1)
OBSTACULOS = []

# ------------------------------------------------------------------ instancias con Geometry Nodes
_MEDIDAS = {}
def medidas(pid):
    """(studs en X, studs en Y) de una pieza en su orientacion de biblioteca."""
    if pid not in _MEDIDAS:
        x0, y0, _, x1, y1, _ = MF.caja(MF.malla(pid)); _MEDIDAS[pid] = (round((x1 - x0) / STUD), round((y1 - y0) / STUD))
    return _MEDIDAS[pid]

def _grupo_instancias(proto):
    ng = bpy.data.node_groups.new(f"Inst {proto.name}", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = ng.nodes; L = ng.links.new
    gi = n.new('NodeGroupInput'); go = n.new('NodeGroupOutput'); iop = n.new('GeometryNodeInstanceOnPoints')
    oi = n.new('GeometryNodeObjectInfo'); oi.inputs["Object"].default_value = proto; oi.inputs["As Instance"].default_value = True
    rot = n.new('GeometryNodeInputNamedAttribute'); rot.data_type = 'FLOAT_VECTOR'; rot.inputs["Name"].default_value = "rot"
    esc = n.new('GeometryNodeInputNamedAttribute'); esc.data_type = 'FLOAT'; esc.inputs["Name"].default_value = "esc"
    e2r = n.new('FunctionNodeEulerToRotation')
    L(gi.outputs[0], iop.inputs["Points"]); L(oi.outputs["Geometry"], iop.inputs["Instance"])
    L(rot.outputs["Attribute"], e2r.inputs[0]); L(e2r.outputs[0], iop.inputs["Rotation"])
    L(esc.outputs["Attribute"], iop.inputs["Scale"]); L(iop.outputs["Instances"], go.inputs[0])
    return ng

class Instancias:
    def __init__(self, nombre="Decorado"):
        sc = bpy.context.scene
        self.col = bpy.data.collections.new(nombre); sc.collection.children.link(self.col)
        self.protos = bpy.data.collections.get("Prototipos") or bpy.data.collections.new("Prototipos")
        if self.protos.name not in sc.collection.children: sc.collection.children.link(self.protos)
        self.g = defaultdict(list)

    def poner(self, pid, color, pos, rz=0.0, rx=0.0, ry=0.0, esc=1.0, acabado="plastico"):
        self.g[(pid, int(color), acabado)].append((tuple(pos), (rx, ry, rz), esc))

    def proto(self, pid, color, acabado):
        nombre = f"P {pid} {color}" + ("" if acabado == "plastico" else f" {acabado}")
        ob = bpy.data.objects.get(nombre)
        if ob: return ob
        ob = bpy.data.objects.new(nombre, MF.malla(pid)); self.protos.objects.link(ob)
        ob.material_slots[0].link = 'OBJECT'; ob.material_slots[0].material = MF.material_color(color, acabado)
        ob.hide_render = True; ob.hide_viewport = True
        return ob

    def crear(self):
        n = 0
        for (pid, color, acabado), items in self.g.items():
            pr = self.proto(pid, color, acabado)
            me = bpy.data.meshes.new(f"pts {pid} {color}"); me.from_pydata([p for p, _, _ in items], [], [])
            a = me.attributes.new("rot", 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set("vector", [v for _, r, _ in items for v in r])
            e = me.attributes.new("esc", 'FLOAT', 'POINT'); e.data.foreach_set("value", [s for _, _, s in items])
            ob = bpy.data.objects.new(f"I {pid} {color}", me); self.col.objects.link(ob)
            ob.modifiers.new("Piezas", 'NODES').node_group = _grupo_instancias(pr)
            n += len(items)
        self.g.clear()
        return n

# ------------------------------------------------------------------ agrupar celdas en rectangulos
def rectangulos(celdas, tamanos, rnd):
    """Cubre un conjunto de celdas (i, j) con rectangulos de las medidas dadas (en las dos orientaciones)."""
    resto = set(celdas); out = []
    medidas_or = sorted({(a, b) for a, b in tamanos} | {(b, a) for a, b in tamanos}, key=lambda s: -s[0] * s[1])
    for (i, j) in sorted(celdas, key=lambda c: (c[1], c[0])):
        if (i, j) not in resto: continue
        cand = [(w, h) for w, h in medidas_or if all((i + a, j + b) in resto for a in range(w) for b in range(h))]
        area = cand[0][0] * cand[0][1]
        top = [c for c in cand if c[0] * c[1] >= area * 0.5][:4]
        w, h = rnd.choice(top) if rnd.random() < 0.35 else cand[0]
        for a in range(w):
            for b in range(h): resto.discard((i + a, j + b))
        out.append((i, j, w, h))
    return out

def poner_rect(inst, tabla, i, j, w, h, z, color, origen, acabado="plastico"):
    clave = (min(w, h), max(w, h)); pid = tabla[clave]; sx, sy = medidas(pid)
    rz = 0.0 if (sx, sy) == (w, h) else R(90)
    x = origen[0] + (i + w / 2) * STUD; y = origen[1] + (j + h / 2) * STUD
    inst.poner(pid, color, (x, y, z), rz=rz, acabado=acabado)

# ------------------------------------------------------------------ terreno
class Terreno:
    """Mapa de alturas (en placas) de ancho x fondo studs; origen = esquina (x, y) de la celda (0, 0)."""
    def __init__(self, ancho, fondo, origen, semilla=1):
        self.n, self.m = ancho, fondo; self.o = origen; self.rnd = random.Random(semilla); self.semilla = semilla
        self.H = [[0] * fondo for _ in range(ancho)]; self.tipo = [[None] * fondo for _ in range(ancho)]

    def centro(self, i, j): return (self.o[0] + (i + 0.5) * STUD, self.o[1] + (j + 0.5) * STUD)
    def celda(self, x, y): return (int((x - self.o[0]) // STUD), int((y - self.o[1]) // STUD))
    def altura(self, x, y):
        i, j = self.celda(x, y); i = min(self.n - 1, max(0, i)); j = min(self.m - 1, max(0, j)); return self.H[i][j] * PLACA

    def colinas(self, amplitud=6, fondo=40, escala=20.0, llanos=(), caminos=(), ancho_camino=1.2):
        """Lomas suaves de 'amplitud' placas delante que crecen hasta 'fondo' placas al fondo (j = m).
        llanos: [(x, y, radio, radio_borde, nivel)] en BU; caminos: [[(x, y), ...]] (polilineas)."""
        s = Vector((self.semilla * 17.3, self.semilla * 5.1, 0))
        def seg_dist(p, a, b):
            ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared))); return (p - (a + ab * t)).length
        for i in range(self.n):
            for j in range(self.m):
                x, y = self.centro(i, j); p = Vector((x, y, 0)) / (escala * STUD) + s
                h = 0.0; amp = 1.0; f = 1.0
                for _ in range(4): h += amp * noise.noise(p * f); amp *= 0.5; f *= 2.1
                h = min(1.0, max(0.0, h * 0.75 + 0.5))                 # 0..1 aprox
                sube = suave(j / self.m) ** 1.3                         # el fondo mas alto: colinas al horizonte
                H = (amplitud + (fondo - amplitud) * sube) * h
                for (lx, ly, r, rb, nivel) in llanos:
                    d = math.hypot(x - lx, y - ly); w = 1.0 - suave((d - r) / max(1e-6, rb))
                    H = H * (1 - w) + nivel * w
                cam = min((seg_dist(Vector((x, y, 0)), Vector(a + (0,)), Vector(b + (0,)))
                           for c in caminos for a, b in zip(c, c[1:])), default=99)
                if cam < ancho_camino * STUD: self.tipo[i][j] = "camino"
                self.H[i][j] = max(1 if self.tipo[i][j] == "camino" else 0, int(round(H)))
        return self

    def construir(self, inst):
        """Placas de las capas visibles (cara de arriba o lado al aire) y tiles en los caminos."""
        rnd = self.rnd; mascaras = defaultdict(set); total = 0
        tono = lambda i, j: noise.noise(Vector(self.centro(i, j) + (0,)) / (11 * STUD) + Vector((3.1, 7.7, self.semilla)))
        roca = lambda i, j, k: noise.noise(Vector(self.centro(i, j) + (k * PLACA * 3,)) / (5 * STUD) + Vector((9.3, 1.7, self.semilla)))
        for i in range(self.n):
            for j in range(self.m):
                h = self.H[i][j]
                vec = [self.H[a][b] if 0 <= a < self.n and 0 <= b < self.m else -1
                       for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1))]
                for k in range(1, h + 1):
                    if k < h and min(vec) >= k: continue                # tapada por todos los lados
                    d = h - k
                    t = tono(i, j)
                    sup = COLORES["hierba"] if t > -0.15 else (COLORES["seca"] if t > -0.45 else COLORES["arena"])
                    if t > 0.42: sup = COLORES["hierba2"]
                    if d == 0:
                        if self.tipo[i][j] == "camino": mascaras[(k, COLORES["camino"], "tile")].add((i, j)); continue
                        col = sup
                    elif d <= 2: col = sup                                  # el canto de las capas de arriba, del color de la loma
                    else:                                                   # mas abajo, tierra y, a manchas, roca
                        r = roca(i, j, k)
                        col = COLORES["roca"] if r > 0.35 else (COLORES["tierra"] if r > -0.3 else COLORES["seca"])
                    mascaras[(k, col, "placa")].add((i, j))
        for (k, col, tipo), celdas in mascaras.items():
            tabla = TILES if tipo == "tile" else PLACAS
            for (i, j, w, h) in rectangulos(celdas, list(tabla), rnd):
                poner_rect(inst, tabla, i, j, w, h, k * PLACA, col, self.o); total += 1
        # baseplates bajo todo (las celdas de altura 0 muestran sus studs)
        for bi in range(0, self.n, 32):
            for bj in range(0, self.m, 32):
                inst.poner("3811", COLORES["base"], (self.o[0] + (bi + 16) * STUD, self.o[1] + (bj + 16) * STUD, 0.0))
        return total

    def libre(self, i, j): return 0 <= i < self.n and 0 <= j < self.m and self.tipo[i][j] is None

# ------------------------------------------------------------------ prefabricados
def redil(inst, ter, x, y, ancho=12, fondo=9, hileras=2, puerta=(0, 2), semilla=4):
    """Cerco de piedra rectangular (ancho x fondo studs) con la puerta en el lado delantero (-Y): puerta=(posicion, studs)."""
    rnd = random.Random(semilla); i0, j0 = ter.celda(x - ancho * STUD / 2, y - fondo * STUD / 2)
    z0 = max(ter.H[i][j] for i in range(i0, i0 + ancho) for j in range(j0, j0 + fondo)) * PLACA
    perimetro = {(i, j) for i in range(i0, i0 + ancho) for j in range(j0, j0 + fondo)
                 if i in (i0, i0 + ancho - 1) or j in (j0, j0 + fondo - 1)}
    pc = i0 + ancho // 2 + puerta[0] - puerta[1] // 2
    hueco = {(pc + d, j0) for d in range(puerta[1])}
    for (i, j) in {(i, j) for i in range(i0 + 1, i0 + ancho - 1) for j in range(j0 + 1, j0 + fondo - 1)} | perimetro:
        ter.tipo[i][j] = "redil"
    for c in range(hileras):
        celdas = perimetro - hueco
        if c == hileras - 1:                                       # la ultima hilera, irregular
            celdas = {p for p in celdas if rnd.random() > 0.12}
        r2 = random.Random(semilla * 31 + c)
        # matajunta: en hileras alternas se empieza por una esquina distinta
        orden = sorted(celdas, key=lambda p: ((p[1], p[0]) if c % 2 == 0 else (-p[1], -p[0])))
        resto = set(celdas)
        for (i, j) in orden:
            if (i, j) not in resto: continue
            for (w, h) in ((2, 1), (1, 2)) if r2.random() < 0.85 else ():
                if all((i + a, j + b) in resto for a in range(w) for b in range(h)):
                    for a in range(w):
                        for b in range(h): resto.discard((i + a, j + b))
                    cx = ter.o[0] + (i + w / 2) * STUD; cy = ter.o[1] + (j + h / 2) * STUD
                    sx, sy = medidas("98283")
                    inst.poner("98283", r2.choice(COLORES["piedra"]), (cx, cy, z0 + (c + 1) * LADRILLO),
                               rz=0.0 if (sx, sy) == (w, h) else R(90)); break
            else:
                resto.discard((i, j)); cx, cy = ter.centro(i, j)
                inst.poner("3005", r2.choice(COLORES["piedra"]), (cx, cy, z0 + (c + 1) * LADRILLO))
    return dict(x=x, y=y, z=z0, puerta_y=ter.o[1] + j0 * STUD, puerta_x=ter.o[0] + (pc + puerta[1] / 2) * STUD)

def olivo(inst, ter, x, y, alto=4, semilla=0):
    rnd = random.Random(semilla); i, j = ter.celda(x, y); cx, cy = ter.centro(i, j); z = ter.H[i][j] * PLACA
    for k in range(alto):                                          # tronco algo torcido
        inst.poner("3062b", COLORES["tronco"], (cx + rnd.uniform(-0.04, 0.04), cy + rnd.uniform(-0.04, 0.04), z + (k + 1) * LADRILLO),
                   rz=rnd.uniform(0, 6.28))
    top = z + alto * LADRILLO
    OBSTACULOS.append(dict(x=cx, y=cy, r=2.0, z0=top, z1=top + 1.8)); OBSTACULOS.append(dict(x=cx, y=cy, r=0.4, z0=z, z1=top))
    # copa: hojas 4x3 en abanico alrededor del tronco (punta algo levantada) y dos 6x5 encima, en capas de una placa
    n = 7; a0 = rnd.uniform(0, 360)
    for k in range(n):
        inst.poner("2423", rnd.choice(COLORES["hoja"]), (cx, cy, top + (8 + 8 * (k % 3)) * LDU),
                   rz=R(a0 + k * 360 / n + rnd.uniform(-12, 12)), rx=R(-rnd.uniform(6, 16)))
    for k in range(2):
        inst.poner("2417", rnd.choice(COLORES["hoja"]), (cx, cy, top + (32 + 8 * k) * LDU),
                   rz=R(a0 + 90 * k + rnd.uniform(-20, 20)), rx=R(-rnd.uniform(0, 6)))
    for (a, b) in ((i, j),): ter.tipo[a][b] = "arbol"

def roca(inst, ter, x, y, grande=True, semilla=0):
    rnd = random.Random(semilla); z = ter.altura(x, y); rz = rnd.uniform(0, 6.28); c = rnd.choice((71, 71, 72))
    OBSTACULOS.append(dict(x=x, y=y, r=1.6 if grande else 0.8, z0=z, z1=z + (3.0 if grande else 1.9)))
    if grande:
        inst.poner("42291", c, (x, y, z + 8 * LDU), rz=rz); inst.poner("42284", c, (x, y, z + 72 * LDU), rz=rz)
    else:
        inst.poner("10178", c, (x, y, z + 0.0), rz=rz)

def vegetacion(inst, ter, densidad=0.06, semilla=0, evitar=()):
    rnd = random.Random(semilla); n = 0
    for i in range(ter.n):
        for j in range(ter.m):
            if not ter.libre(i, j) or rnd.random() > densidad: continue
            x, y = ter.centro(i, j)
            if any(math.hypot(x - ex, y - ey) < er for ex, ey, er in evitar): continue
            z = ter.H[i][j] * PLACA; q = rnd.random()
            rz = rnd.uniform(0, 6.28)
            if q < 0.40: inst.poner("32607", rnd.choice((330, 2, 288, 330)), (x, y, z + 8 * LDU), rz=rz)     # mata de hierba
            elif q < 0.52 and j > ter.m * 0.35: inst.poner("6255", rnd.choice((330, 288)), (x, y, z + 16 * LDU), rz=rz)            # planta baja
            elif q < 0.57: inst.poner("24866", rnd.choice(COLORES["flor"]), (x, y, z + 8 * LDU), rz=rz)       # flor plana
            elif q < 0.68: inst.poner("4727", rnd.choice((330, 288)), (x, y, z + 24 * LDU), rz=rz)                          # hojas 2x2
            elif q < 0.72 and j > ter.m * 0.35: inst.poner("6064b", rnd.choice((330, 288)), (x, y, z), rz=rz)  # arbusto, lejos
            elif q < 0.76: roca(inst, ter, x, y, grande=False, semilla=rnd.randint(0, 999))
            else: continue
            n += 1
    return n

# ------------------------------------------------------------------ luz
LUCES = {   # momento: elevacion del sol (grados), color del sol, fuerza del sol, fuerza del cielo, aerosoles (bruma calida)
    "manana": (9, (1.0, 0.70, 0.56), 4.8, 0.26, 3.5), "dia": (55, (1.0, 0.97, 0.92), 4.5, 0.45, 1.0),
    "dorada": (12, (1.0, 0.68, 0.42), 4.5, 0.22, 4.0), "atardecer": (2.5, (1.0, 0.42, 0.18), 6.0, 0.20, 7.0),
    "noche": (-8, (0.55, 0.68, 1.0), 0.0, 0.03, 1.0),
}

def luz(sc, momento="dorada", azimut=-35.0):
    elev, col, fuerza, cielo, bruma = LUCES[momento]
    w = bpy.data.worlds.new(f"Cielo {momento}"); sc.world = w
    nt = w.node_tree; nt.nodes.clear()
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = R(max(elev, 0.5)); sky.sun_rotation = R(azimut + 180); sky.sun_disc = False; sky.aerosol_density = bruma
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs["Strength"].default_value = cielo
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    if momento == "noche":
        bg.inputs[0].default_value = (0.02, 0.03, 0.07, 1); nt.links.remove(bg.inputs[0].links[0])
        ld = bpy.data.lights.new("Luna", 'SUN'); ld.energy = 0.35; ld.color = col; ld.angle = R(1.0)
        ob = bpy.data.objects.new("Luna", ld); sc.collection.objects.link(ob); ob.rotation_euler = (R(50), 0, R(azimut))
        return ob
    ld = bpy.data.lights.new("Sol", 'SUN'); ld.energy = fuerza; ld.color = col; ld.angle = R(1.2)
    ob = bpy.data.objects.new("Sol", ld); sc.collection.objects.link(ob)
    ob.rotation_euler = (R(90 - elev), 0, R(azimut))
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    return ob

def relleno(sc, cam, objetivo, energia=500.0, tam=8.0, lado=-1, color=(1.0, 0.93, 0.85)):
    """Luz de relleno suave por plano: un area grande al lado de la camara (lado -1 = izquierda), invisible a camara."""
    c = Vector(cam.location); o = Vector(objetivo); d = (o - c).normalized(); der = d.cross(Vector((0, 0, 1))).normalized()
    pos = c + der * (lado * 4.0) + Vector((0, 0, 3.0)) - d * 2.0
    ld = bpy.data.lights.new(f"Relleno {cam.name}", 'AREA'); ld.energy = energia; ld.size = tam; ld.color = color
    ob = bpy.data.objects.new(ld.name, ld); sc.collection.objects.link(ob); ob.location = pos
    ob.rotation_euler = (o - pos).to_track_quat('-Z', 'Y').to_euler(); ob.visible_camera = False
    return ob

def encuadre(sc, ter, nombre, objetivo, azimut, distancia, alto, lente, foco=None, fstop=None):
    """Camara a 'distancia' del objetivo (azimut como en minifig.camara), a 'alto' BU sobre el terreno, mirandolo."""
    a = R(azimut); o = Vector(objetivo)
    x, y = o.x + distancia * math.sin(a), o.y - distancia * math.cos(a)
    cd = bpy.data.cameras.new(nombre); cd.lens = lente; cd.clip_start = 0.05; cd.clip_end = 400
    ob = bpy.data.objects.new(nombre, cd); sc.collection.objects.link(ob)
    ob.location = (x, y, ter.altura(x, y) + alto)
    ob.rotation_euler = (o - ob.location).to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = (ob.location - Vector(foco or objetivo)).length
    return ob

def render_final(sc, muestras=128, umbral=0.025, vertical=True, pct=100):
    import gp_base as GB
    sc.render.engine = 'CYCLES'; disp = GB.gpu_cycles(sc)
    sc.cycles.samples = muestras; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = umbral
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = (1080, 1920) if vertical else (1920, 1080)
    sc.render.resolution_percentage = pct; sc.render.use_persistent_data = True
    return disp

# ------------------------------------------------------------------ piezas sueltas apoyadas en el suelo
_ZMIN = {}
def apoyar(inst, pid, color, x, y, z, rz=0.0, acabado="plastico"):
    """Pone una pieza con lo mas bajo de su malla en z (para las que no tienen el origen en la cara de arriba)."""
    if pid not in _ZMIN: _ZMIN[pid] = MF.caja(MF.malla(pid))[2]
    inst.poner(pid, color, (x, y, z - _ZMIN[pid]), rz=rz, acabado=acabado)

# ------------------------------------------------------------------ aldea: casas de adobe, mesa y palmera
ADOBE = (19, 19, 19, 19, 28, 19, 28, 15, 19)
def casa(inst, ter, x, y, ancho=8, fondo=6, hileras=6, puerta="frente", ventana=True, semilla=0):
    """Casa de adobe de ancho x fondo studs centrada en (x, y): muros de ladrillos 1x2 a matajunta, puerta de 2 studs y
    5 ladrillos (cabe una minifigura) en el lado 'frente' (-Y), 'atras', 'izquierda' o 'derecha', ventana en un lado y
    azotea de placas con pretil. Devuelve el centro de la puerta (x, y) y su z."""
    rnd = random.Random(semilla); i0, j0 = ter.celda(x - ancho * STUD / 2, y - fondo * STUD / 2)
    z0 = max(ter.H[i][j] for i in range(i0, i0 + ancho) for j in range(j0, j0 + fondo)) * PLACA
    per = {(i, j) for i in range(i0, i0 + ancho) for j in range(j0, j0 + fondo)
           if i in (i0, i0 + ancho - 1) or j in (j0, j0 + fondo - 1)}
    ic, jc = i0 + ancho // 2 - 1, j0 + fondo // 2 - 1
    hueco = {"frente": {(ic, j0), (ic + 1, j0)}, "atras": {(ic, j0 + fondo - 1), (ic + 1, j0 + fondo - 1)},
             "izquierda": {(i0, jc), (i0, jc + 1)}, "derecha": {(i0 + ancho - 1, jc), (i0 + ancho - 1, jc + 1)}}[puerta]
    lado_v = "derecha" if puerta != "derecha" else "izquierda"
    vent = {"derecha": {(i0 + ancho - 1, jc)}, "izquierda": {(i0, jc)}}[lado_v] if ventana else set()
    for i in range(i0, i0 + ancho):
        for j in range(j0, j0 + fondo): ter.tipo[i][j] = "casa"
    for c in range(hileras):
        celdas = per - (hueco if c < 5 else set()) - (vent if c in (2, 3) else set())
        r2 = random.Random(semilla * 37 + c); resto = set(celdas)
        for (i, j) in sorted(celdas, key=lambda p: ((p[1], p[0]) if c % 2 == 0 else (-p[1], -p[0]))):
            if (i, j) not in resto: continue
            for (w, h) in ((2, 1), (1, 2)):
                if all((i + a, j + b) in resto for a in range(w) for b in range(h)):
                    for a in range(w):
                        for b in range(h): resto.discard((i + a, j + b))
                    inst.poner("3004", r2.choice(ADOBE), (ter.o[0] + (i + w / 2) * STUD, ter.o[1] + (j + h / 2) * STUD,
                                                          z0 + (c + 1) * LADRILLO), rz=0.0 if w == 2 else R(90)); break
            else:
                resto.discard((i, j)); cx, cy = ter.centro(i, j)
                inst.poner("3005", r2.choice(ADOBE), (cx, cy, z0 + (c + 1) * LADRILLO))
    zt = z0 + hileras * LADRILLO + PLACA                     # azotea: placas sobre el muro y pretil de una placa
    OBSTACULOS.append(dict(x0=ter.o[0] + i0 * STUD, y0=ter.o[1] + j0 * STUD, x1=ter.o[0] + (i0 + ancho) * STUD,
                           y1=ter.o[1] + (j0 + fondo) * STUD, z0=z0, z1=zt + PLACA))
    techo = {(i, j) for i in range(i0, i0 + ancho) for j in range(j0, j0 + fondo)}
    for (i, j, w, h) in rectangulos(techo, list(PLACAS), rnd): poner_rect(inst, PLACAS, i, j, w, h, zt, 28, ter.o)
    for (i, j, w, h) in rectangulos(per, [(1, 1), (1, 2), (1, 3), (1, 4)], rnd): poner_rect(inst, PLACAS, i, j, w, h, zt + PLACA, 19, ter.o)
    (a, b), = [sorted(hueco)[0]]
    px, py = ter.o[0] + (a + (1 if puerta in ("frente", "atras") else 0.5)) * STUD, ter.o[1] + (b + (0.5 if puerta in ("frente", "atras") else 1)) * STUD
    fuera = {"frente": (0, -1.2), "atras": (0, 1.2), "izquierda": (-1.2, 0), "derecha": (1.2, 0)}[puerta]
    return (px + fuera[0], py + fuera[1]), z0

def mesa(inst, ter, x, y, largo=8, comida=True, semilla=0, libre_oeste=0):
    """Mesa larga (placa 2 x largo de marron rojizo sobre patas de dos ladrillos redondos) con panes, copas y tazas.
    'libre_oeste': studs sin comida en la cabecera oeste (la del sitio 'maestro': nada delante de la camara subjetiva)."""
    rnd = random.Random(semilla); i, j = ter.celda(x - largo * STUD / 2, y - STUD); z0 = ter.altura(x, y)
    for a in (0, largo - 1):
        for b in (0, 1):
            cx, cy = ter.centro(i + a, j + b)
            for k in range(2): inst.poner("3062b", 70, (cx, cy, z0 + (k + 1) * LADRILLO))
    zt = z0 + 2 * LADRILLO + PLACA
    pid = {8: "3034", 6: "3795", 4: "3020"}.get(largo, "3034")
    inst.poner(pid, 70, (ter.o[0] + (i + largo / 2) * STUD, ter.o[1] + (j + 1) * STUD, zt))
    if comida:
        for a in range(largo):
            q = rnd.random(); cx, cy = ter.centro(i + a, j + rnd.choice((0, 1)))
            if a < libre_oeste: continue
            if q < 0.35: apoyar(inst, "25386", 28, cx, cy, zt, rnd.uniform(0, 6.28))
            elif q < 0.6: apoyar(inst, "2343", rnd.choice((82, 70)), cx, cy, zt)
            elif q < 0.8: apoyar(inst, "3899", rnd.choice((15, 19)), cx, cy, zt, rnd.uniform(0, 6.28))
    return z0

def palmera(inst, ter, x, y, semilla=0):
    rnd = random.Random(semilla); i, j = ter.celda(x, y); cx, cy = ter.centro(i, j)
    apoyar(inst, "2518c01", 288, cx, cy, ter.H[i][j] * PLACA, rnd.uniform(0, 6.28)); ter.tipo[i][j] = "arbol"   # hojas = color principal

def matorral(inst, ter, x, y, semilla=0):
    rnd = random.Random(semilla); z = ter.altura(x, y); OBSTACULOS.append(dict(x=x, y=y, r=1.2, z0=z, z1=z + 4.0))
    apoyar(inst, "6064b", rnd.choice((330, 28, 330)), x, y, z, rnd.uniform(0, 6.28))

# ------------------------------------------------------------------ escenarios del estilo parabola (con sus sitios)
# Cada escenario se construye en su sitio del mundo (ORIGENES: lejos unos de otros) y devuelve los sitios del guion
# (comic_parametros.ESCENARIOS_PARABOLA) en BU: {sitio: dict(x, y, z, vista)}; 'vista' es el azimut de camara que deja el
# mejor fondo (las colinas, las casas) detras del sitio. 'sol' es el azimut del sol del escenario.
ORIGENES = {"campo": (0.0, 0.0), "pedregal": (300.0, 0.0), "aldea": (600.0, 0.0)}
PIEZAS_ESCENARIOS = sorted(set(PLACAS.values()) | set(TILES.values()) | {"3811", "98283", "3005", "3004", "3062b", "2417", "2423",
                       "6064b", "32607", "6255", "24866", "4727", "42291", "42284", "10178", "25386", "2343", "3899", "2518c01"})

def _sitios(ter, d, vistas):
    return {k: dict(x=x, y=y, z=ter.altura(x, y), vista=vistas.get(k, 0.0)) for k, (x, y) in d.items()}

def escenario_campo(o=(0.0, 0.0), semilla=7):
    """Colinas con el redil (como la prueba A5): la camara mira hacia +Y (colinas al fondo)."""
    ox, oy = o; inst = Instancias("Decorado campo")
    OBSTACULOS.clear()
    ter = Terreno(96, 80, (ox - 38.4, oy - 12.0), semilla=semilla)
    ter.colinas(amplitud=5, fondo=48, escala=24, llanos=[(ox, oy + 6.0, 8.0, 6.0, 1.0), (ox - 2.0, oy + 13.0, 6.0, 4.0, 1.0),
                                                       (ox + 9.0, oy + 22.0, 3.0, 4.0, 6.0)],
                caminos=[[(ox - 12.0, oy - 12.0), (ox - 5.0, oy - 3.0), (ox - 2.5, oy + 3.0), (ox - 1.6, oy + 9.0)],
                         [(ox - 1.6, oy + 9.0), (ox + 4.0, oy + 14.0), (ox + 9.0, oy + 22.0), (ox + 14.0, oy + 34.0)]])
    rd = redil(inst, ter, ox - 2.0, oy + 13.0, ancho=12, fondo=9)
    for k, (x, y) in enumerate([(7.5, 12.0), (-12.0, 18.0), (12.0, 24.0), (-7.0, 30.0)]): olivo(inst, ter, ox + x, oy + y, alto=3 + k % 2, semilla=k)
    for k, (x, y) in enumerate([(7.0, 5.0), (-9.5, 3.0), (6.0, 17.5)]): roca(inst, ter, ox + x, oy + y, semilla=k)
    vegetacion(inst, ter, densidad=0.09, semilla=3, evitar=[(ox + 0.6, oy + 4.6, 2.0), (ox - 2.0, oy + 7.5, 2.5)])
    ter.construir(inst); inst.crear()
    sit = _sitios(ter, {"puerta_redil": (rd["puerta_x"] + 1.7, rd["puerta_y"] - 1.0), "dentro_redil": (rd["x"], rd["y"] + 0.6),
                        "prado": (ox + 3.5, oy + 6.0), "camino": (ox - 4.5, oy - 1.0), "olivo": (ox + 6.0, oy + 10.6),
                        "colina": (ox + 9.0, oy + 22.0), "lejos": (ox + 13.0, oy + 33.0)},
                  {"colina": -25.0, "lejos": -15.0, "olivo": 20.0})
    sit["dentro_redil"]["caja"] = (rd["x"] - 4.0, rd["y"] - 2.8, rd["x"] + 4.0, rd["y"] + 2.8)
    sit["puerta_redil"]["paso"] = (rd["puerta_x"], rd["puerta_y"])      # por donde entran las ovejas (al lado del pastor)
    return dict(nombre="campo", coleccion=inst.col, terreno=ter, sitios=sit, sol=-65.0, obstaculos=list(OBSTACULOS))

def escenario_pedregal(o=(300.0, 0.0), semilla=11):
    """Ladera seca y rocosa: terreno abrupto, muchas rocas, matorral y una grieta entre dos rocas grandes."""
    ox, oy = o; inst = Instancias("Decorado pedregal")
    OBSTACULOS.clear()
    ter = Terreno(96, 80, (ox - 38.4, oy - 12.0), semilla=semilla)
    ter.colinas(amplitud=14, fondo=60, escala=14, llanos=[(ox, oy + 4.0, 4.5, 5.0, 3.0), (ox + 1.5, oy + 11.0, 3.0, 4.0, 4.0)],
                caminos=[[(ox - 10.0, oy - 12.0), (ox - 3.0, oy - 2.0), (ox + 0.5, oy + 4.0), (ox + 1.5, oy + 9.0)]], ancho_camino=1.0)
    viejo = dict(COLORES); COLORES.update(hierba=28, hierba2=330, seca=19, arena=28, camino=28)
    rnd = random.Random(semilla)
    gx, gy = ox + 1.5, oy + 11.0                               # la grieta: dos rocas grandes con un hueco entre ellas
    ter.tipo[ter.celda(gx, gy)[0]][ter.celda(gx, gy)[1]] = "grieta"
    for dx in (-1.9, 1.9): roca(inst, ter, gx + dx, gy + 0.4, semilla=int(dx * 10) + 50)
    for k in range(26):
        x, y = ox + rnd.uniform(-30, 30), oy + rnd.uniform(-6, 40)
        if math.hypot(x - ox, y - oy - 4) < 4 or math.hypot(x - gx, y - gy) < 3.5: continue
        roca(inst, ter, x, y, grande=rnd.random() < 0.55, semilla=k)
    for k in range(30):
        x, y = ox + rnd.uniform(-30, 30), oy + rnd.uniform(-4, 40)
        if math.hypot(x - ox, y - oy - 4) < 3.5 or math.hypot(x - gx, y - gy) < 3: continue
        matorral(inst, ter, x, y, semilla=k)
    vegetacion(inst, ter, densidad=0.03, semilla=5, evitar=[(ox, oy + 4.0, 3.0), (gx, gy, 2.5)])
    ter.construir(inst); COLORES.clear(); COLORES.update(viejo); inst.crear()
    sit = _sitios(ter, {"sendero": (ox - 2.0, oy + 1.0), "rocas": (ox + 0.2, oy + 6.0), "grieta": (gx, gy - 0.6),
                        "alto": (ox + 10.0, oy + 26.0), "barranco": (ox - 9.0, oy + 9.0)}, {"alto": -20.0, "barranco": 25.0})
    return dict(nombre="pedregal", coleccion=inst.col, terreno=ter, sitios=sit, sol=-50.0, obstaculos=list(OBSTACULOS))

def escenario_aldea(o=(600.0, 0.0), semilla=21):
    """Plazuela de tierra rodeada de casas de adobe, con palmeras y la mesa larga; el sitio 'maestro' (vacio) esta en la
    cabecera de la mesa y mira a lo largo de ella a los 'oyentes', pasado el otro extremo; el 'comensal' come a la mesa,
    cerca y a su derecha (el plano subjetivo ve en primer termino a quien come con el y al fondo a los que murmuran:
    «Este a los pecadores recibe, y con ellos come», Lc 15:2). Lomas suaves detras."""
    ox, oy = o; inst = Instancias("Decorado aldea")
    OBSTACULOS.clear()
    ter = Terreno(96, 80, (ox - 38.4, oy - 12.0), semilla=semilla)
    ter.colinas(amplitud=3, fondo=36, escala=26, llanos=[(ox, oy + 9.0, 20.0, 6.0, 1.0)],
                caminos=[[(ox - 3.0, oy - 12.0), (ox - 1.0, oy + 2.0)]], ancho_camino=1.4)
    for i in range(ter.n):                                     # la plaza: tierra pisada (tiles)
        for j in range(ter.m):
            x, y = ter.centro(i, j)
            if math.hypot(x - ox, (y - oy - 8.0) * 1.2) < 9.5: ter.tipo[i][j] = "camino"
    puertas = {}
    for k, (x, y, an, fo, p) in enumerate([(-11.0, 17.0, 8, 6, "frente"), (-1.0, 19.5, 10, 6, "frente"), (10.0, 16.5, 8, 7, "frente"),
                                           (-15.0, 6.0, 6, 8, "derecha"), (14.5, 5.0, 6, 8, "izquierda")]):
        puertas[k], _ = casa(inst, ter, ox + x, oy + y, an, fo, hileras=6 + (k == 1), puerta=p, semilla=k)
    z_mesa = mesa(inst, ter, ox + 5.0, oy + 9.0, largo=8, semilla=3, libre_oeste=4)
    for k, (x, y) in enumerate([(-19.0, 13.0), (18.0, 13.0), (-6.0, 26.0), (22.0, 24.0)]): palmera(inst, ter, ox + x, oy + y, semilla=k)
    for k, (x, y) in enumerate([(-9.0, 2.0), (9.5, 1.0)]): olivo(inst, ter, ox + x, oy + y, alto=3, semilla=k + 10)
    vegetacion(inst, ter, densidad=0.05, semilla=9, evitar=[(ox, oy + 8.0, 10.0)])
    ter.construir(inst); inst.crear()
    sit = _sitios(ter, {"plaza": (ox - 1.0, oy + 9.0), "mesa": (ox + 5.0, oy + 7.2), "puerta_casa": puertas[1],
                        "calle": (ox - 1.5, oy - 4.0), "oyentes": (ox + 9.6, oy + 11.6), "maestro": (ox - 1.4, oy + 9.0),
                        "comensal": (ox + 3.2, oy + 7.6)},
                  {"mesa": 15.0, "oyentes": -60.0, "comensal": -70.0})
    for k in ("oyentes", "comensal"): sit[k]["foco"] = (sit["maestro"]["x"], sit["maestro"]["y"])
    return dict(nombre="aldea", coleccion=inst.col, terreno=ter, sitios=sit, sol=-60.0, obstaculos=list(OBSTACULOS))

ESCENARIOS = {"campo": escenario_campo, "pedregal": escenario_pedregal, "aldea": escenario_aldea}

# ------------------------------------------------------------------ luz animable (un mundo y un sol para todas las escenas)
LUNA = (0.62, 0.74, 1.0)
class Luz:
    """Cielo fisico + fondo de noche mezclados y un sol, con claves CONSTANT por escena (poner(momento, azimut, f))."""
    def __init__(self, sc):
        w = bpy.data.worlds.new("Cielo parabola"); sc.world = w; nt = w.node_tree; nt.nodes.clear()
        self.sky = nt.nodes.new('ShaderNodeTexSky'); self.sky.name = "Cielo"; self.sky.sky_type = 'MULTIPLE_SCATTERING'
        self.sky.sun_disc = False
        self.bg = nt.nodes.new('ShaderNodeBackground'); self.bg.name = "Fondo cielo"
        self.noche = nt.nodes.new('ShaderNodeBackground'); self.noche.name = "Fondo noche"
        self.noche.inputs[0].default_value = (0.022, 0.034, 0.075, 1); self.noche.inputs[1].default_value = 1.0
        self.mix = nt.nodes.new('ShaderNodeMixShader'); self.mix.name = "Noche"
        out = nt.nodes.new('ShaderNodeOutputWorld')
        nt.links.new(self.sky.outputs[0], self.bg.inputs[0]); nt.links.new(self.bg.outputs[0], self.mix.inputs[1])
        nt.links.new(self.noche.outputs[0], self.mix.inputs[2]); nt.links.new(self.mix.outputs[0], out.inputs[0])
        ld = bpy.data.lights.new("Sol", 'SUN'); ld.angle = R(1.2)
        self.sol = bpy.data.objects.new("Sol", ld); sc.collection.objects.link(self.sol); self.w = w
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'

    def valores(self, momento, azimut):
        elev, col, fuerza, cielo, bruma = LUCES[momento]
        if momento == "noche":
            return dict(elev=R(40), rot=R(azimut + 180), bruma=1.0, cielo=0.0, mezcla=1.0, energia=2.0, color=LUNA,
                        rx=R(50), rz=R(azimut))
        return dict(elev=R(max(elev, 0.5)), rot=R(azimut + 180), bruma=bruma, cielo=cielo, mezcla=0.0, energia=fuerza, color=col,
                    rx=R(90 - elev), rz=R(azimut))

    def poner(self, cl, f, momento, azimut):
        v = self.valores(momento, azimut); nt = self.w.node_tree
        cl.put(nt, 'nodes["Cielo"].sun_elevation', 0, f, v["elev"]); cl.put(nt, 'nodes["Cielo"].sun_rotation', 0, f, v["rot"])
        cl.put(nt, 'nodes["Cielo"].aerosol_density', 0, f, v["bruma"])
        cl.put(nt, 'nodes["Fondo cielo"].inputs[1].default_value', 0, f, v["cielo"])
        cl.put(nt, 'nodes["Noche"].inputs[0].default_value', 0, f, v["mezcla"])
        cl.put(self.sol.data, "energy", 0, f, v["energia"])
        for i in range(3): cl.put(self.sol.data, "color", i, f, v["color"][i])
        cl.put(self.sol, "rotation_euler", 0, f, v["rx"]); cl.put(self.sol, "rotation_euler", 2, f, v["rz"])


# ------------------------------------------------------------------ prueba (fase A5): el redil en las colinas
def prueba(salida, momento="dorada"):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    os.makedirs(salida, exist_ok=True); inf = {}; t = time.time()
    piezas = list(PLACAS.values()) + list(TILES.values()) + ["3811", "98283", "3005", "3062b", "2417", "2423", "6064b",
                                                               "32607", "6255", "24866", "4727", "42291", "42284", "10178", MF.CORDERO, "1570"]
    MF.asegurar_piezas(piezas)
    ter = Terreno(96, 80, (-38.4, -12.0), semilla=7)
    ter.colinas(amplitud=5, fondo=48, escala=24, llanos=[(0, 6.0, 8.0, 6.0, 1.0), (-2.0, 13.0, 6.0, 4.0, 1.0)],
                caminos=[[(-12.0, -12.0), (-5.0, -3.0), (-2.5, 3.0), (-1.6, 9.0)]])
    inst = Instancias()
    rd = redil(inst, ter, -2.0, 13.0, ancho=12, fondo=9)
    for k, (x, y) in enumerate([(7.5, 12.0), (-12.0, 18.0), (10.0, 24.0)]): olivo(inst, ter, x, y, alto=3 + k % 2, semilla=k)
    for k, (x, y) in enumerate([(7.0, 5.0), (-9.5, 3.0), (6.0, 17.5)]): roca(inst, ter, x, y, semilla=k)
    inf["vegetacion"] = vegetacion(inst, ter, densidad=0.09, semilla=3, evitar=[(0.6, 4.6, 2.0)])
    inf["placas"] = ter.construir(inst)
    inf["instancias"] = inst.crear()
    # el pastor delante del redil y las ovejas, unas dentro y otras pastando fuera
    P = (0.6, 4.6)
    rig = MF.crear_minifig("pastor", MF.PASTOR); rig.location = (P[0], P[1], ter.altura(*P)); rig.rotation_euler.z = R(-15)
    bv, mv = MF.agarre_vertical("R"); MF.posar(rig, brazo_R=bv, mano_R=mv, brazo_L=-35, cabeza_y=20)
    MF.poner_cara(MF.cara_de(rig), "neutral", 0)
    rnd = random.Random(5)
    sitios = [(rd["x"] + rnd.uniform(-3.5, 3.5), rd["y"] + rnd.uniform(-2.0, 2.4)) for _ in range(5)] + \
             [(-4.0, 6.5), (3.2, 8.0), (-1.0, 7.6), (4.6, 5.6)]
    for k, (x, y) in enumerate(sitios):
        o = MF.crear_oveja(f"oveja_{k}", lana=k % 4 != 0); o.location = (x, y, ter.altura(x, y)); o.rotation_euler.z = rnd.uniform(0, 6.28)
    inf["construccion_s"] = round(time.time() - t, 1)
    luz(sc, momento, azimut=-65)
    inf["dispositivo"] = render_final(sc, muestras=128)
    z0 = ter.altura(*P)
    cam = encuadre(sc, ter, "Cam_general", (-0.6, 9.0, z0 + 1.6), -12, 21.0, 4.2, 35, foco=(P[0], P[1], z0 + 3.0), fstop=0.25)
    rel = relleno(sc, cam, (P[0], P[1], z0 + 2.5), energia=900, tam=10)
    inf["general_s"] = MF.render(sc, cam, os.path.join(salida, f"decorado_{momento}_general.png"))
    rel.hide_render = True
    cam2 = encuadre(sc, ter, "Cam_medio", (P[0], P[1], z0 + 2.7), 8, 11.0, 2.9, 85, foco=(P[0], P[1] - 0.4, z0 + 3.3), fstop=0.1)
    relleno(sc, cam2, (P[0], P[1], z0 + 3.0), energia=700, tam=5, lado=1)
    inf["medio_s"] = MF.render(sc, cam2, os.path.join(salida, f"decorado_{momento}_medio.png"))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(salida, "decorado.blend"))
    return inf

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--prueba" in argv:
        salida = argv[argv.index("--salida") + 1] if "--salida" in argv else os.path.join(MF.LEGO, "pruebas")
        momento = argv[argv.index("--momento") + 1] if "--momento" in argv else "dorada"
        t = time.time(); inf = prueba(salida, momento); inf["_segundos"] = round(time.time() - t, 1)
        print("INFORME " + json.dumps(inf, ensure_ascii=False))
