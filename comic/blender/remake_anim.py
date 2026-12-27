# ANIMACION DEL REMAKE plano a plano (lo usa b_remake.py --etapa animacion).
# Para cada plano del original (planos.json de Gemini + referencia.json):
#   - CAMARA: el personaje principal del plano (el que habla, o el enfocado, o la cara mas grande) se queda en su sitio
#     de la planta (puesta.json); la camara se coloca alrededor de el segun su orientacion respecto a la camara, a la
#     altura y con la lente del analisis, y a la distancia que hace que su cabeza ocupe en el cuadro lo que ocupaba la cara
#     en el original; se apunta para que la cabeza caiga en el centro de la caja. Se resuelve en los cuadros a/b/c:
#     fijo y en mano -> la de b; paneos -> posicion de b y se reapunta en a y c; el resto -> una por cuadro, interpoladas.
#   - Los OTROS personajes que se ven se recolocan en el plano (el "cheat" de rodaje): rayo desde la camara por el centro
#     de su caja, a la profundidad de la altura de su cabeza (o la del tamano de la caja) y girados segun su orientacion.
#   - Los principales que no salen y estorban se esconden bajo el suelo; la gente de la multitud que tapa, tambien.
#   - Gestos segun las acciones; al hablar, gesticula; bocas con los visemas de voces.json; parpadeo en las LDraw.
# Todo en fotogramas impares con claves CONSTANT (el render hace los impares y duplica los pares).
import bpy, math, json, os, random, zlib
from mathutils import Vector, Matrix

import animar_minifig as AM, minifig as MF, gp_base as GB

R = math.radians
SENSOR_W = 36.0
LENTE = {"angular": 24.0, "normal": 40.0, "tele": 85.0}
ALTURA = {"suelo": 0.45, "cintura": 1.7, "pecho": 2.6, "ojos": 3.5, "por_encima": 6.0}
ORIENT = {"frente": 0.0, "tres_cuartos_izquierda": 40.0, "perfil_izquierda": 80.0, "tres_cuartos_derecha": -40.0,
          "perfil_derecha": -80.0, "espaldas": 180.0}
DIST_TIPO = {"gran_general": 45.0, "general": 24.0, "conjunto": 15.0, "medio": 9.0, "medio_corto": 6.5, "primer_plano": 4.5,
             "primerisimo": 3.2, "detalle": 2.6}
FSTOP = {"corta": 1.0, "media": 2.4, "larga": 7.0}
CABEZA_ALTO = 1.0            # BU: alto en el cuadro de la cabeza de una minifigura = el de la caja de la cara del original
ESCONDIDO_Z = -60.0
VISEMAS = ["reposo", "MBP", "FV", "A", "E", "I", "O", "U", "L", "C"]
EMOCIONES_ATLAS = [
    "neutral", "alegre", "triste", "enfadado", "sorprendido", "asustado", "emocionado", "susurro", "misterioso",
    "risa", "llanto", "furia", "cansado", "ternura", "asco", "serio",
]

def suave(u): return AM.suave(u)
def impar(f): return AM.impar(int(f))
def semilla(*a): return zlib.crc32("|".join(map(str, a)).encode())
def ang(a): return (a + 180.0) % 360.0 - 180.0

# ------------------------------------------------------------------ geometria de camara
def base(yaw, pitch):
    """yaw (rad) desde +Y hacia +X (a la derecha, visto desde arriba); pitch hacia arriba."""
    fwd = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    right = Vector((math.cos(yaw), -math.sin(yaw), 0.0))
    return fwd, right, right.cross(fwd)

class Cam:
    def __init__(self, C, yaw, pitch, f, sh):
        self.C = Vector(C); self.yaw = yaw; self.pitch = pitch; self.f = f; self.sh = sh
    def proyectar(self, P):
        fwd, right, up = base(self.yaw, self.pitch); d = Vector(P) - self.C; z = d.dot(fwd)
        if z <= 1e-4: return None
        return d.dot(right) / z * self.f / SENSOR_W, d.dot(up) / z * self.f / self.sh, z
    def rayo(self, u, v):
        fwd, right, up = base(self.yaw, self.pitch)
        return fwd + right * (u * SENSOR_W / self.f) + up * (v * self.sh / self.f)      # componente fwd = 1
    def apuntar(self, P, u, v):
        d = Vector(P) - self.C
        self.yaw = math.atan2(d.x, d.y); self.pitch = math.atan2(d.z, math.hypot(d.x, d.y))
        for _ in range(8):
            p = self.proyectar(P)
            if p is None: break
            self.yaw += math.atan((p[0] - u) * SENSOR_W / self.f); self.pitch += math.atan((p[1] - v) * self.sh / self.f)
        self.pitch = max(R(-85), min(R(85), self.pitch))
        return self
    def euler(self, prev=None):
        fwd, right, up = base(self.yaw, self.pitch)
        M = Matrix((right, up, -fwd)).transposed()
        return M.to_euler('XYZ', prev) if prev is not None else M.to_euler('XYZ')

