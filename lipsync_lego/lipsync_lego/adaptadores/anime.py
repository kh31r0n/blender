# ADAPTADOR ANIME: personajes 3D de estilo anime del proyecto (Jesus_anime_v*, Antagonista*, Ejemplo_marino y
# variantes). Controla las propiedades personalizadas del hueso `cabeza` del esqueleto:
#   - Boca / visemas: boca_A, boca_E, boca_O, boca_U, sonrisa, tristeza (y media_sonrisa si existe)
#   - Ojos y mirada:  parpadeo, ojos_alegres, ojos_abiertos, mirada_x, mirada_y
#   - Cejas:          cejas_arriba, cejas_compasion, cejas_firmes (y entrecejo si existe)
# Todas las claves se escriben de forma no destructiva en el channelbag de la accion activa del esqueleto.
import bpy
from . import Adaptador, VISEMAS, emocion_en, evaluar_actuacion
from .. import claves as CL

PROPS_MINIMAS = ("boca_A", "boca_E", "boca_O", "boca_U", "parpadeo", "mirada_x")
PROPS_BOCA = ("boca_A", "boca_E", "boca_O", "boca_U", "sonrisa", "media_sonrisa", "tristeza")
PROPS_CARA = ("parpadeo", "ojos_alegres", "ojos_abiertos", "mirada_x", "mirada_y",
              "cejas_arriba", "cejas_compasion", "cejas_firmes", "entrecejo")
PROPS_TODAS = PROPS_CARA + PROPS_BOCA

# Mapeo de los 10 visemas del espanol a (boca_A, boca_E, boca_O, boca_U, extra_sonrisa)
MAPA_VISEMAS = {
    "reposo": (0.00, 0.00, 0.00, 0.00, 0.00),
    "MBP":    (0.00, 0.00, 0.00, 0.00, 0.00),
    "FV":     (0.00, 0.35, 0.00, 0.28, 0.00),
    "A":      (1.00, 0.00, 0.00, 0.00, 0.00),
    "E":      (0.00, 1.00, 0.00, 0.00, 0.00),
    "I":      (0.00, 0.72, 0.00, 0.00, 0.35),
    "O":      (0.00, 0.00, 1.00, 0.00, 0.00),
    "U":      (0.00, 0.00, 0.00, 1.00, 0.00),
    "L":      (0.42, 0.35, 0.00, 0.00, 0.00),
    "C":      (0.00, 0.55, 0.00, 0.00, 0.12),
}

# Cejas del catalogo (11 estilos) -> (cejas_arriba, cejas_compasion, cejas_firmes, entrecejo)
MAPA_CEJAS = {
    "neutras":      (0.00, 0.00, 0.00, 0.00),
    "alegres":      (0.45, 0.00, 0.00, 0.00),
    "tristes":      (0.00, 0.85, 0.00, 0.20),
    "enfadadas":    (0.00, 0.00, 0.85, 0.75),
    "sorprendidas": (1.00, 0.00, 0.00, 0.00),
    "preocupadas":  (0.20, 0.75, 0.00, 0.30),
    "escepticas":   (0.35, 0.00, 0.35, 0.30),
    "furia":        (0.00, 0.00, 1.00, 1.00),
    "bajas_serias": (0.00, 0.00, 0.55, 0.35),
    "altas_suaves": (0.55, 0.00, 0.00, 0.00),
    "contraidas":   (0.00, 0.50, 0.60, 0.85),
}

# Ojos del catalogo (12 estilos) -> (parpadeo, ojos_alegres, ojos_abiertos)
MAPA_OJOS = {
    "normales":   (0.00, 0.00, 0.00),
    "cerrados":   (1.00, 0.00, 0.00),
    "felices":    (0.00, 1.00, 0.00),
    "grandes":    (0.00, 0.00, 1.00),
    "entornados": (0.42, 0.00, 0.00),
    "medio":      (0.35, 0.00, 0.00),
    "cansados":   (0.55, 0.00, 0.00),
    "apretados":  (1.00, 0.25, 0.00),
    "brillantes": (0.00, 0.35, 0.55),
    "pequenos":   (0.00, 0.00, 0.85),
    "guino":      (0.65, 0.45, 0.00),
    "furia":      (0.28, 0.00, 0.15),
}

