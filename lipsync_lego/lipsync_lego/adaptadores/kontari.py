# ADAPTADOR KONTARI: personajes ilustrados de Cuentos Kontari (3 a 6, 7 a 10 y Amigos gigantes, incluidos secundarios
# y animales). Controla con claves CONSTANT de visibilidad (hide_render / hide_viewport) y pivote de mirada 2D todas las
# variantes modulares creadas por cuentos/rostro_catalogo.py.
# Respeta la regla de Kontari para los 5 amigos gigantes (no_habla = True): soportan el catalogo completo de expresiones
# y parpadeo, y ante una pista de audio solo reaccionan como sonido/gesto animal sin articular visemas humanos.
import json
import bpy
from . import Adaptador, VISEMAS, emocion_en, evaluar_actuacion
from .. import claves as CL
from ..nucleo import catalogo as CAT

def raiz_kontari(ob):
    cur = ob
    while cur is not None:
        if "kontari_personaje" in cur.keys(): return cur
        cur = cur.parent
    return None

def _escribir_grupo_visibilidad(mapa, series_clave_activa, f0, f1, clave_defecto=None):
    """Para un diccionario {clave: nombre_objeto}, escribe hide_render y hide_viewport en [f0, f1]."""
    n = 0
    for k, nom in mapa.items():
        o = bpy.data.objects.get(nom)
        if o is None: continue
        claves = [(f, 0.0 if act == k else 1.0) for f, act in series_clave_activa]
        defecto = 0.0 if (clave_defecto is not None and k == clave_defecto) else 1.0
        for prop in ("hide_render", "hide_viewport"):
            fc = CL.poner_tramo(o, prop, 0, claves, f0, f1, defecto=defecto)
            n += len(fc.keyframe_points)
    return n

def _quitar_grupo_visibilidad(mapa, f0=None, f1=None):
    for nom in mapa.values():
        o = bpy.data.objects.get(nom)
        if o is None: continue
        for prop in ("hide_render", "hide_viewport"):
            if f0 is None: CL.quitar_curva(o, prop)
            else: CL.quitar_tramo(o, prop, 0, f0, f1)