def caja_uv(c):
    """[ymin, xmin, ymax, xmax] 0-1000 -> (u, v, alto) con u, v desde el centro (v hacia arriba)."""
    if not c or len(c) != 4: return None
    y0, x0, y1, x1 = c
    if y1 <= y0 or x1 <= x0: return None
    return ((x0 + x1) / 2000.0 - 0.5, 0.5 - (y0 + y1) / 2000.0, (y1 - y0) / 1000.0)

def caja_de(pj, k):
    """Caja del cuadro k ('a'/'b'/'c') o la del mas cercano que la tenga."""
    orden = {"a": ("cara_inicio", "cara_mitad", "cara_final"), "b": ("cara_mitad", "cara_inicio", "cara_final"),
             "c": ("cara_final", "cara_mitad", "cara_inicio")}[k]
    for clave in orden:
        c = caja_uv(pj.get(clave))
        if c: return c
    return None

# ------------------------------------------------------------------ personajes
class Personaje:
    def __init__(self, pid, rig, cl, suelo, carpeta_lipsync, MBmod):
        self.id = pid; self.rig = rig; self.cl = cl; self.suelo = suelo
        self.tipo = rig.get("tipo_figura", "ldraw")
        self.fig = AM.Minifig(rig, cl)
        self.x0, self.y0, self.yaw0 = rig.location.x, rig.location.y, math.degrees(rig.rotation_euler.z)
        bpy.context.view_layer.update()
        cab = None
        if self.tipo == "ldraw":
            cab = next((o for o in rig.children if o.get("minifig_pieza") == "cabeza"), None)
        else:
            cab = MBmod.cabeza(rig)
        bb = [cab.matrix_world @ Vector(c) for c in cab.bound_box]
        centro = sum(bb, Vector()) / 8.0
        local = Matrix.Rotation(-rig.rotation_euler.z, 4, 'Z') @ (centro - rig.location)
        self.cabeza_local = Vector((local.x, local.y, local.z))
        # cara completa y bocas: nodos v2 tanto en LDraw como en Mecabricks hibrido
        if self.tipo == "ldraw":
            self.mat = MF.cara_de(rig)
            ad_ld = MF.lipsync_adaptador()
            if ad_ld and hasattr(ad_ld, "asegurar_capas_cara"):
                ad_ld.asegurar_capas_cara(self.mat, MF.CARAS, os.path.join(MF.CARAS, "visemas.png"), ldu=MF.LDU)
            self.mat.node_tree.nodes["lipsync_activo"].outputs[0].default_value = 0.0
        else:
            ad = MBmod.Mecabricks(cab, dict(carpeta=carpeta_lipsync, empaquetar=True, modo_cara="completa"))
            ad.preparar(); self.mat = ad.preparado()
            if "cara_activa" in self.mat.node_tree.nodes:
                self.mat.node_tree.nodes["cara_activa"].outputs[0].default_value = 1.0
        self.nt = self.mat.node_tree
        # estado del plano
        self.x, self.y, self.yaw = self.x0, self.y0, self.yaw0

    def cabeza(self, x=None, y=None, yaw=None):
        x = self.x if x is None else x; y = self.y if y is None else y; yaw = self.yaw if yaw is None else yaw
        o = Matrix.Rotation(R(yaw), 3, 'Z') @ self.cabeza_local
        return Vector((x + o.x, y + o.y, self.suelo + o.z))

    def frente(self, yaw=None):
        t = R(self.yaw if yaw is None else yaw); return Vector((math.sin(t), -math.cos(t), 0.0))

def yaw_para_mirar(dx, dy): return math.degrees(math.atan2(dx, -dy))

