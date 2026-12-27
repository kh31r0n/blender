"""Poses y ciclos de los hombres del pueblo: de pie, gestos, caminar, la red, el remo, de rodillas y agachado. Valen para todas las fichas.

    poner(r, "Echar la red")      caminar(r)      remar(r)      echar(r)

Cada pose da muñecas y tobillos en metros (IK), hacia dónde van la mano y su dorso y la forma de los dedos. El frente es -Y; «L» es la izquierda del personaje. «caida» es la forma de la
túnica (caidas.py) que acompaña a la pose, y «cosas», los utensilios que salen con ella.
"""
import copy, math
import papel   # rutas de los módulos comunes
import bpy
import numpy as np
import base as B, cuerpo_robusto as CU, movimientos as MV

PUÑO, SUELTA, POSADA, APUNTA = MV.PUÑO, CU.RELAJADA, MV.POSADA, MV.APUNTA
ABIERTA = {"indice": (6, 12, 10, 5), "corazon": (6, 14, 12, 1), "anular": (8, 16, 14, -4), "menique": (10, 18, 16, -9), "pulgar": ((.90, .40, .16), (.96, .26, .08), (.98, .18, .06))}
CUERDA = {"indice": (58, 104, 132, 0), "corazon": (62, 112, 140, 0), "anular": (66, 118, 146, 0), "menique": (70, 124, 152, 0), "pulgar": ((.66, .48, .56), (.70, .10, .70), (.60, -.38, .70))}   # sujeta un cabo o el mango del remo
JUNTA = {"indice": (4, 8, 8, 0), "corazon": (4, 8, 8, 0), "anular": (5, 9, 9, 0), "menique": (6, 10, 10, 0), "pulgar": ((.52, .78, .34), (.44, .86, .26), (.38, .90, .20))}   # palma contra palma
PINZA = {"indice": (44, 82, 104, 0), "corazon": (52, 96, 120, 0), "anular": (60, 108, 134, 0), "menique": (66, 116, 142, 0), "pulgar": ((.62, .62, .48), (.62, .44, .65), (.56, .30, .78))}   # la aguja de red

IK = dict(CU.HOJA["ik"]); PIES = {k: v for k, v in CU.HOJA["ctrl"].items() if "pie" in k or "rodilla" in k}; sg = lambda la: 1 if la == "L" else -1
CAIDO = lambda la, x=.262, y=-.046, z=.818: {f"ctrl mano.{la}": ((sg(la) * x, y, z), ((sg(la) * -.05, -.16, -1), (sg(la), -.10, 0))), f"ctrl codo.{la}": ((sg(la) * .46, .62, 1.02), None)}
PIE = lambda la, x, y, giro=0, z=.097, rod=None: {f"ctrl pie.{la}": ((sg(la) * x, y, z), (0, 0, sg(la) * giro)), f"ctrl rodilla.{la}": (rod or (sg(la) * (x + .06 + giro * .012), y - 1.0, .47), None)}
MANO = lambda la, p, d, dorso, codo: {f"ctrl mano.{la}": (p, (d, dorso)), f"ctrl codo.{la}": (codo, None)}
RODILLA = lambda la, x, y: {f"ctrl pie.{la}": ((sg(la) * x, y, .085), ((sg(la) * -.04, 1, -.16), (0, -.16, -1))), f"ctrl rodilla.{la}": ((sg(la) * (x + .04), -1.2, -.10), None)}   # rodilla en tierra, con el empeine apoyado


def pose(ctrl, manos, pelvis=(0, 0, 0), giros=None, caida=None, cosas=()): return dict(pelvis=pelvis, giros=giros or {}, ik=IK, ctrl={**PIES, **ctrl}, manos=manos, caida=caida, cosas=cosas)


