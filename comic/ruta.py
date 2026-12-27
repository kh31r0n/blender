"""Datos geográficos para dioramas. Las descargas se ejecutan con python3 -I."""
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image, ImageDraw

CACHE = Path(__file__).resolve().parent / "descargas/mapas"
CREDITOS = "© colaboradores de OpenStreetMap (ODbL) · Terrain Tiles (Mapzen/AWS Open Data) · OSRM"
peticiones = 0


def descargar(url, consulta=None, png=False):
    global peticiones
    key = hashlib.sha256((url + (consulta or "")).encode()).hexdigest()
    archivo = CACHE / key / ("tesela.png" if png else "respuesta.json")
    if archivo.exists():
        raw = archivo.read_bytes()
    else:
        archivo.parent.mkdir(exist_ok=True, parents=True)
        if "nominatim" in url:
            time.sleep(1.1)
        body = urllib.parse.urlencode(dict(data=consulta)).encode() if consulta else None
        req = urllib.request.Request(url, body, {"User-Agent": "agente-comic-blender/1.0"})
        print("Descargando", url.split("?")[0], flush=True)
        peticiones += 1
        with urllib.request.urlopen(req, timeout=200) as r:
            raw = r.read()
    if png:
        with Image.open(io.BytesIO(raw)) as im:
            dato = terrarium(np.asarray(im.convert("RGB")))
    else:
        dato = json.loads(raw)
        if isinstance(dato, dict) and dato.get("remark"):
            raise ValueError(dato["remark"])
    if not archivo.exists():
        archivo.write_bytes(raw)
    return dato


