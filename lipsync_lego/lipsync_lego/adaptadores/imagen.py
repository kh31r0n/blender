# IMAGEN: una secuencia de imagenes (o un video) con una boca por imagen, en un nodo Image Texture de un material
# del objeto. Se fija la duracion de la secuencia a 1 y se anima frame_offset: imagen = 1 + offset.
# Orden por defecto: el de VISEMAS (reposo = imagen 1); 'mapa' {visema: numero de imagen} lo cambia.
from . import Adaptador, VISEMAS
from .. import claves as CL

def nodo_secuencia(ob, nombre=None):
    for s in getattr(ob, "material_slots", []):
        m = s.material
        if not m or not m.node_tree: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image and n.image.source in ('SEQUENCE', 'MOVIE') and (nombre is None or n.name == nombre):
                return m, n
    return None, None

class Imagen(Adaptador):
    id = "imagen"
    etiqueta = "Secuencia de imágenes (una boca por imagen)"

    @classmethod
    def detectar(cls, ob):
        return nodo_secuencia(ob)[1] is not None

    def nodo(self):
        m, n = nodo_secuencia(self.ob, self.aj.get("nodo"))
        if n is None: raise ValueError(f"{self.ob.name}: no hay un nodo Image Texture con secuencia o video")
        return m, n

    def preparar(self):
        m, n = self.nodo(); iu = n.image_user
        iu.frame_start = 1; iu.frame_duration = 1; iu.use_cyclic = False; iu.use_auto_refresh = True
        return dict(material=m.name, nodo=n.name)

    def numero(self, v):
        mapa = self.aj.get("mapa") or {}
        return int(mapa.get(v, VISEMAS.index(v) + 1))

    def aplicar(self, pista, emociones, f0, f1):
        m, n = self.nodo(); self.preparar()
        ruta = f'nodes["{n.name}"].image_user.frame_offset'
        CL.poner_tramo(m.node_tree, ruta, 0, [(f, self.numero(v) - 1) for f, v in pista], f0, f1)
        return dict(claves=len(pista))

    def quitar(self, f0=None, f1=None):
        m, n = nodo_secuencia(self.ob, self.aj.get("nodo"))
        if n is None: return
        ruta = f'nodes["{n.name}"].image_user.frame_offset'
        if f0 is None: CL.quitar_curva(m.node_tree, ruta)
        else: CL.quitar_tramo(m.node_tree, ruta, 0, f0, f1)
