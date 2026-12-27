# ANIMACION DE MINIFIGURAS Y ANIMALES (estilo parabola): port de b_animacion.Personaje.simular al rig de minifig.py.
# - Todo "en dos": las poses se calculan y se fijan solo en fotogramas impares, con interpolacion CONSTANT (aspecto de
#   brickfilm y, de paso, el render puede hacer solo los impares y duplicarlos sin perder nada).
# - Canales de una minifigura (grados; ver minifig.py): brazo_R/L (X: -90 = al frente), mano_R/L (giro de muneca),
#   pierna_R/L (X: negativo = adelante), cabeza_y/x, torso_y/x, inclinar (cuerpo hacia delante), alto (BU, el cuerpo
#   sube/baja), x, y, yaw (el objeto rig: posicion en el suelo y orientacion; yaw 0 = mirando a -Y).
# - Paso: la fase avanza con la distancia recorrida (zancada de dos pasos = 4 L sin A, L = 28 LDU de pierna) y el cuerpo
#   baja L (1 - cos a) para que los pies no se hundan ni floten. Cara: indices del material (minifig.poner_cara).
# Uso como modulo: import animar_minifig as AM; cl = AM.Claves(); fig = AM.Minifig(rig); ...; cl.escribir()
# Prueba: blender -b --factory-startup -P animar_minifig.py -- --prueba --salida DIR
import bpy, os, sys, math, json, time, random
from collections import defaultdict
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path: sys.path.insert(0, AQUI)
import gp_base as GB
import minifig as MF

R = math.radians
LDU = MF.LDU
PIERNA_LDU = 28.0                                  # del eje de la cadera a la planta del pie