ALZADAS = ("Manga alzada.L", "Manga alzada.R")
POSES = {
    "Lámina": CU.HOJA,
    "De pie": pose({**CAIDO("L", .262, -.030, .815), **CAIDO("R", .272, -.060, .812), **PIE("L", .110, .020, 6), **PIE("R", .160, -.060, 14)}, {"L": SUELTA, "R": SUELTA}, pelvis=(.022, 0, -.007), giros={"pelvis": (0, 1.6, 3), "pecho": (0, -2.2, -2), "cabeza": (2, 0, 4)}),
    "Saludar": pose({**CAIDO("L", .262, -.030, .815), **MANO("R", (-.390, -.230, 1.480), (-.10, -.14, 1), (.10, 1, .14), (-.85, .20, .60)), **PIE("L", .112, .010, 6), **PIE("R", .150, -.030, 12)}, {"L": SUELTA, "R": ABIERTA}, pelvis=(.012, 0, -.004), giros={"pecho": (0, -2, -5), "cabeza": (0, 2, 3), "clavicula.R": (0, 6, 0)}, caida="Manga alzada.R"),
    "Señalar": pose({**CAIDO("L", .270, -.020, .820), **MANO("R", (-.235, -.500, 1.395), (.02, -1, .04), (-.55, 0, 1), (-.75, .10, .75)), **PIE("R", .130, -.110, 8), **PIE("L", .150, .080, 22)}, {"L": SUELTA, "R": APUNTA}, pelvis=(0, -.010, -.010), giros={"pecho": (2, 0, 9), "cabeza": (2, 0, -8), "clavicula.R": (0, -4, 12)}, caida="Manga alzada.R"),
    "Mano en la faja": pose({**CAIDO("R", .272, -.040, .815), **MANO("L", (.205, -.150, 1.030), (-.92, -.30, -.42), (.30, -1, .12), (.95, .30, 1.02)), **PIE("R", .120, .010, 8), **PIE("L", .170, -.050, 16)}, {"L": POSADA, "R": SUELTA}, pelvis=(-.018, 0, -.006), giros={"pelvis": (0, -1.5, 3), "pecho": (0, 2, -2), "cabeza": (3, 0, -3)}),
    "Echar la red: impulso": pose({**MANO("R", (-.500, .080, 1.010), (-.42, -.42, -.70), (-.72, .60, .10), (-.80, .95, 1.10)), **MANO("L", (-.235, -.350, 1.020), (-.70, -.50, -.40), (.25, -.82, .40), (.55, -.30, .55)), **PIE("L", .150, -.240, 4), **PIE("R", .190, .200, 34)}, {"L": CUERDA, "R": CUERDA}, pelvis=(-.030, .050, -.052), giros={"pelvis": (4, 0, -14), "columna": (4, 0, -12), "pecho": (4, 2, -16), "cuello": (0, 0, 14), "cabeza": (-4, 0, 22)}, cosas=("Red: en las manos",)),
    "Echar la red": pose({**MANO("R", (-.170, -.560, 1.505), (.10, -1, .42), (-.25, .40, 1), (-.75, .05, .85)), **MANO("L", (.265, -.520, 1.450), (.02, -1, .30), (.30, .30, 1), (.85, .05, .85)), **PIE("L", .150, -.300, 4), **PIE("R", .180, .200, 30)}, {"L": ABIERTA, "R": ABIERTA}, pelvis=(.010, -.080, -.055), giros={"pelvis": (6, 0, 4), "columna": (5, 0, 4), "pecho": (5, 0, 6), "cabeza": (-10, 0, -6), "clavicula.R": (0, -6, 14), "clavicula.L": (0, 6, -10)}, caida=ALZADAS, cosas=("Red: en el aire",)),
    "Recoger la red": pose({**MANO("R", (-.085, -.560, .720), (.30, -.62, -.72), (-.55, -.72, .42), (-.80, .10, .95)), **MANO("L", (.110, -.390, .905), (-.35, -.70, -.62), (.45, -.70, .55), (.85, .20, .95)), **PIE("L", .155, -.190, 8), **PIE("R", .170, .150, 22)}, {"L": CUERDA, "R": CUERDA}, pelvis=(0, .075, -.085), giros={"pelvis": (16, 0, 2), "columna": (12, 0, 2), "pecho": (10, 0, 4), "cuello": (-4, 0, 0), "cabeza": (-6, 0, -2)}, cosas=("Red: recogida",)),
    "Sentado": pose({**MANO("L", (.165, -.215, .575), (-.12, -1, -.22), (.25, -.18, 1), (.62, .30, .70)), **MANO("R", (-.165, -.215, .575), (.12, -1, -.22), (-.25, -.18, 1), (-.62, .30, .70)), **PIE("L", .165, -.285, 6, rod=(.26, -1.4, .55)), **PIE("R", .155, -.255, 6, rod=(-.25, -1.4, .55))}, {"L": POSADA, "R": POSADA}, pelvis=(0, .110, -.350), giros={"pelvis": (4, 0, 0), "columna": (4, 0, 0), "pecho": (3, 0, 0), "cabeza": (-6, 0, 0)}, caida="Sentado", cosas=("Banco",)),
    "Remando: delante": pose({**MANO("L", (.185, -.600, .800), (-.10, -.97, -.12), (.10, -.12, 1), (.70, .10, .60)), **MANO("R", (-.185, -.600, .800), (.10, -.97, -.12), (-.10, -.12, 1), (-.70, .10, .60)), **PIE("L", .150, -.400, 3, rod=(.24, -1.4, .75)), **PIE("R", .150, -.400, 3, rod=(-.24, -1.4, .75))}, {"L": CUERDA, "R": CUERDA}, pelvis=(0, .110, -.350), giros={"pelvis": (12, 0, 0), "columna": (12, 0, 0), "pecho": (10, 0, 0), "cuello": (-8, 0, 0), "cabeza": (-16, 0, 0)}, caida=("Sentado", *ALZADAS), cosas=("Banco", "Remos")),
    "Remando: atrás": pose({**MANO("L", (.200, -.165, .915), (-.16, -.97, .10), (.12, .08, 1), (.70, .75, .75)), **MANO("R", (-.200, -.165, .915), (.16, -.97, .10), (-.12, .08, 1), (-.70, .75, .75)), **PIE("L", .150, -.400, 3, rod=(.24, -1.4, .75)), **PIE("R", .150, -.400, 3, rod=(-.24, -1.4, .75))}, {"L": CUERDA, "R": CUERDA}, pelvis=(0, .110, -.350), giros={"pelvis": (-6, 0, 0), "columna": (-7, 0, 0), "pecho": (-4, 0, 0), "cuello": (4, 0, 0), "cabeza": (6, 0, 0)}, caida="Sentado", cosas=("Banco", "Remos")),
    "Rezar de rodillas": pose({**MANO("L", (.034, -.285, .860), (-.03, -.42, 1), (1, -.05, 0), (.52, .10, .42)), **MANO("R", (-.034, -.285, .860), (.03, -.42, 1), (-1, -.05, 0), (-.52, .10, .42)), **RODILLA("L", .115, .345), **RODILLA("R", .115, .345)}, {"L": JUNTA, "R": JUNTA}, pelvis=(0, .030, -.392), giros={"columna": (3, 0, 0), "pecho": (3, 0, 0), "cuello": (10, 0, 0), "cabeza": (16, 0, 0)}, caida="De rodillas"),
    "Remendar la red": pose({**MANO("L", (.110, -.330, .640), (-.62, -.70, -.05), (.35, -.40, .85), (.70, .10, .50)), **MANO("R", (-.075, -.330, .700), (.55, -.72, -.10), (-.40, -.35, .85), (-.60, .20, .50)), **PIE("L", .170, -.290, 8, rod=(.30, -1.4, .60)), **RODILLA("R", .150, .465)}, {"L": PINZA, "R": PINZA}, pelvis=(0, .110, -.392), giros={"pelvis": (3, 0, 0), "columna": (8, 0, 0), "pecho": (8, 0, 0), "cuello": (10, 0, 0), "cabeza": (12, 0, 2)}, caida="Rodilla en tierra", cosas=("Red: en el suelo",)),
    "Agachado": pose({**MANO("R", (-.110, -.470, .185), (.10, -.42, -.90), (-.70, -.60, .30), (-.80, .10, .45)), **MANO("L", (.190, -.300, .545), (-.50, -.80, -.25), (.30, -.10, .95), (.85, .20, .55)), **PIE("L", .170, -.110, 14, rod=(.36, -1.3, .55)), **PIE("R", .170, -.080, 14, rod=(-.40, -1.3, .55))}, {"L": POSADA, "R": SUELTA}, pelvis=(0, .165, -.470), giros={"pelvis": (14, 0, 0), "columna": (12, 0, 0), "pecho": (12, 0, 4), "cuello": (2, 0, 0), "cabeza": (4, 0, -4)}, caida="Agachado"),
}


