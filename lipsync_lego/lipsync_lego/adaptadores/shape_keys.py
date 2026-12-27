# SHAPE KEYS: una shape key por visema (valor 1 la activa, 0 las demas). Reconoce nombres propios (A, MBP, reposo…),
# los de Preston Blair y los de Oculus/ARKit (viseme_aa, viseme_PP…). 'suave' (fotogramas) anade transiciones.
from . import Adaptador, VISEMAS
from .. import claves as CL

ALIAS = {
    "reposo": ["reposo", "rest", "x", "sil", "viseme_sil", "neutral", "cerrada"],
    "MBP": ["mbp", "m", "pp", "viseme_pp", "b_m_p", "mbp_closed"],
    "FV": ["fv", "f", "ff", "viseme_ff", "f_v"],
    "A": ["a", "aa", "ai", "viseme_aa", "ah"],
    "E": ["e", "eh", "viseme_e"],
    "I": ["i", "ih", "ee", "viseme_i"],
    "O": ["o", "oh", "viseme_o"],
    "U": ["u", "ou", "uw", "wq", "w", "viseme_u"],
    "L": ["l", "dd", "nn", "th", "viseme_dd", "viseme_nn", "viseme_th", "viseme_rr", "l_d_t"],
    "C": ["c", "s", "ss", "ch", "kk", "etc", "viseme_ss", "viseme_ch", "viseme_kk", "cdgk", "s_z"],
}

def _claves(ob):
    sk = getattr(getattr(ob, "data", None), "shape_keys", None)
    return sk if sk and len(sk.key_blocks) > 1 else None

def mapa_auto(ob):
    """{visema: nombre de la shape key} por nombres; las que falten quedan fuera."""
    sk = _claves(ob)
    if not sk: return {}
    nombres = {kb.name.lower().replace(" ", "_").replace(".", "_"): kb.name for kb in sk.key_blocks[1:]}
    out = {}
    for v, alias in ALIAS.items():
        for a in [v.lower()] + alias:
            if a in nombres: out[v] = nombres[a]; break
            for n, real in nombres.items():                # sufijos tipo boca_A, mouth-MBP
                if n.endswith("_" + a) or n.endswith("-" + a): out[v] = real; break
            if v in out: break
    return out

def P(nombre): return f'key_blocks["{nombre}"].value'

class ShapeKeys(Adaptador):
    id = "shape_keys"
    etiqueta = "Shape keys (una por visema)"

    @classmethod
    def detectar(cls, ob):
        return ob is not None and ob.type == 'MESH' and len(mapa_auto(ob)) >= 4

    def mapa(self):
        m = dict(mapa_auto(self.ob)); m.update(self.aj.get("mapa") or {})
        return {v: n for v, n in m.items() if n}

    def preparar(self):
        m = self.mapa()
        if not m: raise ValueError(f"{self.ob.name}: no encuentro shape keys de visemas")
        return dict(mapa=m, faltan=[v for v in VISEMAS if v not in m])

    def aplicar(self, pista, emociones, f0, f1):
        sk = _claves(self.ob); m = self.mapa(); suave = int(self.aj.get("suave", 0))
        usadas = sorted(set(m.values()))
        for nombre in usadas:
            claves = []
            for i, (f, v) in enumerate(pista):
                val = 1.0 if m.get(v) == nombre else 0.0
                if suave and i > 0:
                    prev = 1.0 if m.get(pista[i - 1][1]) == nombre else 0.0
                    if prev != val: claves.append((f - suave, prev))
                claves.append((f, val))
            CL.poner_tramo(sk, P(nombre), 0, claves, f0, f1, interp='LINEAR' if suave else 'CONSTANT')
        return dict(claves=len(pista), shape_keys=usadas)

    def quitar(self, f0=None, f1=None):
        sk = _claves(self.ob)
        if not sk: return
        for nombre in set(self.mapa().values()):
            if f0 is None: CL.quitar_curva(sk, P(nombre))
            else: CL.quitar_tramo(sk, P(nombre), 0, f0, f1)
