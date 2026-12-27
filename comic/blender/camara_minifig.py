# CAMARA A ESCALA DE MINIFIGURA (estilo parabola): planos, movimientos y enfoque "de foto macro", en dos.
# - La escena esta a escala x100 (una minifigura mide 4 BU): la profundidad de campo de una foto macro real se consigue
#   con f-stop real / 100 (comprobado en la fase A4: f/5,6 -> 0.056 en primeros planos).
# - Cuadro vertical 9:16 con el sensor de 36 mm en vertical: la distancia sale del alto visible (alto * lente / 36).
# - 'mira_z' pone el objetivo en la mitad de arriba del cuadro: abajo quedan los subtitulos (centro a 0,70 del alto).
# - Azimut como en minifig.camara: 0 = camara en -Y mirando hacia +Y. Una figura con yaw psi mira a (sin psi, -cos psi):
#   la camara en psi + 25 la ve de tres cuartos desde su izquierda (el cayado, en la derecha, queda detras).
import math
from mathutils import Vector, Euler

SENSOR = 36.0
OJOS = 3.35                       # BU sobre los pies
PLANOS = {   # alto visible (BU), lente, altura de la camara sobre el suelo del objetivo, f-stop, altura del punto de mira
    # f-stop: a 5-10 BU (5-10 cm reales) la cara mide ~0,4 BU de fondo; por debajo de ~0.12 solo queda nitida una lamina
    "general": dict(alto=14.0, lente=35, cam_z=4.6, fstop=0.40, mira_z=2.0),
    "conjunto": dict(alto=6.5, lente=50, cam_z=3.1, fstop=0.28, mira_z=2.6),
    "medio": dict(alto=2.9, lente=85, cam_z=3.35, fstop=0.13, mira_z=3.0),        # de la cintura arriba
    "primer_plano": dict(alto=1.9, lente=100, cam_z=3.4, fstop=0.16, mira_z=3.05), # la cara (boca a ~0,45 del alto)
    "detalle": dict(alto=1.4, lente=100, cam_z=1.7, fstop=0.12, mira_z=1.0),
    "subjetivo": dict(alto=6.0, lente=45, cam_z=OJOS, fstop=1.0, mira_z=2.6),   # foco profundo: la mesa nitida
}
RELLENO = {"general": 0.0, "conjunto": 260.0, "medio": 360.0, "primer_plano": 260.0, "detalle": 160.0, "subjetivo": 300.0}

def suave(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)

def distancia(alto, lente): return alto * lente / SENSOR

def pose(objetivo, suelo_obj, plano, az, alto=None, suelo=None, extra_alto=0.0, mult=1.0, mira_z=None):
    """(posicion, punto de mira, lente) de la camara para un objetivo (x, y) con su suelo z. 'suelo(x, y)' evita que la
    camara quede dentro de una loma."""
    P = PLANOS[plano]; alto = (alto or P["alto"]) * mult
    d = distancia(alto, P["lente"]); a = math.radians(az)
    x, y = objetivo[0] + d * math.sin(a), objetivo[1] - d * math.cos(a)
    z = suelo_obj + P["cam_z"] * (alto / P["alto"]) ** 0.5 + extra_alto
    if suelo: z = max(z, suelo(x, y) + 0.9)
    mira = Vector((objetivo[0], objetivo[1], suelo_obj + (mira_z if mira_z is not None else P["mira_z"])))
    return Vector((x, y, z)), mira, P["lente"]

def euler_hacia(cam, mira, prev=None):
    q = (mira - cam).to_track_quat('-Z', 'Y')
    return q.to_euler('XYZ', prev) if prev is not None else q.to_euler('XYZ')

def preparar(cam_ob):
    cd = cam_ob.data; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = SENSOR; cd.sensor_width = SENSOR
    cd.clip_start = 0.05; cd.clip_end = 600.0; cd.dof.use_dof = True
    return cam_ob

def claves_camara(cl, cam, f, pos, mira, lente, fstop, foco, prev=None):
    """Una pose de camara en el fotograma f (CONSTANT: en dos). Devuelve el euler para encadenar sin saltos."""
    e = euler_hacia(pos, mira, prev)
    for i in range(3):
        cl.put(cam, "location", i, f, pos[i]); cl.put(cam, "rotation_euler", i, f, e[i])
    cl.put(cam.data, "lens", 0, f, lente); cl.put(cam.data, "dof.aperture_fstop", 0, f, fstop)
    cl.put(cam.data, "dof.focus_distance", 0, f, max(0.2, (pos - foco).length))
    return e

def movimiento(mov, u, d):
    """Modificadores del plano a lo largo de la escena (u 0..1): mult de distancia, giro de azimut y subida de grua."""
    k = suave(u)
    if mov == "acercar": return dict(mult=1.14 - 0.24 * k, daz=0.0, sube=0.0)
    if mov == "alejar": return dict(mult=0.90 + 0.24 * k, daz=0.0, sube=0.0)
    if mov == "paneo": return dict(mult=1.0, daz=-9.0 + 18.0 * k, sube=0.0)
    if mov == "grua": return dict(mult=1.0 + 0.08 * k, daz=0.0, sube=0.30 * d * k)
    return dict(mult=1.0 + 0.012 * k, daz=0.6 * k, sube=0.0)      # fijo y seguir: deriva minima (no se ve quieta del todo)