def caidas_de(p): q = p.get("caida") or (); return q if isinstance(q, dict) else {k: 1.0 for k in ((q,) if isinstance(q, str) else q)}


def posar(r, p, clave=None, caidas=None):
    """base.posar y, con ella, la forma de la falda. caidas: {forma: cantidad}; sin él, la de la pose."""
    B.posar(r, p, clave); ra = r.pose.bones["raiz"]; c = caidas_de(p) if caidas is None else caidas
    for k in [k for k in ra.keys() if k.startswith("caida ")]:
        ra[k] = float(c.get(k[6:], 0.0))
        if clave is not None: ra.keyframe_insert(f'["{k}"]', frame=clave)
    r.update_tag(); bpy.context.view_layer.update()


def poner(r, nombre, **cara):
    import personaje
    if r.animation_data and r.animation_data.action: r.animation_data_clear()
    p = POSES[nombre]; posar(r, p); personaje.expresion(r, **cara); import utensilios; utensilios.enseñar(p.get("cosas", ())); return p


# ---- ciclos y acciones ------------------------------------------------------------------------------------------------------
ZANCADA, PASO_S = .54, .52   # metros y segundos por paso


def _pie(f):
    """Tobillo (adelanto, alto), giro del pie (+ = punta arriba) y de los dedos en la fase f; f = 0 es el talón al tocar el suelo."""
    from cabeza import curva; f = f % 1.0; Z = ZANCADA / 2; ap = np.array([(0, Z, .112, 16), (.06, Z - .064, .099, 5), (.12, Z - .130, .097, 0), (.30, Z - .324, .097, 0), (.42, -Z + .100, .110, -10), (.50, -Z + .026, .142, -27), (.58, -Z + .010, .196, -45), (.66, -Z + .100, .224, -46), (.76, -.015, .186, -20), (.86, Z - .110, .140, 5), (.94, Z + .004, .130, 16), (1.0, Z, .112, 16)]); y, z, g = (float(curva((ap[:, 0], ap[:, k]), f)) for k in (1, 2, 3)); q = math.radians(-g); dedos = 0.0
    if g < 0: z = max(z, .026 + .071 * math.cos(q) + .144 * math.sin(q)); dedos = -g * (1.0 if f < .56 else max(0.0, 1 - (f - .56) / .20))   # apoyado en la bola del pie
    if g > 0 and f < .10: z = max(z, .097 * math.cos(q) + .055 * math.sin(-q))   # talón en el suelo
    return y, z, g, dedos