class Kontari(Adaptador):
    id = "kontari"
    etiqueta = "Personaje de Cuentos Kontari (3-6, 7-10 y Amigos gigantes)"
    usa_emocion = True
    usa_expresion = True

    @classmethod
    def detectar(cls, ob):
        return raiz_kontari(ob) is not None

    def raiz(self):
        r = raiz_kontari(self.ob)
        if r is None: raise ValueError(f"{self.ob.name}: no es un personaje de Cuentos Kontari")
        return r

    def registro(self):
        return json.loads(self.raiz()["kontari_personaje"])

    def preparar(self):
        reg = self.registro()
        return dict(estilo=reg["estilo"], libro=reg["libro"], personaje=reg["clave"],
                    modo=reg["modo"], no_habla=reg["no_habla"])

    def poner_expresion(self, rasgos, fotograma=None, tocar_boca=True):
        r = self.raiz(); reg = self.registro()
        piv = bpy.data.objects.get(reg["pivote_mirada"])
        esc_m = float(reg.get("escala_mirada", 0.9))
        if piv is not None:
            mx, mz = rasgos["mirada_x"] * esc_m, rasgos["mirada_y"] * esc_m * 0.65
            piv.location = (mx, 0.0, mz)
            if fotograma is not None:
                CL.poner_tramo(piv, "location", 0, [(fotograma, mx)], fotograma, fotograma, restaurar=False)
                CL.poner_tramo(piv, "location", 2, [(fotograma, mz)], fotograma, fotograma, restaurar=False)

        def fijar(mapa, activa):
            for k, nom in mapa.items():
                o = bpy.data.objects.get(nom)
                if o is None: continue
                val = 0.0 if k == activa else 1.0
                o.hide_render = bool(val); o.hide_viewport = bool(val)
                if fotograma is not None:
                    for prop in ("hide_render", "hide_viewport"):
                        CL.poner_tramo(o, prop, 0, [(fotograma, val)], fotograma, fotograma, restaurar=False)

        fijar(reg["extras"], rasgos["extra"])
        if reg["modo"] == "animal":
            ck = reg["parpadeo_animal"] if (rasgos["ojo_izq"] == "cerrados" and rasgos["ojo_der"] == "cerrados") \
                else reg["mapa_animal_exp"].get(rasgos["expresion"], "normal")
            for k, noms in reg["caras_animal"].items():
                val = 0.0 if k == ck else 1.0
                for nom in noms:
                    o = bpy.data.objects.get(nom)
                    if o is None: continue
                    o.hide_render = bool(val); o.hide_viewport = bool(val)
                    if fotograma is not None:
                        for prop in ("hide_render", "hide_viewport"):
                            CL.poner_tramo(o, prop, 0, [(fotograma, val)], fotograma, fotograma, restaurar=False)
        else:
            fijar(reg["ojo_izq"], rasgos["ojo_izq"])
            fijar(reg["ojo_der"], rasgos["ojo_der"])
            fijar(reg["ceja_izq"], rasgos["ceja_izq"])
            fijar(reg["ceja_der"], rasgos["ceja_der"])
            if tocar_boca:
                fijar(reg["visemas"], "__ninguno__")
                fijar(reg["bocas"], rasgos["boca"])
        return dict(personaje=reg["clave"], estilo=reg["estilo"], expresion=rasgos["expresion"])

    def aplicar_actuacion(self, muestras, f0, f1, tocar_boca=True):
        reg = self.registro()
        if not muestras: return dict(claves=0)
        total = 0
        piv = bpy.data.objects.get(reg["pivote_mirada"])
        esc_m = float(reg.get("escala_mirada", 0.9))
        if piv is not None:
            CL.poner_tramo(piv, "location", 0, [(f, r["mirada_x"] * esc_m) for f, r in muestras], f0, f1, defecto=0.0)
            CL.poner_tramo(piv, "location", 2, [(f, r["mirada_y"] * esc_m * 0.65) for f, r in muestras], f0, f1, defecto=0.0)
            total += 2

        total += _escribir_grupo_visibilidad(reg["extras"], [(f, r["extra"]) for f, r in muestras], f0, f1)

        if reg["modo"] == "animal":
            if not tocar_boca:
                return dict(claves=total, muestras=len(muestras), modo="animal")
            serie_ck = []
            for f, r in muestras:
                if r["ojo_izq"] == "cerrados" and r["ojo_der"] == "cerrados":
                    ck = reg["parpadeo_animal"]
                else:
                    ck = reg["mapa_animal_exp"].get(r["expresion"], "normal")
                serie_ck.append((f, ck))
            for k, noms in reg["caras_animal"].items():
                cl = [(f, 0.0 if ck == k else 1.0) for f, ck in serie_ck]
                defecto = 0.0 if k == "normal" else 1.0
                for nom in noms:
                    o = bpy.data.objects.get(nom)
                    if o is None: continue
                    for prop in ("hide_render", "hide_viewport"):
                        fc = CL.poner_tramo(o, prop, 0, cl, f0, f1, defecto=defecto)
                        total += len(fc.keyframe_points)
            return dict(claves=total, muestras=len(muestras), modo="animal")

        total += _escribir_grupo_visibilidad(reg["ojo_izq"], [(f, r["ojo_izq"]) for f, r in muestras], f0, f1, "normales")
        total += _escribir_grupo_visibilidad(reg["ojo_der"], [(f, r["ojo_der"]) for f, r in muestras], f0, f1, "normales")
        total += _escribir_grupo_visibilidad(reg["ceja_izq"], [(f, r["ceja_izq"]) for f, r in muestras], f0, f1, "neutras")
        total += _escribir_grupo_visibilidad(reg["ceja_der"], [(f, r["ceja_der"]) for f, r in muestras], f0, f1, "neutras")
        if tocar_boca:
            total += _escribir_grupo_visibilidad(reg["visemas"], [(f0, "__ninguno__")], f0, f1)
            total += _escribir_grupo_visibilidad(reg["bocas"], [(f, r["boca"]) for f, r in muestras], f0, f1, "neutral_cerrada")
        return dict(claves=total, muestras=len(muestras), modo="modular")

    def quitar_actuacion(self, f0=None, f1=None, tocar_boca=True):
        reg = self.registro()
        piv = bpy.data.objects.get(reg["pivote_mirada"])
        if piv is not None:
            for idx in (0, 2):
                if f0 is None: CL.quitar_curva(piv, "location", idx)
                else: CL.quitar_tramo(piv, "location", idx, f0, f1)
        _quitar_grupo_visibilidad(reg["extras"], f0, f1)
        if reg["modo"] == "animal":
            if tocar_boca:
                for noms in reg["caras_animal"].values():
                    for nom in noms:
                        o = bpy.data.objects.get(nom)
                        if o:
                            for prop in ("hide_render", "hide_viewport"):
                                if f0 is None: CL.quitar_curva(o, prop)
                                else: CL.quitar_tramo(o, prop, 0, f0, f1)
            return
        for k in ("ojo_izq", "ojo_der", "ceja_izq", "ceja_der"):
            _quitar_grupo_visibilidad(reg[k], f0, f1)
        if tocar_boca:
            _quitar_grupo_visibilidad(reg["bocas"], f0, f1)

    def aplicar(self, pista, emociones, f0, f1):
        reg = self.registro()
        defecto = self.aj.get("emocion", "neutral")
        tramos = [(f0, defecto)] + list(emociones or [])
        muestras = evaluar_actuacion(
            f0, f1, tramos=tramos, defecto=defecto, fps=float(self.aj.get("fps", 24.0)),
            en_dos=bool(self.aj.get("en_dos", True)), paridad=self.aj.get("paridad", "impar"),
            parpadeo=bool(self.aj.get("parpadeo", True)), mirada_auto=bool(self.aj.get("mirada_auto", False)),
            semilla=abs(hash(self.raiz().name)) % 10000, overrides=self.aj.get("overrides"),
        )

        if reg["modo"] == "animal":
            # Animales gigantes (no_habla = True): no articulan visemas foneticos, solo gestos/sonidos
            vis_por_f = dict(pista)
            serie_ck = []; ultimo_v = "reposo"
            for f, r in muestras:
                if f in vis_por_f: ultimo_v = vis_por_f[f]
                if r["ojo_izq"] == "cerrados" and r["ojo_der"] == "cerrados":
                    ck = reg["parpadeo_animal"]
                elif reg["no_habla"]:
                    ck = reg["mapa_animal_vis"].get("A" if ultimo_v not in ("reposo", "MBP") else "reposo",
                                                    reg["mapa_animal_exp"].get(r["expresion"], "normal"))
                else:
                    ck = reg["mapa_animal_vis"].get(ultimo_v, reg["mapa_animal_exp"].get(r["expresion"], "normal"))
                serie_ck.append((f, ck))
            total = 0
            for k, noms in reg["caras_animal"].items():
                cl = [(f, 0.0 if ck == k else 1.0) for f, ck in serie_ck]
                defecto_v = 0.0 if k == "normal" else 1.0
                for nom in noms:
                    o = bpy.data.objects.get(nom)
                    if o is None: continue
                    for prop in ("hide_render", "hide_viewport"):
                        fc = CL.poner_tramo(o, prop, 0, cl, f0, f1, defecto=defecto_v)
                        total += len(fc.keyframe_points)
            self.aplicar_actuacion(muestras, f0, f1, tocar_boca=False)
            return dict(claves=total, modo="animal", no_habla=reg["no_habla"])

        # Personaje modular humano (o perro/pajarita de 3 a 6):
        # Si es 'reposo', mostramos la boca cerrada de la emocion activa para que sonria/entristezca en las pausas!
        emo_boca = {}
        for f, r in muestras:
            emo_boca[f] = r["boca"]
        serie_vis = []
        serie_boca_estatica = []
        boca_actual = CAT.resolver(defecto)["boca"]
        for f, v in pista:
            boca_actual = CAT.resolver(emocion_en(emociones, f, defecto))["boca"]
            if v == "reposo":
                serie_vis.append((f, "__ninguno__"))
                serie_boca_estatica.append((f, boca_actual))
            else:
                serie_vis.append((f, v))
                serie_boca_estatica.append((f, "__ninguna__"))

        n_cl = _escribir_grupo_visibilidad(reg["visemas"], serie_vis, f0, f1)
        n_cl += _escribir_grupo_visibilidad(reg["bocas"], serie_boca_estatica, f0, f1, "neutral_cerrada")
        if self.aj.get("animar_cara", True):
            self.aplicar_actuacion(muestras, f0, f1, tocar_boca=False)
        return dict(claves=n_cl, muestras=len(pista))

    def quitar(self, f0=None, f1=None):
        reg = self.registro()
        if reg["modo"] == "animal":
            self.quitar_actuacion(f0, f1, tocar_boca=True)
            return
        _quitar_grupo_visibilidad(reg["visemas"], f0, f1)
        _quitar_grupo_visibilidad(reg["bocas"], f0, f1)
        if self.aj.get("animar_cara", True):
            self.quitar_actuacion(f0, f1, tocar_boca=False)