# ------------------------------------------------------------------ gestos
GESTOS_HABLAR = [dict(brazo_R=-35, mano_R=20), dict(brazo_R=-55, mano_R=-15, brazo_L=-12), dict(brazo_L=-42, mano_L=-20),
                 dict(brazo_R=-28, brazo_L=-28, mano_R=25, mano_L=-25), dict(brazo_R=-70, mano_R=35), dict(brazo_R=-8, brazo_L=-6),
                 dict(brazo_R=-45, brazo_L=-20, mano_R=-30)]

def pose_accion(acc, u, t, rnd_fase):
    """Canales de una accion en su fraccion u (0-1) y tiempo t (s) desde que empezo."""
    a = acc["accion"]; e = suave(min(1.0, u * 4)) * suave(min(1.0, (1 - u) * 4))      # entra y sale
    if a in ("mano_alzada", "llamar"): return dict(brazo_R=-150 * e, mano_R=10 * e)
    if a in ("levantar_brazos", "celebrar"):
        d = dict(brazo_R=-155 * e, brazo_L=-155 * e)
        if a == "celebrar": d["alto"] = 0.12 * abs(math.sin(t * 7)) * e
        return d
    if a == "brazos_abiertos": return dict(brazo_R=-62 * e, brazo_L=-62 * e, mano_R=-35 * e, mano_L=35 * e)
    if a in ("senalar", "contar"): return dict(brazo_R=-88 * e, mano_R=0)
    if a == "gesticular":
        k = int(t / 0.7 + rnd_fase) % len(GESTOS_HABLAR); g = GESTOS_HABLAR[k]
        return {c: v * 1.3 * e for c, v in g.items()}
    if a == "asentir": return dict(cabeza_x=10 * math.sin(t * 9) * e)
    if a == "negar": return dict(cabeza_y_extra=16 * math.sin(t * 8) * e)
    if a == "reir": return dict(cabeza_x=-8 * e, inclinar=-4 * e + 3 * math.sin(t * 12) * e, alto=0.05 * abs(math.sin(t * 12)) * e)
    if a == "cruzar_brazos": return dict(brazo_R=-48 * e, brazo_L=-48 * e, mano_R=55 * e, mano_L=-55 * e)
    if a == "tocar_hombro": return dict(brazo_R=-80 * e)
    if a in ("abrazar",): return dict(brazo_R=-85 * e, brazo_L=-85 * e)
    if a == "reverencia": return dict(inclinar=24 * e, cabeza_x=10 * e)
    if a == "escuchar": return dict(cabeza_x=4 * e, brazo_R=-6 * e, brazo_L=-6 * e)
    if a == "buscar": return dict(brazo_R=-140 * e, cabeza_y_extra=25 * math.sin(t * 2.2) * e)
    if a == "saltar": return dict(alto=0.6 * math.sin(math.pi * min(1, u)) )
    return {}

def gesto_hablar(t, rnd):
    """Gesto mientras habla: cambia cada 0,8-1,6 s, con transicion de 0,25 s."""
    tt = 0.0; prev = {}; k = 0
    while True:
        dur = 0.8 + 0.8 * random.Random(rnd + k).random()
        g = GESTOS_HABLAR[random.Random(rnd * 7 + k).randrange(len(GESTOS_HABLAR))]
        if t < tt + dur:
            u = suave((t - tt) / 0.25); canales = set(prev) | set(g)
            d = {c: prev.get(c, 0.0) + (g.get(c, 0.0) - prev.get(c, 0.0)) * u for c in canales}
            d["cabeza_x"] = 4.0 * math.sin(math.pi * min(1.0, (t - tt) / 0.35)) if t - tt < 0.35 else 0.0
            return d
        tt += dur; prev = g; k += 1