def paso_caminando(f):
    """Pose de la fase f: en 0 toca el talón derecho; en 0,5, el izquierdo. Andar de hombre fuerte: hombros quietos y brazos algo separados."""
    c, gi, w = {}, {}, 2 * math.pi * f; s2 = math.cos(2 * w)
    for la, k in (("R", 0.0), ("L", .5)):
        d = sg(la); y, z, g, dd = _pie(f + k); gi[f"dedos.{la}"] = (-dd, 0, 0); c[f"ctrl pie.{la}"] = ((d * .096, .016 - y, z), (-g, 0, d * 6)); c[f"ctrl rodilla.{la}"] = ((d * .17, -1.3, .48), None); a = math.radians(21 * math.cos(w + (math.pi if la == "R" else 0)) + 4); ad = max(0, math.sin(a)); co = .520 - .050 * ad
        c[f"ctrl mano.{la}"] = ((d * (.285 - .02 * ad), .000 - co * math.sin(a), 1.348 - co * math.cos(a) - .010 * s2), ((d * -.10, -.28 - .6 * math.sin(a), -1), (d, -.22, 0))); c[f"ctrl codo.{la}"] = ((d * .52, .75, 1.0), None)
    tw = math.cos(w); return pose(c, {"L": SUELTA, "R": SUELTA}, pelvis=(.010 * math.sin(w), -.006, -.034 - .010 * s2), giros={"pelvis": (2, 0, 4 * tw), "columna": (1, 0, -3 * tw), "pecho": (2, 0, -5 * tw), "cabeza": (-2, 0, 4 * tw), **gi})


