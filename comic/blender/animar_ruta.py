"""Puesta en cámara de una ruta, con distancias en km y geometría en metros."""
from bisect import bisect_right
import json
import math
import bpy
import numpy as np
from mathutils import Euler, Vector
from tema_mapa import vista_general
from animar_minifig import Claves
from camara_minifig import claves_camara, suave, preparar
from mapa_3d import interpolar


def recorrido(u):
    # Velocidad de crucero constante, con rampas de salida y frenada.
    r = .13
    if u<r:
        return u*u/(2*r*(1-r))
    if u>1-r:
        return 1-recorrido(1-u)
    return (u-r/2)/(1-r)


def animar(sc,g,d,z,salida):
    norte = d.get("norte_izquierda")
    ancho = d["ancho"]
    k = ancho/10
    camino = np.array(d["camino"],dtype=float)
    km = camino[:,2]
    via_km = [v["km"] for v in d["vias"]]
    def en_ruta(s):
        x,y = (np.interp(s,km,v) for v in camino[:,:2].T)
        return Vector((x,y,interpolar(z,[x,y],ancho)+.0016*k))

    lugares = [en_ruta(p["km"]) for p in d["lugares"]]
    if "referencia" in d:
        xy = d["referencia"]["xy"]
        lugares.append(Vector((*xy,interpolar(z,xy,ancho))))
    cl = Claves()
    cam = preparar(sc.camera)
    cam.data.clip_start = .01
    objetos = bpy.data.objects
    vehiculos = {e["vehiculo"]:objetos["Vehículo "+e["vehiculo"]] for e in g["escenas"] if e["vehiculo"]}
    ruedas = [o for o in sc.objects if "radio" in o and o.parent in vehiculos.values()]
    res = []
    prev = None
    margen = math.inf
    for idx,e in enumerate(g["escenas"]):
        a,b = e["inicio"],e["fin"]
        plano = e["camara"]
        hito = e["hito"]
        tarjeta = objetos[f"Tarjeta {idx}"]
        def vector(ob,path,values):
            for j,v in enumerate(values):
                cl.put(ob,path,j,f,v)

        def escala(ob,v):
            vector(ob,"scale",[v]*3)

        f = 1
        escala(tarjeta,0)
        vector(tarjeta,"location",(0,0,1))
        f = b+1
        vector(tarjeta,"location",(0,0,1))
        escala(tarjeta,0)
        for tipo,ob in vehiculos.items():
            f = a
            escala(ob,k if tipo==e["vehiculo"] else 0)
        for f in range(a,b+1):
            u = (f-a)/max(1,b-a)
            t = suave(u)
            s = e["desde_km"]+(e["hasta_km"]-e["desde_km"])*recorrido(u)
            p = en_ruta(s)
            ob = vehiculos.get(e["vehiculo"])
            if ob:
                tangente = en_ruta(s+.11)-en_ruta(s-.11)
                yaw = math.atan2(tangente.y,tangente.x)
                pitch = -math.atan2(tangente.z,math.hypot(tangente.x,tangente.y))
                vector(ob,"location",p)
                vector(ob,"rotation_euler",(0,pitch,yaw))
                for rueda in ruedas:
                    if rueda.parent==ob:
                        cl.put(rueda,"rotation_euler",1,f,s*1000*d["escala"]/(k*rueda["radio"]))
            foco = p+Vector((0,0,.026*k))
            lente = 50.
            if plano=="general":
                centro,desde,distancia = vista_general(d,t)
                foco,direccion = Vector(centro),Vector(desde)
                lente,apertura = 46,5.6
                pines = [0,len(d["lugares"])-1]
            elif plano=="parada":
                destino = hito>=len(d["lugares"])
                foco = lugares[hito]+Vector((0,0,(.11 if destino else .070)*k))
                ang = -.98+.72*t if destino else yaw+2.45+.56*t
                direccion = Vector((math.sin(ang),-math.cos(ang),.65))
                distancia,apertura = (2.2 if destino else .90-.12*t)*k,5.6
                pines = [hito]
            elif plano=="aereo":
                peaton = e["vehiculo"]=="peaton"
                direccion = Vector((-.4,-1,2.5))
                distancia,apertura = (1.24 if peaton else 3.6-.6*t)*k,6.3
                pines = [hito+1] if peaton else []
            else:
                centro = (e["desde_km"]+e["hasta_km"])/2
                v = en_ruta(centro+.11)-en_ruta(centro-.11)
                ang = math.atan2(v.y,v.x)+1.06+.22*t
                direccion = Vector((math.cos(ang),math.sin(ang),.61))
                distancia,apertura = (1.02-.20*t)*k,5
                pines = []
            if norte and plano=="aereo":
                direccion = Vector((-1,0,2.5))
            elif norte=="todos" and plano in ("parada","seguimiento"):
                # La cámara cambia de elevación conservando el eje norte-sur horizontal.
                direccion = Vector((-1,0,(.76 if plano=="parada" else .92)-.16*t))
            pos = foco+direccion.normalized()*distancia
            suelo = interpolar(z,pos.xy,ancho)
            pos.z = max(pos.z,suelo+.16*k)
            margen = min(margen,pos.z-suelo)
            distancia = (pos-foco).length
            prev = claves_camara(cl,cam,f,pos,foco,lente,apertura,foco,prev)
            mist = sc.world
            cl.put(mist,"mist_settings.start",0,f,distancia*.985)
            cl.put(mist,"mist_settings.depth",0,f,distancia*.68)
            # Las tarjetas miran a la cámara por herencia y permanecen en el plano focal.
            alto = distancia*36/lente
            entrada = suave(min(f-a+1,b-f+1)/(g["fps"]*.28))
            vector(tarjeta,"location",(0,alto*(.31 if plano=="general" else .233),-distancia))
            escala(tarjeta,alto*entrada)
            for i in range(2):
                pin,aro = objetos[f"Pin {i}"],objetos[f"Pulso {i}"]
                if i>=len(pines):
                    escala(pin,0)
                    escala(aro,0)
                    continue
                pie = lugares[pines[i]].copy()
                pie.z += .004*k
                vector(aro,"location",pie)
                if plano=="parada" and ob:
                    pie.z += .076*k
                vector(pin,"location",pie)
                vector(pin,"rotation_euler",prev)
                tam = alto*(.64 if plano=="general" else 1.02 if ob else 1.55)*entrada
                escala(pin,tam)
                escala(aro,tam*(1+.19*math.sin(f*math.tau/g["fps"])))
            via = d["vias"][max(0,bisect_right(via_km,s)-1)]["nombre"]
            res.append(dict(f=f,km=round(s,6),altitud=round(float(np.interp(s,km,camino[:,4])),1),
                            segundos=None if not d.get("tiempo_disponible",True) else round(float(np.interp(s,km,camino[:,3])),2),
                            via=via))
    cl.escribir()
    sc.frame_set(1)
    # Verificación de las curvas almacenadas, sin reevaluar el bosque en cada fotograma.
    from gp_base import channelbag
    rot = [channelbag(cam).fcurves.find("rotation_euler",index=i) for i in range(3)]
    orientados = 0
    error = 0.
    fuera = 0
    for idx,e in enumerate(g["escenas"]):
        ob = vehiculos.get(e["vehiculo"])
        if ob:
            loc = [channelbag(ob).fcurves.find("location",index=i) for i in range(2)]
        card = channelbag(objetos[f"Tarjeta {idx}"]).fcurves
        for f in range(e["inicio"],e["fin"]+1):
            if norte=="todos" or (norte and e["camara"] in ("general","aereo")):
                eje = Euler(tuple(c.evaluate(f) for c in rot)).to_matrix().col[0]
                if eje.y>-.99999:
                    raise ValueError(f"El norte no está a la izquierda en el fotograma {f}")
                orientados += 1
            if ob:
                p = en_ruta(res[f-1]["km"])
                error = max(error,math.dist(p.xy,[c.evaluate(f) for c in loc]))
            altura = -card.find("location",index=2).evaluate(f)*36/channelbag(cam.data).fcurves.find("lens",index=0).evaluate(f)
            size = card.find("scale",index=0).evaluate(f)/altura
            y = .5-card.find("location",index=1).evaluate(f)/altura
            if y-.055*size<.12 or y+.055*size>.8 or .215*size*16/9>.49:
                fuera += 1
    if fuera or error>.005 or margen<=0 or any(a["km"]>b["km"] for a,b in zip(res,res[1:])):
        raise ValueError((fuera,error,margen))
    salida.write_text(json.dumps(res,ensure_ascii=False))
    return dict(fotogramas=len(res),km_monotono=True,desvio_mm=error*1000,
                margen_camara_m=margen,tarjetas_fuera=fuera,norte_izquierda=orientados)