def buscar(nombre, pais=""):
    args = dict(q=nombre, format="jsonv2", limit=4)
    if pais:
        args["countrycodes"] = pais
    opciones = descargar("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(args))
    if not opciones:
        raise ValueError(f"No se encontró {nombre}. Especifica nombre@latitud,longitud")
    p = max(opciones, key=lambda o: o["importance"])
    if len(opciones) > 1:
        print("Nombre ambiguo, se eligió", p["display_name"])
    return [float(p["lon"]), float(p["lat"])]


def terrarium(rgb):
    r, g, b = rgb.astype(float).transpose(2, 0, 1)
    return r * 256 + g + b / 256 - 32768


def punto(s, pais):
    if "@" not in s:
        return buscar(s, pais)
    lat, lon = map(float, s.rsplit("@", 1)[1].split(","))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError(s)
    return [lon, lat]


def proyectar(xy, centro, inversa=False):
    factor = np.array([math.cos(math.radians(centro[1])), 1]) * 111195
    return np.asarray(xy) / factor + centro if inversa else (np.asarray(xy) - centro) * factor


def simplificar(xy, tol):
    """Douglas-Peucker iterativo, incluso para anillos cerrados."""
    a = np.asarray(xy)
    extremos = {0, len(a)-1}
    pila = [(0, len(a)-1)]
    while pila:
        i, j = pila.pop()
        if j <= i+1:
            continue
        v = a[j]-a[i]
        w = a[i+1:j]-a[i]
        t = np.clip((w @ v) / max(v @ v, 1e-20), 0, 1)
        d = np.linalg.norm(w-t[:, None]*v, axis=1)
        k = d.argmax()
        if d[k] > tol:
            k += i+1
            extremos.add(k)
            pila.extend([(i,k),(k,j)])
    return a[sorted(extremos)]


def itinerario(params):
    pais = params.get("countrycodes", "")
    paradas = [p.strip() for p in params["paradas"].split(";") if p.strip()]
    nombres = [params["origen"], *paradas, params["destino"]]
    lugares = [dict(nombre=n.split("@")[0], lonlat=punto(n,pais)) for n in nombres]
    coords = ";".join("%.6f,%.6f" % tuple(p["lonlat"]) for p in lugares)
    url = "https://router.project-osrm.org/route/v1/driving/" + coords
    ruta = descargar(url+"?overview=full&geometries=geojson&steps=true")["routes"][0]
    if ruta["distance"] > 600000:
        print("Aviso: más de 600 km, se perderá detalle")
    pts, vias = [], []
    km = segundos = 0.
    lugares[0]["km"] = 0
    for leg, parada in zip(ruta["legs"], lugares[1:]):
        for paso in leg["steps"]:
            if not paso["distance"]:
                continue
            coords = np.array(paso["geometry"]["coordinates"])
            d = np.linalg.norm(np.diff(proyectar(coords,coords[0]),axis=0),axis=1).cumsum()
            if not len(d) or not d[-1]:
                continue
            if not pts:
                pts.append([*coords[0],0,0])
            vias.append(dict(km=km, nombre=paso["name"] or paso.get("ref","")))
            for xy,t in zip(coords[1:],d/d[-1]):
                pts.append([*xy,km+t*paso["distance"]/1000,segundos+t*paso["duration"]])
            km, segundos = pts[-1][2:]
        parada["km"] = km
    if not params.get("trazado"):
        print("Trazado vial", round(km,2), "km",flush=True)
    return np.array(pts), lugares, vias


def relieve(centro, lado, n, zoom):
    eje = np.linspace(-lado/2,lado/2,n)
    lon, lat = proyectar(np.column_stack([eje,eje]),centro,True).T
    px = 256*2**zoom
    x = (lon/360+.5)*px-.5
    y = (.5-np.arcsinh(np.tan(np.radians(lat)))/(2*np.pi))*px-.5
    def rango(t):
        return range(int(t.min()//256), int((t.max()+1)//256)+1)
    a = np.block([[descargar(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{zoom}/{i}/{j}.png",
                              png=True) for i in rango(x)] for j in rango(y)])
    x -= rango(x).start*256
    y -= rango(y).start*256
    i,j = x.astype(int),y.astype(int)
    v = a[:,i]*(1-x+i)+a[:,i+1]*(x-i)
    return (v[j]*(1-y+j)[:,None]+v[j+1]*(y-j)[:,None]).astype("f")


def consulta_osm(centro, lado, camino):
    (w,s),(e,n) = proyectar(np.array([[-1,-1],[1,1]])*lado/2,centro,True)
    caja = f"({s:.6f},{w:.6f},{n:.6f},{e:.6f})"
    # Envolvente convexa del recorrido ampliado 10 km, acotada a la caja.
    ang = np.linspace(0,2*np.pi,32,endpoint=False)
    u = np.column_stack([np.cos(ang),np.sin(ang)])
    hull = camino[(camino@u.T).argmax(axis=0)] + 10000*u
    poly = " ".join(f"{y:.6f} {x:.6f}" for x,y in proyectar(np.clip(hull,-lado/2,lado/2),centro,True))
    corredor = f'(poly:"{poly}")'
    q = f"""[out:json][timeout:155];(
    way[highway~"^(motorway|trunk|primary)$"]{caja};
    way[waterway=river]{caja};
    way[natural=water]{caja};
    way[landuse=reservoir]{caja};
    node[place~"^(city|town|village)$"]{caja};
    way[highway~"^(secondary|tertiary)$"]{corredor};
    way[landuse~"^(farmland|meadow|orchard|forest)$"]{corredor};
    way[natural=wood]{corredor};
    node[tourism~"^(viewpoint|attraction|museum)$"]{corredor};
    node[historic]{corredor};
    node[natural=peak]{corredor};
    );out tags geom;"""
    return overpass(q)["elements"]


def overpass(q):
    url = "https://overpass-api.de/api/interpreter?" + urllib.parse.urlencode(dict(data=q))
    for intento in range(3):
        try:
            return descargar(url)
        except (OSError, ValueError) as exc:
            if intento==2:
                raise
            print(f"Overpass: {exc}. Reintentando.",flush=True)
            time.sleep(5*(intento+1))


def cartografia(osm, centro, escala, camino, ancho):
    vias, pueblos, candidatas = [], [], []
    for e in osm:
        t = e["tags"]
        tipo = next((t[k] for k in ("highway","waterway","natural","landuse","place","tourism","historic")
                     if k in t), "")
        nombre = t.get("name","")
        if e["type"] == "node":
            if not nombre:
                continue
            xy = proyectar([e["lon"],e["lat"]],centro)*escala
            pos = dict(id=f"n{e['id']}",nombre=nombre,tipo=tipo,xy=xy.tolist())
            if t.get("place") in ("village","town","city"):
                pueblos.append(dict(pos,poblacion=int(t["population"]) if t.get("population","").isdigit() else 0))
            dist = np.linalg.norm(camino[:,:2]-xy,axis=1)
            i = dist.argmin()
            if dist[i] <= 3000*escala:
                candidatas.append(dict(pos,km=round(camino[i,2],3)))
            continue
        xy = proyectar([[p["lon"],p["lat"]] for p in e["geometry"]],centro)*escala
        if tipo in ("water","reservoir","farmland","meadow","orchard","wood","forest"):
            if len(xy)<4 or np.prod(np.ptp(xy,axis=0)) < (ancho*.002)**2:
                continue
        xy = simplificar(xy, ancho*.00035)
        if len(xy)>1:
            vias.append(dict(tipo=tipo, nombre=nombre, xy=xy.round(6).tolist(),
                             tunel=t.get("tunnel","no")!="no", puente=t.get("bridge","no")!="no"))
    return vias, pueblos, sorted(candidatas,key=lambda p:p["km"])


def generar(params, salida):
    puntos, lugares, vias = itinerario(params)
    # La caja de contexto incluye el corredor vial y los ramales de transporte.
    contexto = puntos[:,:2]
    extra = {}
    if params.get("trazado"):
        puntos,lugares,vias,extra = transporte(params,puntos,lugares,vias)
    xy = puntos[:,:2]
    limites = np.vstack([xy,contexto])
    centro = (limites.min(0)+limites.max(0))/2
    camino = proyectar(xy,centro)
    lado = np.ptp(proyectar(limites,centro),axis=0).max()*1.3
    ancho = params["ancho_mapa"]
    if lado < 10:
        raise ValueError("Origen y destino coinciden")
    escala = ancho/lado
    zoom = min(12,max(8,round(math.log2(60000000/lado))))
    dem = relieve(centro,lado,512,zoom)
    anillo = relieve(centro,lado*2,128,min(9,zoom-2))
    osm = consulta_osm(centro,lado,proyectar(contexto,centro))
    if "referencia" in extra:
        extra["referencia"]["xy"] = (proyectar(extra["referencia"]["lonlat"],centro)*escala).tolist()
    puntos[:,:2] = camino*escala
    ix,iy = ((puntos[:,:2]/ancho+.5)*511).round().astype(int).T
    alt = dem[iy,ix]
    for lugar in lugares:
        lugar["xy"] = (proyectar(lugar["lonlat"],centro)*escala).tolist()
    elementos,pueblos,candidatas = cartografia(osm,centro,escala,puntos,ancho)
    km = puntos[-1,2]
    dist = np.r_[np.arange(0,km),km]
    perfil = np.column_stack([dist,np.interp(dist,puntos[:,2],alt)])
    dem_path = salida.with_name(salida.name.replace("datos","relieve")).with_suffix(".npy")
    anillo_path = dem_path.with_name(dem_path.name.replace("relieve","anillo"))
    np.save(dem_path,dem)
    np.save(anillo_path,anillo)
    datos = dict(ancho=ancho,centro=centro.tolist(),escala=escala,km=km,relieve=dem_path.name,
                 anillo=anillo_path.name,perfil=perfil.round(2).tolist(),lugares=lugares,vias=vias,
                 camino=np.column_stack([puntos,alt]).round(6).tolist(),pueblos=pueblos,
                 candidatas=candidatas,elementos=elementos,creditos=CREDITOS,**extra)
    mascaras_path = dem_path.with_name(dem_path.name.replace("relieve","mascaras")).with_suffix(".npz")
    mascaras(datos,mascaras_path)
    datos["mascaras"] = mascaras_path.name
    if extra:
        for punto_ruta in datos["camino"]:
            punto_ruta[3] = None
    salida.with_name("creditos.txt").write_text(CREDITOS+"\n")
    salida.write_text(json.dumps(datos,ensure_ascii=False))
    print(f"{km:.2f} km, {len(pueblos)} pueblos, {len(candidatas)} candidatas, {peticiones} peticiones de red")


def mascaras(datos, archivo, n=1536):
    """Máscaras de ocupación en coordenadas de la maqueta, tres muestras por celda."""
    ancho = datos["ancho"]
    capas = {k: Image.new("L",(n,n)) for k in ("agua","vias","bosque","campo","ciudad","principal")}
    dibujo = {k: ImageDraw.Draw(v) for k,v in capas.items()}
    giro = Image.new("F",(n,n))
    orientacion = ImageDraw.Draw(giro)
    def pix(xy):
        return [tuple(p) for p in ((np.array(xy)[:,:2]/ancho+.5)*(n-1)).round().astype(int).tolist()]
    for e in datos["elementos"]:
        t = e["tipo"]
        p = pix(e["xy"])
        if t in ("water","reservoir","wood","forest","meadow","farmland","orchard"):
            k = "agua" if t in ("water","reservoir") else "bosque" if t in ("forest","wood") else "campo"
            if len(p)>=3:
                dibujo[k].polygon(p,1)
        elif t == "river":
            dibujo["agua"].line(p,2,width=5,joint="curve")
        elif not e["tunel"]:
            dibujo["vias"].line(p,1,width=4)
    principal = pix(datos["camino"])
    dibujo["principal"].line(principal,1,width=8,joint="curve")
    dibujo["vias"].line(principal,1,width=8,joint="curve")
    for e in datos["pueblos"]:
        x,y = pix([e["xy"]])[0]
        r = {"city":95,"town":43,"village":20}[e["tipo"]]
        dibujo["ciudad"].ellipse((x-r,y-r,x+r,y+r),1)
    # Ángulo de la vía más cercana en bandas de proximidad decrecientes.
    segmentos = []
    for e in datos["elementos"]+[dict(xy=datos["camino"],tipo="ruta")]:
        if e["tipo"] in ("primary","secondary","trunk","motorway","tertiary","ruta"):
            p = pix(e["xy"])
            for a,b in zip(p,p[1:]):
                if a!=b:
                    segmentos.append((a,b,math.atan2(b[1]-a[1],b[0]-a[0])))
    for w in (90,36,12):
        for a,b,g in segmentos:
            orientacion.line([a,b],g+4,width=w)
    np.savez_compressed(archivo,giro=np.asarray(giro),**{k:np.asarray(v) for k,v in capas.items()})


def transporte(params, puntos, lugares, vias):
    """Reemplaza la primera etapa vial por las geometrías de los servicios públicos."""
    cfg = json.loads(Path(params["trazado"]).read_text())
    if any(params[k]!=cfg[k] for k in ("origen","paradas","destino")):
        raise ValueError("El trazado no corresponde a los puntos solicitados")
    lineas = {e["id"]:e for e in overpass(cfg["consulta"])["elements"]}
    trayecto, estaciones, servicios = [], [], []
    km = 0.
    for tramo in cfg["troncales"]:
        e = lineas[tramo["id"]]
        miembros = e["members"]
        nodos = {m["ref"]:[m["lon"],m["lat"]] for m in miembros if m["type"]=="node"}
        recorrido = np.array([[p["lon"],p["lat"]] for m in miembros if m["type"]=="way"
                              and m["role"] in ("","forward") for p in m["geometry"]])
        i,j = [np.linalg.norm(recorrido-nodos[tramo[k]],axis=1).argmin() for k in ("desde","hasta")]
        if j<=i:
            raise ValueError("Sentido de troncal incorrecto")
        estaciones.append(dict(nombre=tramo["estacion"],lonlat=nodos[tramo["desde"]],km=km))
        servicios.append(dict(km=km,nombre="TransMilenio "+e["tags"]["ref"]))
        for x,y in recorrido[i:j+1]:
            if trayecto:
                delta = np.linalg.norm(proyectar([x,y],trayecto[-1][:2]))
                if delta<0.1:
                    continue
                if delta>800:
                    raise ValueError(f"Troncal discontinua: {delta} m")
                km += delta/1000
            trayecto.append([x,y,km,0])
    estaciones.append(dict(nombre=cfg["estacion_final"],lonlat=trayecto[-1][:2],km=km))
    servicios.append(dict(nombre="Enlace peatonal aproximado",km=km))
    inicio = lugares[1]["km"]
    carretera = puntos[puntos[:,2]>=inicio-1e-6].copy()
    km += np.linalg.norm(proyectar(carretera[0,:2],trayecto[-1][:2]))/1000
    carretera[:,2] += km-inicio
    carretera[:,3] = 0
    servicios.append(dict(nombre="Bus intermunicipal a Sopó",km=km))
    for p in lugares[1:]:
        p["km"] += km-inicio
    return (np.vstack([trayecto,carretera]), estaciones+lugares[1:], servicios,
            dict(referencia=cfg["referencia"],fuente=cfg["fuente"],tiempo_disponible=False,
                 norte_izquierda=cfg.get("norte_izquierda"),
                 nota="Tramo intermunicipal aproximado por carretera. Sin horarios ni subida al voladero."))


def validar_guion(g, datos):
    """Comprueba el orden de los hitos, la continuidad y las cifras de la maqueta."""
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import comic_parametros as cp
    paradas = {p["id"]:p["km"] for p in datos["candidatas"]}
    seleccion = g["paradas"]
    if any(i not in paradas for i in seleccion):
        raise ValueError("Parada desconocida")
    if seleccion != sorted(set(seleccion),key=paradas.get):
        raise ValueError("Orden de paradas incorrecto")
    cifras = [datos["km"],*(paradas[i] for i in seleccion),*(p[1] for p in datos["perfil"])]
    if datos.get("tiempo_disponible",True):
        segundos = datos["camino"][-1][3]
        cifras.extend([segundos/3600,segundos/60])
    if "duracion" in g and not 45<=g["duracion"]<=60:
        raise ValueError("Duración fuera de 45–60 segundos")
    final = 0
    for e in g["escenas"]:
        if "parada" in e:
            if e["parada"] not in seleccion:
                raise ValueError("Parada sin seleccionar")
            inicio = fin = paradas[e["parada"]]
        else:
            inicio,fin = e["desde_km"],e["hasta_km"]
        if abs(final-inicio)>.01 or fin<inicio:
            raise ValueError("Tramo discontinuo")
        final = fin
    if abs(final-datos["km"])>.01:
        raise ValueError("Recorrido incompleto")
    permitidos = [v["nombre"] for v in datos.get("vias",[])]
    permitidos += [p["nombre"].split(",")[0] for p in datos.get("lugares",[])]
    def sin_nombres(t):
        for nombre in permitidos:
            if nombre:
                t = t.replace(nombre,"")
        return {"texto":t}
    for e in g["escenas"]:
        tarjeta = e.get("tarjeta",{})
        textos = [sin_nombres(l["texto"]) for l in e.get("lineas",[])]
        textos.extend(sin_nombres(tarjeta.get(k,"")) for k in ("nombre","dato"))
        for valor in cp.numeros_guion({"escenas":[{"lineas":textos}]}):
            if not any(abs(valor-x)<=.5 for x in cifras):
                raise ValueError(f"Cifra sin respaldo: {valor}")


def guion_ejemplo(datos, params):
    """Ensayo de cámara sin narración ni tiempos de servicio inventados."""
    lugares = datos["lugares"]
    servicios = datos["vias"]
    publico = datos.get("tiempo_disponible") is False
    escenas = []

    def plano(tipo, camara, inicio, fin, nombre, dato, segundos, hito=None, vehiculo=None):
        escenas.append(dict(tipo=tipo, camara=camara, desde_km=inicio, hasta_km=fin,
                            tarjeta=dict(nombre=nombre,dato=dato), peso=segundos,
                            hito=hito,vehiculo=vehiculo,lineas=[]))

    def corto(p):
        return p["nombre"].split(",")[0].replace("Terminal Satélite del Norte","Terminal del Norte")

    destino = corto(lugares[-1])
    plano("panorama","general",0,0,destino,"Desde "+corto(lugares[0]),3)
    for i,(a,b) in enumerate(zip(lugares,lugares[1:])):
        km,fin = a["km"],b["km"]
        if publico:
            via = next(v["nombre"] for v in reversed(servicios) if v["km"]<=km+.00001)
            vehiculo = "articulado" if via.startswith("TransMilenio") else "peaton" if via.startswith("Enlace") else "bus"
        else:
            via = next((v["nombre"] for v in reversed(servicios) if v["km"]<=km and v["nombre"]),destino)
            vehiculo = params["vehiculo"]
        texto = via if publico else f"km {km:.0f}"
        if vehiculo!="peaton":
            plano("parada","parada",km,km,corto(a),texto,3,i,vehiculo)
        if vehiculo=="peaton":
            plano("tramo","aereo",km,fin,corto(b),"Conexión a pie",2,i,vehiculo)
        else:
            duracion = max(3,26*(fin-km)/datos["km"])
            if fin-km>10:
                mitad = km+(fin-km)*.35
                plano("tramo","seguimiento",km,mitad,via,"Hacia "+corto(b),duracion*.4,None,vehiculo)
                km = mitad
                camara = "aereo"
            else:
                camara = "seguimiento"
            plano("tramo",camara,km,fin,corto(b),"Próxima parada" if camara=="seguimiento" else "En camino",duracion*.6 if camara=="aereo" else duracion,None,vehiculo)
    km = datos["km"]
    plano("parada","parada",km,km,destino,f"km {km:.0f} · Llegada",3,len(lugares)-1,vehiculo)
    ref = datos.get("referencia")
    plano("cierre","parada" if ref else "general",km,km,ref["nombre"] if ref else destino,
          destino if ref else f"km {km:.0f}",4,len(lugares) if ref else None)
    fps = params["fps"]
    total = round(params["duracion"]*fps)
    suma = sum(e["peso"] for e in escenas)
    tiempo = 0
    for e in escenas:
        e["inicio"] = round(total*tiempo/suma)+1
        tiempo += e.pop("peso")
        e["fin"] = round(total*tiempo/suma)
    return dict(titulo=f"{corto(lugares[0])} a {destino}",escenas=escenas,paradas=[],
                fps=fps,duracion=total/fps,ejemplo=True)


def hoja_previa(archivos,salida,fuente):
    from PIL import ImageFont
    columnas = 4
    w,h = 324,576
    hoja = Image.new("RGB",(columnas*(w+16)+16,((len(archivos)+columnas-1)//columnas)*(h+53)+22),"#E3F1EC")
    draw = ImageDraw.Draw(hoja)
    font = ImageFont.truetype(fuente,16)
    for i,(ruta,segundos,nombre) in enumerate(archivos):
        x,y = 16+i%columnas*(w+16),16+i//columnas*(h+53)
        with Image.open(ruta) as img:
            hoja.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x,y+h+8),f"{segundos:04.1f} s   {nombre}",font=font,fill="#1B2232")
    hoja.save(salida)


def prueba():
    sys.path.insert(0,str(Path(__file__).resolve().parent/"blender"))
    from mapa_3d import limitar_pendiente
    c = [-74.03,4.61]
    p = np.array([[-74.1,4.54],[-73.8,4.9]])
    np.testing.assert_allclose(proyectar(proyectar(p,c),c,True),p)
    png = io.BytesIO()
    Image.new("RGB",(2,2),(138,15,128)).save(png,"PNG")
    assert terrarium(np.array(Image.open(png)))[0,0]==2575.5
    assert len(simplificar([[0,0],[1,.01],[2,0],[2,2]],.1))==3
    delta = np.array([.1,.03,.1,.1])
    assert np.all(abs(np.diff(limitar_pendiente([3,1,5,0,1],delta)))<=delta*.14+1e-9)
    datos = dict(km=59.35,candidatas=[dict(id="a",km=28)],perfil=[[0,2600]],tiempo_disponible=False)
    g = dict(paradas=["a"],escenas=[dict(desde_km=0,hasta_km=59.35,lineas=[dict(texto="59 km")])])
    validar_guion(g,datos)
    for fallo in (dict(g,paradas=["b"]),dict(g,escenas=[dict(g["escenas"][0],tarjeta={"dato":"9876 km"})])):
        try:
            validar_guion(fallo,datos)
        except ValueError:
            continue
        raise AssertionError("Guion inválido aceptado")
    print("OK: proyección, Terrarium, simplificación, pendiente y validación básica")


if __name__ == "__main__":
    if sys.argv[1:]==["--prueba"]:
        prueba()
    else:
        generar(json.loads(Path(sys.argv[1]).read_text())["parametros"],Path(sys.argv[2]))