def mezcla(p, q, k):
    """Pose intermedia: k = 0 es p; k = 1, q."""
    m = lambda a, b: tuple(x * (1 - k) + y * k for x, y in zip(a, b)); o = copy.deepcopy(p if k < .5 else q); o["pelvis"] = m(p["pelvis"], q["pelvis"]); o["giros"] = {g: m(p["giros"].get(g, (0, 0, 0)), q["giros"].get(g, (0, 0, 0))) for g in {*p["giros"], *q["giros"]}}
    for n in o["ctrl"]:
        (a, u), (b, v) = p["ctrl"][n], q["ctrl"][n]; o["ctrl"][n] = (m(a, b), None if u is None else m(u, v) if isinstance(u[0], (int, float)) and isinstance(v[0], (int, float)) else tuple(m(x, y) for x, y in zip(u, v)) if not isinstance(u[0], (int, float)) and not isinstance(v[0], (int, float)) else (u if k < .5 else v))
    f = lambda a, b: tuple(m(x, y) if isinstance(x, tuple) else x * (1 - k) + y * k for x, y in zip(a, b)); o["manos"] = {la: {d: f(p["manos"][la][d], q["manos"][la][d]) for d in p["manos"][la]} for la in "LR"}; a, b = caidas_de(p), caidas_de(q); o["caida"] = {n: a.get(n, 0) * (1 - k) + b.get(n, 0) * k for n in {*a, *b}}; return o


def paso_remando(f):
    """Fase f de la boga: de 0 a 0,5 tira del remo (manos altas, pala en el agua); de 0,5 a 1 vuelve delante con las manos bajas."""
    p = mezcla(POSES["Remando: delante"], POSES["Remando: atrás"], .5 - .5 * math.cos(2 * math.pi * f)); h = .045 * math.sin(2 * math.pi * f)
    for la in "LR": (x, y, z), g = p["ctrl"][f"ctrl mano.{la}"]; p["ctrl"][f"ctrl mano.{la}"] = ((x, y, z + h), g)
    return p


def paso_recogiendo(f):
    """Fase f de cobrar la red mano sobre mano: cada mano agarra lejos, tira hacia el cuerpo, suelta y vuelve por encima."""
    p = copy.deepcopy(POSES["Recoger la red"]); lejos, cerca = np.array([.075, -.600, .700]), np.array([.150, -.300, .960])
    for la, k in (("R", 0.0), ("L", .5)):
        g = (f + k) % 1.0; tira = g < .58; t = g / .58 if tira else (g - .58) / .42; t = t * t * (3 - 2 * t); q = lejos + (cerca - lejos) * (t if tira else 1 - t); q[2] += 0 if tira else .075 * math.sin(math.pi * t); ab = 0 if tira else math.sin(math.pi * t); p["ctrl"][f"ctrl mano.{la}"] = ((sg(la) * q[0], q[1], q[2]), ((sg(la) * -.32, -.68, -.66), (sg(la) * .50, -.70, .50))); p["manos"][la] = {d: tuple((x if isinstance(x, tuple) else x * (1 - .55 * ab)) for x in v) for d, v in CUERDA.items()}
    v = math.sin(2 * math.pi * f); p["giros"] = {**p["giros"], "pecho": (10, 0, 4 + 8 * v), "columna": (12, 0, 2 + 4 * v), "cabeza": (-6, 0, -2 - 9 * v)}; return p