# ------------------------------------------------------------------ escena completa
class Remake:
    def __init__(self, sc, dirp, ref, planos, voces, pu, carpeta_lipsync, MBmod, fstop_escala=1.0):
        self.sc = sc; self.dirp = dirp; self.ref = ref; self.fps = ref["fps"]
        self.planos = {p["n"]: p for p in planos}; self.voces = voces["turnos"]
        info = json.loads(sc["remake"]); self.suelo = info["suelo"]; self.lim = info["limites"]
        zona = info.get("zona_camara") or dict(x0=-34.5, x1=34.5, y0=-25.0, y1=31.0)   # sin escalinata, porticos ni pilastras
        self.zona = zona
        self.cl = AM.Claves()
        self.pj = {}
        for pid, d in info["personajes"].items():
            self.pj[pid] = Personaje(pid, bpy.data.objects[d["rig"]], self.cl, self.suelo, carpeta_lipsync, MBmod)
        self.orden = [q["id"] for q in pu["personajes"]]
        self.cam = sc.camera; self.cam.data.dof.use_dof = True; self.cam.data.sensor_fit = 'HORIZONTAL'
        self.cam.data.sensor_width = SENSOR_W; self.cam.data.clip_start = 0.1; self.cam.data.clip_end = 600
        self.sh = SENSOR_W * sc.render.resolution_y / sc.render.resolution_x
        col = bpy.data.collections.get("Multitud"); self.gente = list(col.objects) if col else []
        self.informe = []

    # --- limites del atrio para la camara
    def dentro(self, P, margen=2.0):
        z = self.lim if P.z > self.suelo + 7.5 else self.zona          # alta: por encima de escalones y porticos
        m = margen if P.z > self.suelo + 7.5 else 0.0
        return (z["x0"] + m < P.x < z["x1"] - m and z["y0"] + m < P.y < z["y1"] - m)

    def recortar(self, H, c, Dh, margen=2.5):
        """Distancia horizontal maxima desde H en la direccion c sin salirse del atrio."""
        lo, hi = 0.0, Dh
        if self.dentro(H + c * Dh, margen): return Dh
        for _ in range(30):
            m = (lo + hi) / 2
            if self.dentro(H + c * m, margen): lo = m
            else: hi = m
        return lo

    def camara_en(self, S, caja, pa, f, k):
        """Camara (Cam) para el principal S con su caja (u, v, alto) en el cuadro k."""
        H = S.cabeza()
        tipo = pa["tipo"]; altura = pa.get("altura", "ojos"); angulo = pa.get("angulo", "normal")
        zc = ALTURA.get(altura, 3.5)
        if tipo == "gran_general" and altura == "por_encima": zc = 16.0
        elif tipo == "general" and altura == "por_encima": zc = 8.0
        if angulo == "picado": zc = max(zc, H.z - self.suelo + 1.5)
        elif angulo == "contrapicado": zc = min(zc, 1.2)
        elif angulo == "cenital": zc = 30.0
        zc += self.suelo
        if caja:
            u, v, h = caja; D = CABEZA_ALTO * f / (max(0.015, h) * self.sh)
        else:
            u, v = 0.0, 0.12; D = DIST_TIPO.get(tipo, 9.0) * f / 40.0
        o = pa_orient(pa, S.id)
        c = Matrix.Rotation(R(ORIENT.get(o, 0.0)), 3, 'Z') @ S.frente()
        dz = zc - H.z; Dh = max(1.4, math.sqrt(max(D * D - dz * dz, (0.25 * D) ** 2)))
        Dmax = self.recortar(H, c, Dh)
        f_ef = f
        if Dmax < Dh - 1e-3:                         # no cabe en el atrio: mas cerca y con lente mas corta
            f_ef = max(14.0, f * Dmax / Dh); Dh = Dmax
        C = H + c * Dh; C.z = zc
        return Cam(C, 0, 0, f_ef, self.sh).apuntar(H, u, v)

    def colocar_otro(self, O, pj, cam, ocupados):
        caja = caja_de(pj, "b")
        if not caja: return False
        u, v, h = caja
        r = cam.rayo(u, v)
        z_tam = CABEZA_ALTO * cam.f / (max(0.015, h) * self.sh)
        zh = self.suelo + O.cabeza_local.z
        t = z_tam
        if abs(r.z) > 1e-3:
            tg = (zh - cam.C.z) / r.z
            if tg > 0 and 0.6 < tg / z_tam < 1.6: t = tg
        P = cam.C + r * t
        for _ in range(20):                          # que no se pise con otro: un poco mas lejos por el rayo
            if all(math.hypot(P.x - q[0], P.y - q[1]) > 1.35 for q in ocupados): break
            t *= 1.08; P = cam.C + r * t
        if not self.dentro(P, 1.5): return False
        cO = Vector((cam.C.x - P.x, cam.C.y - P.y, 0)).normalized()
        d = Matrix.Rotation(R(-ORIENT.get(pj.get("orientacion", "frente"), 0.0)), 3, 'Z') @ cO
        yaw = yaw_para_mirar(d.x, d.y)
        o = Matrix.Rotation(R(yaw), 3, 'Z') @ O.cabeza_local
        O.x, O.y, O.yaw = P.x - o.x, P.y - o.y, yaw
        return True

    def rect(self, cam, x, y, z0, z1, ancho=1.7):
        """Rectangulo en pantalla (u0, u1, v0, v1, profundidad) de una figura en (x, y) entre las alturas z0 y z1."""
        a = cam.proyectar(Vector((x, y, self.suelo + z0))); b = cam.proyectar(Vector((x, y, self.suelo + z1)))
        if not a or not b: return None
        prof = 0.5 * (a[2] + b[2]); mw = 0.5 * ancho / prof * cam.f / SENSOR_W
        u = 0.5 * (a[0] + b[0])
        return (u - mw, u + mw, min(a[1], b[1]), max(a[1], b[1]), prof)

    def tapa(self, cam, pos, objetivos):
        """Si una figura en pos (x, y) queda delante de alguno de los objetivos y le cubre la cabeza o el torso."""
        r = self.rect(cam, pos[0], pos[1], 0.0, 4.1)
        if not r: return False
        for O in objetivos:
            t = self.rect(cam, O.x, O.y, 1.7, 4.0, ancho=1.5)
            if not t or r[4] >= t[4] - 0.4: continue
            iu = min(r[1], t[1]) - max(r[0], t[0]); iv = min(r[3], t[3]) - max(r[2], t[2])
            if iu > 0 and iv > 0 and iu * iv > 0.18 * (t[1] - t[0]) * (t[3] - t[2]): return True
        return False

    def colocar_contra(self, C, q, S, cam, ocupados):
        """Personaje en primer termino de espaldas (contraplano): entre la camara y el principal, en un borde."""
        pS = cam.proyectar(S.cabeza())
        if not pS: return False
        caja = caja_de(q, "b") if q else None
        lado = (1 if caja[0] > 0 else -1) if caja else (-1 if pS[0] >= 0 else 1)
        # el hombro ocupa ~28 % del ancho del cuadro, con el borde interior a 0,2 del centro (no tapa al principal)
        prof = min(0.85 * cam.f / (SENSOR_W * 0.28), 0.7 * pS[2]); prof = max(prof, 1.8)
        mw = 0.85 / prof * cam.f / SENSOR_W
        zh = self.suelo + C.cabeza_local.z
        u = lado * (max(0.2, abs(pS[0]) * 0.0 + 0.2) + mw)
        r = cam.rayo(u, 0.0); P = cam.C + r * prof
        P.z = zh
        if not self.dentro(Vector((P.x, P.y, cam.C.z)), 0.5): return False
        d = S.cabeza() - P
        yaw = yaw_para_mirar(d.x, d.y)
        o = Matrix.Rotation(R(yaw), 3, 'Z') @ C.cabeza_local
        C.x, C.y, C.yaw = P.x - o.x, P.y - o.y, yaw
        return True

    def tapa_o_destaca(self, Q, cams, cabezas, prof_max):
        """Si un principal que no sale se veria de cerca o taparia a alguien (en alguna camara del plano)."""
        for cam in cams:
            p = cam.proyectar(Q)
            if p and abs(p[0]) < 0.6 and abs(p[1]) < 0.65 and p[2] < 1.6 * prof_max: return True
            for H in cabezas:
                c = Vector((cam.C.x, cam.C.y)); v = Vector((H.x, H.y)) - c; L = v.length
                if L < 1e-6: continue
                uu = (Vector((Q.x, Q.y)) - c).dot(v) / (L * L)
                if 0 < uu < 1 and (Vector((Q.x, Q.y)) - (c + v * uu)).length < 1.3: return True
        return False

    def plano(self, n):
        pa = self.planos[n]; rp = next(p for p in self.ref["planos"] if p["n"] == n)
        f0, f1 = rp["f0"], rp["f1"]; fps = self.fps
        vis = [q for q in pa["personajes"] if q["id"] in self.pj]
        for P in self.pj.values(): P.x, P.y, P.yaw = P.x0, P.y0, P.yaw0
        # principal: el que habla en el plano y se ve, si no el enfocado, si no la cara mas grande
        contra = pa.get("contra_hombro") if pa.get("contra_hombro") in self.pj else None
        sid = elegir_principal(pa, vis, contra)
        lente = LENTE.get(pa.get("lente", "normal"), 40.0)
        if sid is None:                              # plano sin principales: desde Jesus hacia la multitud
            sid = self.orden[0]; vis = []
        S = self.pj[sid]; pjS = next((q for q in vis if q["id"] == sid), {"orientacion": "frente"})
        # camaras en a, b, c
        cams = {k: self.camara_en(S, caja_de(pjS, k), pa, lente, k) for k in "abc"}
        f_ef = min(c.f for c in cams.values())
        cams = {k: self.camara_en(S, caja_de(pjS, k), pa, f_ef, k) for k in "abc"}
        mov = pa.get("movimiento", "fijo")
        if mov in ("fijo", "en_mano"): cams = {k: cams["b"] for k in "abc"}
        elif mov.startswith("paneo"):
            for k in "ac":
                cj = caja_de(pjS, k) or (0, 0.1, 0)
                cams[k] = Cam(cams["b"].C, 0, 0, cams["b"].f, self.sh).apuntar(S.cabeza(), cj[0], cj[1])
        # los otros que se ven
        ocupados = [(S.x, S.y)]; colocados = {sid}
        for q in sorted(vis, key=lambda q: -(caja_de(q, "b") or (0, 0, 0))[2]):
            if q["id"] == sid: continue
            O = self.pj[q["id"]]
            if self.colocar_otro(O, q, cams["b"], ocupados): ocupados.append((O.x, O.y)); colocados.add(q["id"])
        if contra and contra not in colocados and contra != sid:
            if self.colocar_contra(self.pj[contra], next((q for q in vis if q["id"] == contra), None), S, cams["b"], ocupados):
                colocados.add(contra); ocupados.append((self.pj[contra].x, self.pj[contra].y))
        cabezas = [self.pj[i].cabeza() for i in colocados]
        prof = max([cams["b"].proyectar(H)[2] for H in cabezas if cams["b"].proyectar(H)] or [10.0])
        escondidos = []
        for pid, P in self.pj.items():
            if pid in colocados: P.z = 0.0; continue
            Q = P.cabeza()
            choca = any(math.hypot(P.x - q[0], P.y - q[1]) < 1.4 for q in ocupados)
            pegado = any(math.hypot(P.x - c.C.x, P.y - c.C.y) < 1.6 for c in cams.values())
            tapa = any(self.tapa(c, (P.x, P.y), [self.pj[i] for i in colocados]) for c in set(cams.values()))
            P.z = ESCONDIDO_Z if (choca or pegado or tapa or self.tapa_o_destaca(Q, set(cams.values()), cabezas, prof)) else 0.0
            if P.z: escondidos.append(pid)
        # multitud: fuera la que tapa, la que se pisa con alguien y la que esta pegada a la camara
        ocultos = set(); objetivos = [self.pj[i] for i in colocados if i != contra]
        pS = cams["b"].proyectar(S.cabeza()); prof_S = pS[2] if pS else 10.0
        for e in self.gente:
            p = Vector((e.location.x, e.location.y)); fuera = False
            for q in ocupados:
                if (p - Vector(q)).length < 1.45: fuera = True; break
            if not fuera:
                for cam in set(cams.values()):
                    if (p - Vector((cam.C.x, cam.C.y))).length < 1.6 or self.tapa(cam, (p.x, p.y), objetivos): fuera = True; break
                    r = self.rect(cam, p.x, p.y, 0.0, 4.1)                  # primer termino: solo en los bordes
                    if r and r[4] < 0.45 * prof_S and r[0] < 0.28 and r[1] > -0.28 and r[3] > -0.5: fuera = True; break
            if fuera: ocultos.add(e.name)
        for e in self.gente: self.cl.put(e, "hide_render", 0, f0, 1.0 if e.name in ocultos else 0.0)
        # camara por fotograma (impares)
        tk = {"a": rp["t_a"], "b": rp["t_b"], "c": rp["t_c"]}
        fst = FSTOP.get(pa.get("profundidad_campo", "media"), 2.4)
        prev = None; rnd = random.Random(semilla("cam", n))
        fase = (rnd.random() * 10, rnd.random() * 10)
        for f in range(f0, f1 + 1, 2):
            t = (f - f0) / fps
            if t <= tk["a"]: A, B, u = cams["a"], cams["a"], 0.0
            elif t <= tk["b"]: A, B, u = cams["a"], cams["b"], suave((t - tk["a"]) / max(1e-3, tk["b"] - tk["a"]))
            elif t <= tk["c"]: A, B, u = cams["b"], cams["c"], suave((t - tk["b"]) / max(1e-3, tk["c"] - tk["b"]))
            else: A, B, u = cams["c"], cams["c"], 0.0
            C = A.C.lerp(B.C, u); yaw = A.yaw + ang(math.degrees(B.yaw - A.yaw)) * u * math.pi / 180.0
            pitch = A.pitch + (B.pitch - A.pitch) * u
            if mov == "en_mano":
                yaw += R(0.5 * math.sin(t * 1.3 + fase[0]) + 0.25 * math.sin(t * 3.1)); pitch += R(0.4 * math.sin(t * 1.7 + fase[1]))
            cam = Cam(C, yaw, pitch, A.f, self.sh); e = cam.euler(prev); prev = e
            for i in range(3):
                self.cl.put(self.cam, "location", i, f, C[i]); self.cl.put(self.cam, "rotation_euler", i, f, e[i])
            self.cl.put(self.cam.data, "lens", 0, f, cam.f)
            p = cam.proyectar(S.cabeza()); foco = p[2] if p else 8.0
            self.cl.put(self.cam.data, "dof.focus_distance", 0, f, foco)
            self.cl.put(self.cam.data, "dof.aperture_fstop", 0, f, fst * max(0.6, foco / 8.0))
        # personajes
        for pid, P in self.pj.items():
            q = next((x for x in vis if x["id"] == pid), None)
            self.animar(P, q, pa, f0, f1, cams["b"], n)
        self.informe.append(dict(n=n, principal=sid, otros=sorted(colocados - {sid}), escondidos=escondidos,
                                 multitud_oculta=len(ocultos), lente=round(cams["b"].f, 1),
                                 camara=[round(v, 2) for v in cams["b"].C], mov=mov))

    def animar(self, P, q, pa, f0, f1, cam, n):
        fps = self.fps; rnd = semilla(P.id, n)
        self.cl.put(P.rig, "location", 2, f0, self.suelo + P.z)
        if P.z: return
        acciones = (q or {}).get("acciones", [])
        emo = (q or {}).get("emocion", "neutral")
        mira = (q or {}).get("mira", "")
        # objetivo de la mirada
        def objetivo():
            if mira in self.pj and mira != P.id:
                return self.pj[mira].cabeza() if not self.pj[mira].z else None          # escondido: no se le mira
            if mira == "camara": return cam.C
            fwd, right, up = base(cam.yaw, cam.pitch)
            if mira == "izquierda": return P.cabeza() - right * 5
            if mira == "derecha": return P.cabeza() + right * 5
            return None
        obj = objetivo()
        cab_y = 0.0
        if obj is not None:
            d = obj - P.cabeza(); cab_y = ang(yaw_para_mirar(d.x, d.y) - P.yaw)
            lim = 12.0 if (q or {}).get("orientacion") == "frente" else 28.0      # de frente: casi a camara, como el original
            cab_y = max(-lim, min(lim, cab_y))
        cab_x = {"abajo": 12.0, "arriba": -12.0}.get(mira, 0.0)
        turnos = [tn for tn in self.voces if tn["quien"] == P.id and tn["fin"] >= f0 and tn["inicio"] <= f1]
        # volverse: de espaldas/lado a la orientacion final en la duracion de la accion
        yaw_ini = P.yaw
        vol = next((a for a in acciones if a["accion"] == "volverse"), None)
        avz = next((a for a in acciones if a["accion"] in ("avanzar", "retroceder", "caminar")), None)
        x0, y0 = P.x, P.y
        parp = random.Random(rnd); prox_parp = f0 + int(fps * parp.uniform(0.6, 2.5))
        for f in range(f0, f1 + 1, 2):
            t = (f - f0) / fps; c = {}
            c["alto"] = 0.012 * math.sin(t * 2.1 + rnd % 7)                      # respira
            if any(tn["inicio"] <= f <= tn["fin"] for tn in turnos): c.update(gesto_hablar(t, rnd))
            extra_y = 0.0
            for a in acciones:
                if a["accion"] in ("hablar", "mirar", "volverse", "avanzar", "retroceder", "caminar", "quieto"): continue
                if a["inicio"] <= t <= a["fin"]:
                    pa_ = pose_accion(a, (t - a["inicio"]) / max(0.2, a["fin"] - a["inicio"]), t - a["inicio"], rnd % 5)
                    extra_y += pa_.pop("cabeza_y_extra", 0.0); c.update(pa_)
            yaw = P.yaw
            if vol and t <= vol["fin"]:
                u = suave((t - vol["inicio"]) / max(0.3, vol["fin"] - vol["inicio"])); yaw = P.yaw + 110.0 * (1 - u)
            x, y = x0, y0
            if avz and avz["inicio"] <= t:
                u = min(1.0, (t - avz["inicio"]) / max(0.3, avz["fin"] - avz["inicio"]))
                s = 1.2 * u * (-1 if avz["accion"] == "retroceder" else 1); fr = P.frente()
                x, y = x0 + fr.x * s, y0 + fr.y * s
                if u < 1.0: c.update({k: v for k, v in AM.Minifig.paso(abs(s), 25.0).items()})
            c["cabeza_y"] = cab_y + extra_y; c["cabeza_x"] = c.get("cabeza_x", 0.0) + cab_x
            c.update(x=x, y=y, yaw=yaw)
            P.fig.poner(f, c)
            # cara completa (LDraw y Mecabricks hibrido): expresion, parpadeo, mirada y visemas
            tn = next((tn for tn in turnos if tn["visemas"] and tn["visemas"][0][0] <= f <= tn["visemas"][-1][0] + 1), None)
            vis_ = "reposo"; emo_b = emo; hablando = False
            if tn:
                ant = [v for v in tn["visemas"] if v[0] <= f]
                vis_ = ant[-1][1] if ant else "reposo"; emo_b = tn.get("emocion", emo); hablando = True
            parpadea = f >= prox_parp and f < prox_parp + 3
            if f >= prox_parp + 3: prox_parp = f + int(fps * parp.uniform(2.0, 4.5))
            r_cara = MF.rasgos_cara(emo_b, 0, parpadea)
            N = P.nt.nodes
            for nombre in ("idx_cejas", "idx_ceja_der", "idx_ojos", "idx_ojo_der", "idx_bocas", "idx_extra", "mirada", "mirada_y"):
                if nombre in N:
                    self.cl.put(P.nt, f'nodes["{nombre}"].outputs[0].default_value', 0, f, r_cara[nombre])
            self.cl.put(P.nt, 'nodes["lipsync_activo"].outputs[0].default_value', 0, f, 1.0 if hablando else 0.0)
            self.cl.put(P.nt, 'nodes["idx_visema"].outputs[0].default_value', 0, f, VISEMAS.index(vis_) if vis_ in VISEMAS else 0)
            self.cl.put(P.nt, 'nodes["idx_emocion_boca"].outputs[0].default_value', 0, f, r_cara["idx_familia_visema"])

    def todo(self, solo=None):
        for p in self.ref["planos"]:
            if solo and p["n"] not in solo: continue
            self.plano(p["n"])
        return self.cl.escribir()

def elegir_principal(pa, vis, contra=None):
    """El que habla si se le ve bien (caja >= la mitad de la mayor); si no, la cara mas grande de los enfocados."""
    if not vis: return None
    cands = [q for q in vis if q["id"] != contra] or vis
    alto = lambda q: (caja_de(q, "b") or (0, 0, 0))[2]
    mayor = max(alto(q) for q in cands)
    habla = [fr["quien"] for fr in pa.get("frases", []) if fr["quien"] in {q["id"] for q in cands}]
    for h in sorted(set(habla), key=habla.count, reverse=True):
        q = next(x for x in cands if x["id"] == h)
        if alto(q) >= 0.5 * mayor and alto(q) > 0: return h
    enf = [q for q in cands if q.get("en_foco") and alto(q) > 0] or [q for q in cands if alto(q) > 0] or cands
    return max(enf, key=alto)["id"]

def pa_orient(pa, pid):
    q = next((x for x in pa["personajes"] if x["id"] == pid), None)
    return (q or {}).get("orientacion", "frente")