def suave(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def campana(u): return math.sin(math.pi * min(1.0, max(0.0, u)))
def impar(f): return f if f % 2 == 1 else f + 1

class Claves:
    """Claves {(ID, ruta, indice): {fotograma: valor}}, escritas al final en bloque con interpolacion CONSTANT."""
    def __init__(self): self.c = defaultdict(dict)
    def put(self, id_, ruta, idx, f, v): self.c[(id_, ruta, idx)][int(f)] = float(v)
    def escribir(self):
        n = 0
        for (id_, ruta, idx), d in self.c.items():
            claves = [(f, v, "CONSTANT") for f, v in GB.simplificar(sorted(d.items()))]
            GB.curva(id_, ruta, idx, claves); n += len(claves)
        return n

CANAL = {"brazo_R": ("brazo.R", 0), "brazo_L": ("brazo.L", 0), "mano_R": ("mano.R", 1), "mano_L": ("mano.L", 1),
         "pierna_R": ("pierna.R", 0), "pierna_L": ("pierna.L", 0), "cabeza_y": ("cabeza", 1), "cabeza_x": ("cabeza", 0),
         "torso_y": ("torso", 1), "torso_x": ("torso", 0), "inclinar": ("cuerpo", 0)}

class Minifig:
    def __init__(self, rig, cl, base=None):
        self.rig = rig; self.cl = cl; self.cara = MF.cara_de(rig)
        self.base = dict(base or {})               # pose de fondo (p. ej. el brazo que sostiene el cayado)
        self.x, self.y = rig.location.x, rig.location.y; self.yaw = math.degrees(rig.rotation_euler.z)
        self.recorrido = 0.0

    def poner(self, f, canales):
        c = dict(self.base); c.update(canales)
        for k, (hueso, i) in CANAL.items():
            self.cl.put(self.rig, f'pose.bones["{hueso}"].rotation_euler', i, f, R(c.get(k, 0.0)))
        self.cl.put(self.rig, 'pose.bones["cuerpo"].location', 1, f, c.get("alto", 0.0))
        self.cl.put(self.rig, "location", 0, f, c.get("x", self.x)); self.cl.put(self.rig, "location", 1, f, c.get("y", self.y))
        self.cl.put(self.rig, "rotation_euler", 2, f, R(c.get("yaw", self.yaw)))

    def cara_en(self, f, emocion="neutral", apertura=0, parpadeo=False, mirada=None, mirada_y=None):
        nt = self.cara.node_tree; N = nt.nodes
        r = MF.rasgos_cara(emocion, apertura, parpadeo, mirada=mirada, mirada_y=mirada_y)
        for nombre in ("idx_cejas", "idx_ceja_der", "idx_ojos", "idx_ojo_der", "idx_bocas", "idx_extra", "mirada", "mirada_y"):
            if nombre in N:
                self.cl.put(nt, f'nodes["{nombre}"].outputs[0].default_value', 0, f, r[nombre])

    @staticmethod
    def paso(recorrido, amp=30.0, brazos=0.8):
        """Pose del ciclo de paso a una distancia recorrida (BU)."""
        zancada = 4 * PIERNA_LDU * LDU * math.sin(R(amp))          # dos pasos
        s = math.sin(2 * math.pi * recorrido / zancada); a = amp * s
        return {"pierna_R": -a, "pierna_L": a, "brazo_R": a * brazos, "brazo_L": -a * brazos,
                "alto": -PIERNA_LDU * LDU * (1 - math.cos(R(a)))}

    def caminar(self, f0, f1, destino, velocidad=None, amp=30.0, extra=None):
        """Camina en linea recta hasta destino (x, y) entre f0 y f1 (fotogramas a 24 fps), girando hacia alli."""
        x0, y0 = self.x, self.y; dx, dy = destino[0] - x0, destino[1] - y0; d = math.hypot(dx, dy)
        self.yaw = math.degrees(math.atan2(dx, -dy))                # yaw 0 = mirando a -Y
        for f in range(impar(f0), f1 + 1, 2):
            u = (f - f0) / max(1, f1 - f0); x, y = x0 + dx * u, y0 + dy * u
            pose = self.paso(self.recorrido + d * u, amp); pose.update(x=x, y=y)
            if extra: pose.update(extra(f, pose))
            self.poner(f, pose)
        self.recorrido += d; self.x, self.y = destino

class Animal:
    """Animal rigido (cordero/oveja): anda a saltitos con cabeceo y pasta inclinando el cuerpo sobre las patas delanteras."""
    def __init__(self, ob, cl, semilla=0):
        self.ob = ob; self.cl = cl; self.rnd = random.Random(semilla)
        self.x, self.y = ob.location.x, ob.location.y; self.yaw = math.degrees(ob.rotation_euler.z)
        self.fase = self.rnd.uniform(0, 6.28)

    def poner(self, f, x, y, z=0.0, cabeceo=0.0, yaw=None):
        self.cl.put(self.ob, "location", 0, f, x); self.cl.put(self.ob, "location", 1, f, y); self.cl.put(self.ob, "location", 2, f, z)
        self.cl.put(self.ob, "rotation_euler", 0, f, R(cabeceo)); self.cl.put(self.ob, "rotation_euler", 2, f, R(self.yaw if yaw is None else yaw))

    def andar(self, f0, f1, destino, salto=0.10, paso=0.55):
        x0, y0 = self.x, self.y; dx, dy = destino[0] - x0, destino[1] - y0; d = math.hypot(dx, dy)
        self.yaw = math.degrees(math.atan2(dx, -dy))
        for f in range(impar(f0), f1 + 1, 2):
            u = (f - f0) / max(1, f1 - f0); ph = 2 * math.pi * d * u / paso + self.fase
            self.poner(f, x0 + dx * u, y0 + dy * u, salto * abs(math.sin(ph)), 4 * math.cos(ph))
        self.x, self.y = destino

    def pastar(self, f0, f1):
        for f in range(impar(f0), f1 + 1, 2):
            t = (f - f0) / 24.0; k = 0.5 + 0.5 * math.sin(2 * math.pi * t / 2.6 + self.fase)
            self.poner(f, self.x, self.y, 0.0, -14 * suave(k))

# ------------------------------------------------------------------ cargar un cordero (Lc 15:5)
CENTRO_CORDERO = Vector((0, -5.35, 21.35)) * LDU       # centro de la caja del cordero 1569 en su espacio local

def colgar(ob, rig, hueso, Mw):
    """Emparenta ob a la cola del hueso dejando su matriz de mundo Mw (en la pose de reposo del rig)."""
    b = rig.data.bones[hueso]; cola = rig.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = hueso
    ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = cola.inverted() @ Mw

def cargar_cordero(rig, cordero, modo="hombros"):
    """modo 'hombros': de pie sobre el hombro derecho, apoyado en el brazo y girado 35 grados hacia fuera, con el brazo
    derecho arriba sujetandolo (atravesado detras del cuello no se lee: la cabeza de la minifigura lo tapa; probado el
    2026-12-11); 'brazos': en brazos delante del pecho. Devuelve la pose de brazos a usar."""
    Rr = rig.matrix_world.to_3x3()
    if modo == "hombros":
        Rl = Matrix.Rotation(R(-35), 3, 'Z')
        centro = Vector((-0.74, 0.10, 3.78))                   # las patas sobre el brazo levantado, pegado a la cabeza
        pose = dict(brazo_R=-150, mano_R=-30, brazo_L=-20, cabeza_y=12)
    else:
        Rl = Matrix.Rotation(R(90), 3, 'Z')
        centro = Vector((0.15, -0.95, 2.25))
        pose = dict(brazo_R=-28, brazo_L=-28, mano_R=-65, mano_L=65, cabeza_y=0)
    R3 = Rr @ Rl; Mw = R3.to_4x4(); Mw.translation = rig.matrix_world @ centro - R3 @ CENTRO_CORDERO
    colgar(cordero, rig, "torso", Mw)
    return pose

# ------------------------------------------------------------------ prueba (fase A4)
def _render_secuencia(sc, carpeta, f0, f1):
    """Solo los fotogramas impares (render en dos)."""
    os.makedirs(carpeta, exist_ok=True); t = time.time(); n = 0
    for f in range(impar(f0), f1 + 1, 2):
        sc.frame_set(f); sc.render.filepath = os.path.join(carpeta, f"f{f:04d}.png")
        bpy.ops.render.render(write_still=True); n += 1
    return dict(renders=n, s_por_render=round((time.time() - t) / max(1, n), 2))

def prueba(salida):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.fps = 24
    os.makedirs(salida, exist_ok=True); inf = {}
    cl = Claves()
    # --- 1. ciclo de paso: el pastor cruza de izquierda a derecha y una oveja le sigue
    rig = MF.crear_minifig("pastor", MF.PASTOR)
    bv, mv = MF.agarre_vertical("R")
    rig.location = (-6.5, 0, 0)
    pastor = Minifig(rig, cl, base=dict(brazo_R=bv, mano_R=mv))
    oveja = MF.crear_oveja("oveja", lana=True); oveja.location = (-9.5, 0.6, 0)
    ov = Animal(oveja, cl, 1)
    cordero = MF.crear_oveja("cordero", lana=False); cordero.location = (-11.0, -0.4, 0)
    co = Animal(cordero, cl, 2)
    F1 = 96
    def cayado(f, pose):          # el brazo del cayado acompana el paso un poco
        return {"brazo_R": bv + 0.25 * pose["brazo_R"], "brazo_L": pose["brazo_L"] - 6, "cabeza_y": 0.0}
    pastor.caminar(1, F1, (6.5, 0), extra=cayado)
    ov.andar(1, F1, (3.5, 0.6)); co.andar(1, F1, (2.4, -0.4), salto=0.14, paso=0.42)
    for f in range(1, F1 + 1, 2):
        pastor.cara_en(f, "alegre", 0, parpadeo=(f % 48) in (31, 33))
    cl.escribir()
    inf["dispositivo"] = MF.estudio(sc, tam=(960, 540), muestras=40)
    sc.frame_start, sc.frame_end = 1, F1
    cam = MF.camara(sc, "Cam_paso", 0, 2.2, objetivo=(0, 0, 1.9), lente=40, distancia=24)
    sc.camera = cam
    inf["paso"] = _render_secuencia(sc, os.path.join(salida, "paso"), 1, F1)
    # vista de detalle del paso (un fotograma de cada fase) sin las ovejas
    # --- 2. capucha frente a tela, y el cordero a hombros
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'ARMATURE') and o.name not in ("Suelo", "Fondo"): bpy.data.objects.remove(o)
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    sc.frame_set(1)
    capucha = MF.crear_minifig("pastor_capucha", MF.PASTOR); capucha.location = (-1.3, 0, 0)
    MF.posar(capucha, brazo_R=bv, mano_R=mv, brazo_L=-10)
    tela = MF.crear_minifig("pastor_tela", MF.PASTOR_TELA); tela.location = (1.3, 0, 0)
    MF.posar(tela, brazo_R=bv, mano_R=mv, brazo_L=-10)
    MF.poner_cara(MF.cara_de(capucha), "neutral", 0); MF.poner_cara(MF.cara_de(tela), "alegre", 0)
    inf["tocados"] = MF.render(sc, MF.camara(sc, "Cam_toc", -25, 3.4, objetivo=(0, 0, 2.5), lente=70, distancia=17),
                               os.path.join(salida, "tocados.png"))
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'ARMATURE') and o.name not in ("Suelo", "Fondo"): bpy.data.objects.remove(o)
    for k, modo in enumerate(("hombros", "brazos")):
        carga = MF.crear_minifig(f"carga_{modo}", dict(MF.PASTOR_TELA, mano_R=None)); carga.location = (-1.5 + 3.0 * k, 0, 0)
        bpy.context.view_layer.update()
        pose = cargar_cordero(carga, MF.crear_oveja(f"perdida_{modo}", lana=False), modo)
        MF.posar(carga, **pose); MF.poner_cara(MF.cara_de(carga), "alegre", 2 if k == 0 else 0)
    inf["a_hombros"] = MF.render(sc, MF.camara(sc, "Cam_carga", 18, 3.6, objetivo=(0, 0, 2.7), lente=70, distancia=15),
                                 os.path.join(salida, "a_hombros.png"))
    # --- 3. profundidad de campo de macro: primer plano con ovejas detras (f real 2.8 -> 0.028 a escala 100)
    for i, (x, y) in enumerate([(-2.0, 5.0), (1.5, 7.5), (3.5, 4.0), (-4.0, 9.0)]):
        o = MF.crear_oveja(f"fondo_{i}", lana=True); o.location = (x, y, 0); o.rotation_euler.z = R(30 * i - 40)
    cam = MF.camara(sc, "Cam_macro", -18, 3.3, objetivo=(0, 0, 3.2), lente=100, distancia=7.5)
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (cam.location - Vector((0, 0, 3.3))).length
    for fstop in (0.028, 0.056):
        cam.data.dof.aperture_fstop = fstop
        inf[f"macro_f{fstop}"] = MF.render(sc, cam, os.path.join(salida, f"macro_f{int(fstop * 100 * 10)}.png"))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(salida, "poses.blend"))
    return inf

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--prueba" in argv:
        salida = argv[argv.index("--salida") + 1] if "--salida" in argv else os.path.join(MF.LEGO, "pruebas")
        t = time.time(); inf = prueba(salida); inf["_segundos"] = round(time.time() - t, 1)
        print("INFORME " + json.dumps(inf, ensure_ascii=False))