def _accion(r, nombre, n, paso, inicio=1, cada=1):
    r.animation_data_create(); a = bpy.data.actions.new(nombre); r.animation_data.action = a
    for i in range(0, n + 1, cada): posar(r, paso(i / n), clave=inicio + i)
    a.use_frame_range = True; a.frame_start, a.frame_end = inicio, inicio + n; return a


def _seguido(f): return f % 1.0


def caminar(r, inicio=1, vueltas=1, fps=24, avanza=False, nombre="Caminar"):
    """Ciclo de dos pasos; sin «avanza» camina en el sitio y cierra. Devuelve el último fotograma."""
    n = round(2 * PASO_S * fps); a = _accion(r, nombre, n * vueltas, lambda f: paso_caminando(_seguido(f * vueltas)), inicio); a.use_cyclic = not avanza
    if avanza:
        for i in (0, n * vueltas): r.location.y = -ZANCADA * 2 * i / n; r.keyframe_insert("location", index=1, frame=inicio + i)
        from bpy_extras.anim_utils import action_ensure_channelbag_for_slot as bolsa
        for c in bolsa(a, r.animation_data.action_slot).fcurves:
            if c.data_path == "location":
                for k in c.keyframe_points: k.interpolation = "LINEAR"
    return inicio + n * vueltas


def remar(r, inicio=1, fps=24, segundos=2.4): n = round(segundos * fps); _accion(r, "Remar", n, paso_remando, inicio, 2).use_cyclic = True; return inicio + n


def recoger(r, inicio=1, fps=24, segundos=2.0): n = round(segundos * fps); _accion(r, "Recoger la red (ciclo)", n, paso_recogiendo, inicio, 2).use_cyclic = True; return inicio + n


LANCE = ((0, "Echar la red: impulso", 0), (10, "Echar la red: impulso", 0), (22, "Echar la red", 1), (44, "Echar la red", 1))   # fotograma, pose y vuelo de la red


def echar(r, inicio=1):
    """Coge impulso, lanza y sigue la red con las manos; anima también la forma de la red si está en la escena."""
    def paso(f):
        x = f * LANCE[-1][0]; i = next(i for i in range(len(LANCE) - 1) if x <= LANCE[i + 1][0]); (a, p, _), (b, q, _) = LANCE[i:i + 2]; t = (x - a) / (b - a); return mezcla(POSES[p], POSES[q], t * t * (3 - 2 * t))
    a = _accion(r, "Echar la red (lance)", LANCE[-1][0], paso, inicio)
    for n in ("Red", "Cabo de la red"):
        o = bpy.data.objects.get(n)
        if o:
            for f, v in ((0, 0), (11, 0), (28, 1)):
                for k, w in (("en las manos", 1 - v), ("en el aire", v)): b = o.data.shape_keys.key_blocks[k]; b.value = w; b.keyframe_insert("value", frame=inicio + f)
    return inicio + LANCE[-1][0]


def biblioteca(r):
    """Una acción por pose y por ciclo, marcadas como assets."""
    r.animation_data_create()
    for n, p in POSES.items(): a = bpy.data.actions.new(n); r.animation_data.action = a; posar(r, p, clave=1); a.asset_mark(); a.asset_data.description = f"Pose de hombre del pueblo: {n}"; a.use_fake_user = True
    for f, d in ((caminar, "Ciclo de caminar en el sitio"), (remar, "Ciclo de boga, sentado"), (recoger, "Ciclo de cobrar la red mano sobre mano"), (echar, "Lance de la red")): f(r); a = r.animation_data.action; a.asset_mark(); a.asset_data.description = d; a.use_fake_user = True
    r.animation_data.action = None
    for n in ("Red", "Cabo de la red"):
        o = bpy.data.objects.get(n)
        if o and o.data.shape_keys.animation_data: a = o.data.shape_keys.animation_data.action; a.name = f"{n}: lance"; a.use_fake_user = True; o.data.shape_keys.animation_data.action = None
