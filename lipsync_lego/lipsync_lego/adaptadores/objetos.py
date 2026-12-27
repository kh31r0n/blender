# OBJETOS DE RECAMBIO: un objeto por boca (bocas 3D o planos con la boca pintada), hijos del objeto elegido o en una
# coleccion. Se reconocen por el sufijo del nombre (boca_A, boca.MBP, mouth_reposo…). Solo se ve el de la boca activa
# (claves de hide_render y hide_viewport).
from . import Adaptador, VISEMAS
from .shape_keys import ALIAS
from .. import claves as CL

def _visema_de_nombre(nombre):
    n = nombre.lower().replace(".", "_").replace("-", "_")
    for v, alias in ALIAS.items():
        for a in [v.lower()] + alias:
            if n.endswith("_" + a): return v
    return None

def candidatos(ob, coleccion=None, hermanos=False):
    """Objetos boca_<visema>: los de la coleccion, o los hijos de ob (y, si hermanos, los de su coleccion)."""
    obs = list(coleccion.all_objects) if coleccion is not None else (list(ob.children) if ob else [])
    if hermanos and ob is not None and coleccion is None and not obs and ob.users_collection:
        obs = [o for o in ob.users_collection[0].objects if o != ob]
    out = {}
    for o in obs:
        v = _visema_de_nombre(o.name)
        if v and v not in out: out[v] = o
    return out

class Objetos(Adaptador):
    id = "objetos"
    etiqueta = "Objetos de recambio (uno por boca)"

    @classmethod
    def detectar(cls, ob): return len(candidatos(ob)) >= 4

    def mapa(self):
        import bpy
        col = bpy.data.collections.get(self.aj["coleccion"]) if self.aj.get("coleccion") else None
        return candidatos(self.ob, col, hermanos=True)

    def preparar(self):
        m = self.mapa()
        if not m: raise ValueError(f"{self.ob.name}: no encuentro objetos boca_<visema>")
        return dict(mapa={v: o.name for v, o in m.items()}, faltan=[v for v in VISEMAS if v not in m])

    def aplicar(self, pista, emociones, f0, f1):
        m = self.mapa()
        for v, o in m.items():
            claves = [(f, 0.0 if vv == v or (vv not in m and v == "reposo") else 1.0) for f, vv in pista]
            for prop in ("hide_render", "hide_viewport"):
                CL.poner_tramo(o, prop, 0, claves, f0, f1, defecto=0.0 if v == "reposo" else 1.0)
        return dict(claves=len(pista), objetos=len(m))

    def quitar(self, f0=None, f1=None):
        for v, o in self.mapa().items():
            for prop in ("hide_render", "hide_viewport"):
                if f0 is None: CL.quitar_curva(o, prop)
                else: CL.quitar_tramo(o, prop, 0, f0, f1)
