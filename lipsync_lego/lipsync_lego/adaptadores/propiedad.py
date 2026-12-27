# PROPIEDAD: cualquier ruta de datos numerica con un valor por visema (por defecto, su indice en VISEMAS: reposo = 0).
# Sirve para mover un rig con drivers, un nodo Value de un material, una propiedad propia…
#   ajustes: id ("OBJECT" | "MATERIAL" | "NODETREE" | "KEY"…, por defecto el objeto), nombre_id, ruta, indice, mapa
import bpy
from . import Adaptador, VISEMAS
from .. import claves as CL

COLECCIONES = {"OBJECT": "objects", "MATERIAL": "materials", "NODETREE": "node_groups", "KEY": "shape_keys",
               "ARMATURE": "armatures", "MESH": "meshes", "SCENE": "scenes"}

class Propiedad(Adaptador):
    id = "propiedad"
    etiqueta = "Propiedad (ruta de datos con un valor por visema)"

    @classmethod
    def detectar(cls, ob):
        return ob is not None and "lipsync_visema" in ob.keys()          # propiedad propia en el objeto

    def destino(self):
        tipo = self.aj.get("id", "OBJECT"); nombre = self.aj.get("nombre_id")
        if tipo == "OBJECT" and not nombre: id_ = self.ob
        elif tipo == "MATERIAL_ACTIVO": id_ = self.ob.active_material.node_tree
        else: id_ = getattr(bpy.data, COLECCIONES[tipo])[nombre]
        ruta = self.aj.get("ruta") or '["lipsync_visema"]'
        return id_, ruta, int(self.aj.get("indice", 0))

    def valor(self, v):
        mapa = self.aj.get("mapa") or {}
        return float(mapa.get(v, VISEMAS.index(v)))

    def preparar(self):
        id_, ruta, i = self.destino()
        if ruta == '["lipsync_visema"]' and "lipsync_visema" not in id_.keys(): id_["lipsync_visema"] = 0.0
        id_.path_resolve(ruta)                         # error claro si la ruta no existe
        return dict(id=id_.name, ruta=ruta)

    def aplicar(self, pista, emociones, f0, f1):
        self.preparar(); id_, ruta, i = self.destino()
        CL.poner_tramo(id_, ruta, i, [(f, self.valor(v)) for f, v in pista], f0, f1)
        return dict(claves=len(pista))

    def quitar(self, f0=None, f1=None):
        id_, ruta, i = self.destino()
        if f0 is None: CL.quitar_curva(id_, ruta, i)
        else: CL.quitar_tramo(id_, ruta, i, f0, f1)