# Bocas estaticas del catalogo (27 estilos) -> (sonrisa, media_sonrisa, tristeza, boca_A, boca_E, boca_O, boca_U)
MAPA_BOCAS = {
    "neutral_cerrada":   (0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    "neutral_media":     (0.00, 0.00, 0.00, 0.35, 0.25, 0.00, 0.00),
    "neutral_abierta":   (0.00, 0.00, 0.00, 0.85, 0.00, 0.00, 0.00),
    "sonrisa_cerrada":   (0.85, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    "sonrisa_media":     (0.65, 0.00, 0.00, 0.25, 0.35, 0.00, 0.00),
    "sonrisa_abierta":   (0.75, 0.00, 0.00, 0.70, 0.20, 0.00, 0.00),
    "triste_cerrada":    (0.00, 0.00, 0.90, 0.00, 0.00, 0.00, 0.00),
    "triste_media":      (0.00, 0.00, 0.75, 0.25, 0.20, 0.00, 0.00),
    "triste_abierta":    (0.00, 0.00, 0.75, 0.75, 0.00, 0.00, 0.00),
    "enfado_cerrada":    (0.00, 0.00, 0.60, 0.00, 0.00, 0.00, 0.00),
    "enfado_media":      (0.00, 0.00, 0.45, 0.25, 0.35, 0.00, 0.00),
    "enfado_abierta":    (0.00, 0.00, 0.45, 0.85, 0.00, 0.00, 0.00),
    "o_pequena":         (0.00, 0.00, 0.00, 0.00, 0.00, 0.25, 0.75),
    "o_media":           (0.00, 0.00, 0.00, 0.00, 0.00, 0.65, 0.20),
    "o_grande":          (0.00, 0.00, 0.00, 0.25, 0.00, 0.95, 0.00),
    "sonrisa_ladeada":   (0.20, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    "ondulada":          (0.00, 0.00, 0.55, 0.00, 0.20, 0.00, 0.20),
    "risa_abierta":      (1.00, 0.00, 0.00, 0.90, 0.15, 0.00, 0.00),
    "dientes_apretados": (0.00, 0.00, 0.35, 0.00, 0.70, 0.00, 0.00),
    "puchero":           (0.00, 0.00, 0.85, 0.00, 0.00, 0.00, 0.35),
    "llanto_abierto":    (0.00, 0.00, 1.00, 0.85, 0.00, 0.00, 0.00),
    "mueca_asco":        (0.00, 0.00, 0.75, 0.00, 0.30, 0.00, 0.00),
    "recta_seria":       (0.00, 0.00, 0.20, 0.00, 0.00, 0.00, 0.00),
    "suspiro":           (0.00, 0.00, 0.25, 0.00, 0.00, 0.35, 0.30),
    "sonrisa_tierna":    (0.65, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    "sonrisa_izquierda": (0.15, 0.85, 0.00, 0.00, 0.00, 0.00, 0.00),
    "lengua_fuera":      (0.55, 0.00, 0.00, 0.55, 0.25, 0.00, 0.00),
}

# Tono base de boca (sonrisa, media_sonrisa, tristeza) por familia de visema cuando el personaje habla
TONO_EMOCION = {
    "alegre":      (0.55, 0.00, 0.00),
    "emocionado":  (0.65, 0.00, 0.00),
    "risa":        (0.85, 0.00, 0.00),
    "ternura":     (0.45, 0.00, 0.00),
    "misterioso":  (0.15, 0.70, 0.00),
    "triste":      (0.00, 0.00, 0.65),
    "llanto":      (0.00, 0.00, 0.85),
    "asustado":    (0.00, 0.00, 0.55),
    "enfadado":    (0.00, 0.00, 0.45),
    "furia":       (0.00, 0.00, 0.60),
    "asco":        (0.00, 0.00, 0.55),
    "serio":       (0.00, 0.00, 0.15),
    "cansado":     (0.00, 0.00, 0.20),
}


def esqueleto_anime(ob):
    """Encuentra el Armature con hueso `cabeza` y propiedades faciales anime a partir del objeto o sus padres."""
    if ob is None: return None
    cands = []
    if ob.type == 'ARMATURE': cands.append(ob)
    arm_mod = ob.find_armature() if hasattr(ob, "find_armature") else None
    if arm_mod is not None: cands.append(arm_mod)
    cur = ob.parent
    while cur is not None:
        if cur.type == 'ARMATURE': cands.append(cur)
        cur = cur.parent
    for arm in cands:
        pb = arm.pose.bones.get("cabeza") if arm.pose else None
        if pb is not None and all(k in pb.keys() for k in PROPS_MINIMAS):
            return arm
    return None


def _ruta(prop):
    return f'pose.bones["cabeza"]["{prop}"]'


def _rasgos_a_props(rasgos, disponibles, tocar_boca=True):
    """Convierte un dict de rasgos del catalogo a {prop_cabeza: valor_float}."""
    ci = MAPA_CEJAS.get(rasgos.get("ceja_izq", "neutras"), (0.0, 0.0, 0.0, 0.0))
    cd = MAPA_CEJAS.get(rasgos.get("ceja_der", "neutras"), (0.0, 0.0, 0.0, 0.0))
    oi = MAPA_OJOS.get(rasgos.get("ojo_izq", "normales"), (0.0, 0.0, 0.0))
    od = MAPA_OJOS.get(rasgos.get("ojo_der", "normales"), (0.0, 0.0, 0.0))

    out = {
        "cejas_arriba":    0.5 * (ci[0] + cd[0]),
        "cejas_compasion": 0.5 * (ci[1] + cd[1]),
        "cejas_firmes":    0.5 * (ci[2] + cd[2]),
        "entrecejo":       0.5 * (ci[3] + cd[3]),
        "parpadeo":        max(oi[0], od[0]) if (oi[0] >= 0.99 or od[0] >= 0.99) else 0.5 * (oi[0] + od[0]),
        "ojos_alegres":    0.5 * (oi[1] + od[1]),
        "ojos_abiertos":   0.5 * (oi[2] + od[2]),
        "mirada_x":        float(max(-1.0, min(1.0, rasgos.get("mirada_x", 0.0)))),
        "mirada_y":        float(max(-1.0, min(1.0, rasgos.get("mirada_y", 0.0)))),
    }
    if tocar_boca:
        b = MAPA_BOCAS.get(rasgos.get("boca", "neutral_cerrada"), (0.0,) * 7)
        sonrisa = b[0]
        if "media_sonrisa" not in disponibles and b[1] > 0.0:
            sonrisa = max(sonrisa, b[1] * 0.55)
        out.update({
            "sonrisa":       sonrisa,
            "media_sonrisa": b[1],
            "tristeza":      b[2],
            "boca_A":        b[3],
            "boca_E":        b[4],
            "boca_O":        b[5],
            "boca_U":        b[6],
        })
    return {k: round(float(v), 4) for k, v in out.items() if k in disponibles}


def _visema_a_boca(visema, familia_emocion, disponibles, intensidad=1.0):
    """Convierte un visema + familia emocional + intensidad de voz (0.45..1.40) a propiedades de boca.
    Con intensidad > 1.05 (grito) abre mucho mas boca_A / boca_O y da un plus de apertura a vocales/medias."""
    va, ve, vo, vu, extra_son = MAPA_VISEMAS.get(visema, MAPA_VISEMAS["reposo"])
    son, mson, tris = TONO_EMOCION.get(familia_emocion, (0.0, 0.0, 0.0))
    inten = max(0.35, min(1.45, float(intensidad)))
    if visema == "MBP":
        son *= 0.25; mson *= 0.25; tris *= 0.40
    elif visema != "reposo":
        va = min(1.40, va * inten)
        ve = min(1.00, ve * inten)
        vo = min(1.30, vo * inten)
        vu = min(1.00, vu * inten)
        if inten > 1.05 and visema in ("A", "E", "O", "L", "C"):
            va = min(1.40, va + 0.30 * (inten - 1.0))
        son = max(son * 0.55, extra_son)
        mson *= 0.35
        tris *= 0.55
    if "media_sonrisa" not in disponibles and mson > 0.0:
        son = max(son, mson * 0.55)
    out = {
        "boca_A":        va,
        "boca_E":        ve,
        "boca_O":        vo,
        "boca_U":        vu,
        "sonrisa":       son,
        "media_sonrisa": mson,
        "tristeza":      tris,
    }
    return {k: round(float(v), 4) for k, v in out.items() if k in disponibles}


class Anime(Adaptador):
    id = "anime"
    etiqueta = "Personaje anime (esqueleto con propiedades faciales en «cabeza»)"
    usa_emocion = True
    usa_expresion = True

    @classmethod
    def detectar(cls, ob):
        return esqueleto_anime(ob) is not None

    def arm(self):
        a = esqueleto_anime(self.ob)
        if a is None:
            raise ValueError(f"{self.ob.name}: no encuentro un esqueleto anime con propiedades faciales en «cabeza»")
        return a

    def _disponibles(self, a):
        pb = a.pose.bones["cabeza"]
        return [k for k in PROPS_TODAS if k in pb.keys()]

    def preparar(self):
        a = self.arm()
        disp = self._disponibles(a)
        # Permitir apertura exagerada en gritos (> 1.0) en las mallas ligadas al esqueleto
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.data.shape_keys: continue
            if o.find_armature() != a and o.parent != a: continue
            for k in ("boca_A", "boca_O"):
                kb = o.data.shape_keys.key_blocks.get(k)
                if kb is not None and kb.slider_max < 1.45:
                    kb.slider_max = 1.45
        return dict(esqueleto=a.name, propiedades=disp)

    def poner_expresion(self, rasgos, fotograma=None, tocar_boca=True):
        a = self.arm()
        pb = a.pose.bones["cabeza"]
        disp = set(self._disponibles(a))
        vals = _rasgos_a_props(rasgos, disp, tocar_boca=tocar_boca)
        for k, v in vals.items():
            pb[k] = float(v)
            if fotograma is not None:
                CL.poner_tramo(a, _ruta(k), 0, [(fotograma, v)], fotograma, fotograma, restaurar=False)
        a.update_tag()
        return dict(esqueleto=a.name, propiedades=len(vals))

    def aplicar_actuacion(self, muestras, f0, f1, tocar_boca=True):
        a = self.arm()
        disp = set(self._disponibles(a))
        series = {}
        for f, r in muestras:
            for k, v in _rasgos_a_props(r, disp, tocar_boca=tocar_boca).items():
                series.setdefault(k, []).append((f, v))
        n = 0
        for k, pts in series.items():
            fc = CL.poner_tramo(a, _ruta(k), 0, pts, f0, f1, defecto=0.0)
            n += len(fc.keyframe_points)
        return dict(esqueleto=a.name, claves=n)

    def quitar_actuacion(self, f0=None, f1=None, tocar_boca=True):
        a = esqueleto_anime(self.ob)
        if a is None: return
        disp = set(self._disponibles(a))
        props = [k for k in (PROPS_TODAS if tocar_boca else PROPS_CARA) if k in disp]
        for k in props:
            if f0 is None: CL.quitar_curva(a, _ruta(k))
            else: CL.quitar_tramo(a, _ruta(k), 0, f0, f1)

    def aplicar(self, pista, emociones, f0, f1):
        a = self.arm()
        disp = set(self._disponibles(a))
        emo_def = self.aj.get("emocion", "neutral")
        intens_map = self.aj.get("intensidades") or {}
        esc_inten = float(self.aj.get("intensidad", 1.0))

        # 1. Visemas de boca modulados por volumen / grito
        series_boca = {}
        for f, v in pista:
            emo = emocion_en(emociones, f, emo_def)
            inten = float(intens_map.get(f, 1.0)) * esc_inten
            for k, val in _visema_a_boca(v, emo, disp, intensidad=inten).items():
                series_boca.setdefault(k, []).append((f, val))
        n_claves = 0
        for k, pts in series_boca.items():
            fc = CL.poner_tramo(a, _ruta(k), 0, pts, f0, f1, defecto=0.0)
            n_claves += len(fc.keyframe_points)

        # 2. Expresion facial integrada (ojos, cejas, mirada y parpadeo) sin pisar la boca
        if self.aj.get("animar_cara", True):
            tramos = [(f0, emo_def)] + [(tf, te) for tf, te in (emociones or [])]
            muestras = evaluar_actuacion(
                f0, f1, tramos=tramos, defecto=emo_def,
                fps=float(self.aj.get("fps", 24.0)),
                en_dos=bool(self.aj.get("en_dos", True)),
                paridad=self.aj.get("paridad", "impar"),
                parpadeo=bool(self.aj.get("parpadeo", True)),
                mirada_auto=bool(self.aj.get("mirada_auto", False)),
                semilla=abs(hash(a.name)) % 10000,
            )
            inf_cara = self.aplicar_actuacion(muestras, f0, f1, tocar_boca=False)
            n_claves += inf_cara.get("claves", 0)

        return dict(esqueleto=a.name, claves=n_claves)

    def quitar(self, f0=None, f1=None):
        self.quitar_actuacion(f0, f1, tocar_boca=True)

    def info(self):
        a = esqueleto_anime(self.ob)
        if a is None: return {}
        return dict(esqueleto=a.name, propiedades=self._disponibles(a))
