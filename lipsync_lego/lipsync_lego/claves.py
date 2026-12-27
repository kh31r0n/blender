# CLAVES de lipsync con la API de acciones por ranuras de Blender 5 (channelbags).
# Se sustituye solo el tramo de una pista: las claves de fuera (otras pistas, otra animacion) se conservan y, tras el
# tramo, se restaura el valor que habia.
import bpy
from bpy_extras import anim_utils

GRUPO = "LipSync"

def channelbag(id_):
    ad = id_.animation_data or id_.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(f"{id_.name}_accion")
    if ad.action_slot is None:
        ad.action_slot = ad.action.slots.new(id_type=id_.id_type, name=id_.name)
    return anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)

def fcurva(id_, ruta, indice=0, crear=True):
    cb = channelbag(id_) if crear else _cb_existente(id_)
    if cb is None: return None
    fc = cb.fcurves.find(ruta, index=indice)
    if fc is None and crear:
        fc = cb.fcurves.new(ruta, index=indice)
        g = cb.groups.get(GRUPO) or cb.groups.new(GRUPO); fc.group = g
    return fc

def _cb_existente(id_):
    ad = id_.animation_data
    if not ad or not ad.action or not ad.action_slot: return None
    return anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)

def _reescribir(fc, puntos):
    """puntos: [(f, v, interp)] ordenados; deja la curva solo con esos puntos."""
    kp = fc.keyframe_points
    kp.clear(); kp.add(len(puntos))
    for k, (f, v, it) in zip(kp, puntos):
        k.co = (f, v); k.interpolation = it
        k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
    fc.update()

def poner_tramo(id_, ruta, indice, claves, f0, f1, interp='CONSTANT', defecto=0.0, restaurar=True):
    """Sustituye las claves de [f0, f1] por claves [(f, v)] y, si restaurar, pone en f1 + 1 el valor que habia."""
    fc = fcurva(id_, ruta, indice)
    antes = [(k.co[0], k.co[1], k.interpolation) for k in fc.keyframe_points]
    despues = fc.evaluate(f1 + 1) if antes else defecto
    fuera = [p for p in antes if not (f0 - 1e-6 <= p[0] <= f1 + 1e-6)]
    nuevas = [(float(f), float(v), interp) for f, v in simplificar(claves)]
    if restaurar and not any(abs(p[0] - (f1 + 1)) < 1e-6 for p in fuera):
        nuevas.append((float(f1 + 1), float(despues), interp))
    if restaurar and not any(p[0] < f0 for p in fuera):         # antes del tramo, el valor de antes (no se extrapola);
        nuevas.append((float(f0 - 2), float(fc.evaluate(f0 - 2) if antes else defecto), interp))   # f0-2: misma paridad
    _reescribir(fc, sorted(fuera + nuevas, key=lambda p: p[0]))
    return fc

def quitar_tramo(id_, ruta, indice, f0, f1):
    fc = fcurva(id_, ruta, indice, crear=False)
    if fc is None: return
    pts = [(k.co[0], k.co[1], k.interpolation) for k in fc.keyframe_points if not (f0 - 1e-6 <= k.co[0] <= f1 + 1 + 1e-6)]
    if pts: _reescribir(fc, pts)
    else: channelbag(id_).fcurves.remove(fc)

def quitar_curva(id_, ruta, indice=0):
    cb = _cb_existente(id_)
    if cb is None: return
    fc = cb.fcurves.find(ruta, index=indice)
    if fc: cb.fcurves.remove(fc)

def simplificar(claves, tol=1e-6):
    out = []
    for f, v in sorted(claves, key=lambda c: c[0]):
        if out and abs(out[-1][1] - v) < tol: continue
        out.append((f, v))
    return out

def valores(id_, ruta, indice, fotogramas):
    """Valor de una curva en varios fotogramas (para comprobar)."""
    fc = fcurva(id_, ruta, indice, crear=False)
    return [round(fc.evaluate(f), 4) if fc else None for f in fotogramas]
