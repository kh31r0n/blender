# Ayudas para construir nodos de shader (sin depender del agente de comic).
import bpy

class Nodos:
    def __init__(self, nt, x=0, y=0):
        self.nt = nt; self.x = x; self.y = y

    def n(self, tipo, x=None, y=None, **props):
        nd = self.nt.nodes.new(tipo)
        nd.location = (self.x if x is None else x, self.y if y is None else y)
        for k, v in props.items():
            if k in ("name", "label"): setattr(nd, k, v)
            else: setattr(nd, k, v)
        return nd

    def L(self, a, b):
        self.nt.links.new(a, b)

    def valor(self, nombre, v, x, y):
        nd = self.nt.nodes.get(nombre)
        if nd is None:
            nd = self.n('ShaderNodeValue', x, y, name=nombre, label=nombre); nd.outputs[0].default_value = v
        return nd.outputs[0]

    def m(self, op, a, b=None, x=None, y=None):
        """Nodo Math: a y b pueden ser sockets o numeros."""
        nd = self.n('ShaderNodeMath', x, y, operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): self.L(v, nd.inputs[i])
            else: nd.inputs[i].default_value = float(v)
        self.x += 40
        return nd.outputs[0]

def imagen(ruta, colorspace='sRGB', alpha='STRAIGHT'):
    im = bpy.data.images.load(ruta, check_existing=True)
    im.colorspace_settings.name = colorspace; im.alpha_mode = alpha
    return im

def entrada_enlazada(sock):
    return sock.links[0].from_socket if sock.is_linked else None
