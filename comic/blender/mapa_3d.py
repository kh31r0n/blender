"""Maqueta de terreno en metros, con el norte en +Y."""
import math
import numpy as np


def limitar_pendiente(z, distancias, pendiente=.14):
    z = np.array(z,float)
    for i,d in enumerate(distancias):
        z[i+1] = min(z[i+1],z[i]+d*pendiente)
    for i in reversed(range(len(distancias))):
        z[i] = min(z[i],z[i+1]+distancias[i]*pendiente)
    return z


def interpolar(z,xy,ancho):
    """Mismas diagonales que la malla del terreno."""
    u = np.clip((np.asarray(xy)/ancho+.5)*(len(z)-1),0,len(z)-1.000001)
    i,j = u.astype(int).T
    x,y = u.T-np.array([i,j])
    return (z[j,i]*(1-np.maximum(x,y))+z[j+1,i+1]*np.minimum(x,y)
            +z[j,i+1]*np.maximum(x-y,0)+z[j+1,i]*np.maximum(y-x,0))


def remuestrear(p,paso):
    p = np.asarray(p)
    d = np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    t = np.unique(np.r_[d,np.arange(0,d[-1],paso)])
    return np.column_stack([np.interp(t,d,a) for a in p.T])


def malla(nombre,v,f,mat):
    import bpy
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v,[],f)
    me.materials.append(mat)
    ob = bpy.data.objects.new(nombre,me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def suelo(z,ancho,mat,lejano=False):
    n = len(z)
    x,y = np.meshgrid(*[np.linspace(-ancho/2,ancho/2,n)]*2)
    v = np.column_stack([x.ravel(),y.ravel(),z.ravel()])
    i = np.arange(n*n).reshape(n,n)[:-1,:-1].ravel()
    if lejano:
        i = i[np.max(abs(v[i,:2]+ancho/(n-1)/2),axis=1)>ancho*.24]
    f = np.vstack([np.column_stack([i,i+1,i+n+1]),np.column_stack([i,i+n+1,i+n])])
    ob = malla("Horizonte" if lejano else "Relieve",v.tolist(),f.tolist(),mat["blanco"])
    if not lejano:
        ob.data.materials.append(mat["palido"])
        llanura = (np.ptp(v[f,2],axis=1)<ancho*.00032)&(v[f[:,0],2]<ancho*.024)
        ob.data.polygons.foreach_set("material_index",llanura.astype("i"))
    return ob


def construir(d,carpeta,mat):
    import bmesh
    from tema_cobalto import _caja_redonda, _objeto
    import bpy
    from mathutils import Matrix
    rng = np.random.default_rng(81)
    ancho = d["ancho"]
    k = ancho/10
    dem = np.load(carpeta/d["relieve"]).astype(float)
    lejano = np.load(carpeta/d["anillo"])
    base = max(0,dem.min())
    factor = ancho*.07/max(10,dem.max()-base)
    z = (np.maximum(dem,0)-base)*factor
    n = len(z)
    with np.load(carpeta/d["mascaras"]) as a:
        masks = dict(a)
    m = len(masks["agua"])
    def pixel(p):
        return np.clip(np.rint((np.asarray(p)/ancho+.5)*(m-1)),0,m-1).astype(int)
    def altura(p):
        return interpolar(z,p,ancho)
    def reducir(a):
        return a.reshape(n,3,n,3).max(axis=(1,3))
    agua = reducir(masks["agua"])
    z[agua==2] -= .004*k
    camino = remuestrear(np.array(d["camino"],float)[:,:2],.004*k)
    distancias = np.linalg.norm(np.diff(camino,axis=0),axis=1)
    h = altura(camino)
    h = np.convolve(np.pad(h,12,mode="edge"),np.ones(25)/25,"valid")
    h = limitar_pendiente(h,distancias)
    i,j = np.rint((camino/ancho+.5)*(n-1)).astype(int).T
    # Suavizar desmontes antes de ajustar el eje del itinerario.
    for r in (3,2,1):
        for dy in range(-r,r+1):
            for dx in range(-r,r+1):
                if max(abs(dx),abs(dy))==r:
                    w = (4-r)/3
                    z[j+dy,i+dx] = z[j+dy,i+dx]*(1-w)+h*w
    z[j,i] = h
    fondo = (np.maximum(lejano,0)-base)*factor
    # La última franja coincide con la superficie de baja resolución.
    a,b = np.indices(z.shape)
    borde = np.minimum.reduce([a,b,n-a-1,n-b-1])
    y,x = np.where(borde<22)
    w = (1-borde[y,x]/22)**2
    p = (np.column_stack([x,y])/(n-1)-.5)*ancho
    z[y,x] += w*(interpolar(fondo,p,ancho*2)-z[y,x]+.0001*k)
    suelo(z,ancho,mat)
    suelo(fondo,ancho*2,mat,True)
    np.save(carpeta/d["terreno"],z)
    grupos = {}
    def banda(nombre,p,ancho_via,elevacion,color):
        if len(p)<2:
            return
        v,f,_ = grupos.setdefault(nombre,([],[],color))
        delta = np.gradient(p,axis=0)
        normal = np.column_stack([-delta[:,1],delta[:,0]])/np.maximum(np.linalg.norm(delta,axis=1)[:,None],1e-9)
        bordes = np.stack([p-normal*ancho_via/2,p,p+normal*ancho_via/2],axis=1).reshape(-1,2)
        verts = np.column_stack([bordes,altura(bordes)+elevacion])
        off = len(v)
        v.extend(verts.tolist())
        for a in range(off,off+len(verts)-3,3):
            f.extend([(a,a+3,a+4,a+1),(a+1,a+4,a+5,a+2)])
        return verts[1::3,2]

    anchos = dict(trunk=.019,motorway=.022,primary=.014,secondary=.01,tertiary=.007)
    for e in d["elementos"]:
        t = e["tipo"]
        if t not in anchos and t!="river" or e["tunel"]:
            continue
        p = np.asarray(e["xy"])
        if np.max(abs(p))>ancho*.5:
            continue
        p = remuestrear(p,.015*k)
        if t=="river":
            for _ in range(3):
                p[1:-1] = .5*p[1:-1]+.25*(p[2:]+p[:-2])
            if d.get("rios")=="ninguno":
                continue
            if d.get("rios")=="finos":      # finos y claros: no compiten con el trayecto
                banda("Riberas",p,.016*k,.00125*k,"nieve")
                banda("Ríos",p,.009*k,.00215*k,"hielo")
            else:
                banda("Riberas",p,.042*k,.00125*k,"nieve")
                banda("Ríos",p,.028*k,.00215*k,"cobalto")
        else:
            banda("Viaductos" if e["puente"] else "Carreteras",p,anchos[t]*k,
                  (.003 if e["puente"] else .00085)*k,"nieve")
    banda("Bordes del trayecto",camino,.074*k,.0009*k,"via")
    eje = banda("Trayecto",camino,.047*k,.0016*k,"nieve")

    # Superficies de agua. El mar comparte la cota cero del DEM.
    from mathutils import Vector, geometry
    lagos = dem<=0
    for e in d["elementos"]:
        if e["tipo"] not in ("water","reservoir") or len(e["xy"])<4:
            continue
        contorno = np.asarray(e["xy"])
        if np.max(abs(contorno))>ancho*.5 or not np.allclose(contorno[0],contorno[-1]):
            continue
        borde = remuestrear(contorno,.012*k)
        nivel = float(np.median(altura(borde)))+.001*k
        # El contorno es el polígono original simplificado de OSM.
        pol = [Vector((x,y,0)) for x,y in contorno[:-1]]
        caras = geometry.tessellate_polygon([pol])
        if caras:
            malla("Agua · "+e["nombre"],[(v.x,v.y,nivel) for v in pol],caras,mat["cobalto"])
            banda("Orillas de lagos",borde,.008*k,.0014*k,"nieve")
    
    if lagos.any():
        yy,xx = np.where(lagos[:-1,:-1])
        v,f = [],[]
        for a,b in zip(xx,yy):
            ix = np.array([a,a+1,a+1,a])
            iy = np.array([b,b,b+1,b+1])
            f.append(tuple(range(len(v),len(v)+4)))
            v.extend(zip((ix/(n-1)-.5)*ancho,(iy/(n-1)-.5)*ancho,z[iy,ix]+.001*k))
        malla("Lagos y mar",v,f,mat["cobalto"])
    for nombre,(v,f,color) in grupos.items():
        malla(nombre,v,f,mat[color])
    excl = (masks["agua"]>0)|(masks["vias"]>0)
    excl |= np.repeat(np.repeat(dem<=0,3,0),3,1)
    ocupado = excl.copy()
    def libre(x,y,r):
        return r<=min(x,y,m-x-1,m-y-1) and not ocupado[y-r:y+r+1,x-r:x+r+1].any()
    def reservar(x,y,r):
        ocupado[y-r:y+r+1,x-r:x+r+1] = True
    edificios = []
    bm = bmesh.new()
    for pueblo in d["pueblos"]:
        centro = np.array(pueblo["xy"])
        x,y = pixel(centro)
        ang = masks["giro"][y,x]-4 if masks["giro"][y,x] else .2
        giro = np.array([[math.cos(ang),-math.sin(ang)],[math.sin(ang),math.cos(ang)]])
        radio = {"village":3,"town":6,"city":11}[pueblo["tipo"]]
        radio += min(4,pueblo["poblacion"]//100000)
        for u in range(-radio,radio+1):
            for w in range(-radio,radio+1):
                if math.hypot(u,w)>radio*rng.uniform(.75,1.13):
                    continue
                p = centro+giro@[u*.048*k,w*.048*k]
                x,y = pixel(p)
                if not libre(x,y,3):
                    continue
                alto = rng.uniform(.022,.047)*k*(1+radio/12)
                if radio>10 and abs(u)+abs(w)<3:
                    alto *= 2
                start = len(bm.verts)
                _caja_redonda(bm,(0,0,0),.032*k,.026*k,alto+.01*k)
                bm.verts.ensure_lookup_table()
                matrix = Matrix.Translation((*p,altura(p)+alto/2-.005*k)) @ Matrix.Rotation(float(ang),4,'Z')
                for a in list(bm.verts[start:]):
                    a.co = matrix @ a.co
                edificios.append((x,y))
                reservar(x,y,3)
    # Completar las manzanas pequeñas dentro de la red arterial de las ciudades.
    for pueblo in d["pueblos"]:
        if pueblo["tipo"]!="city" or pueblo["poblacion"]<500000:
            continue
        cx,cy = pixel(pueblo["xy"])
        for x,y in rng.integers([cx-240,cy-260],[cx+220,cy+300],(28000,2)):
            if not libre(x,y,2) or not masks["giro"][y,x] or masks["bosque"][y,x]:
                continue
            if masks["vias"][y-15:y+16,x-15:x+16].sum()<130:
                continue
            p = (np.array([x,y])/(m-1)-.5)*ancho
            alto = rng.uniform(.024,.104)*k
            _caja_redonda(bm,(*p,altura(p)+alto/2-.005*k),.018*k,.017*k,alto+.01*k)
            edificios.append((x,y))
            reservar(x,y,2)
    _objeto("Pueblos",bm,mat["nieve"],bpy.context.scene.collection,.003*k)
    ocupado |= masks["ciudad"]>0
    parcelas = 0
    for color in ("menta","#BCE5CF","#96D4B6","campo"):
        v,f = [],[]
        for x,y in rng.integers(18,m-18,(24000,2)):
            g = masks["giro"][y,x]
            if masks["bosque"][y,x] or (not g and not masks["campo"][y,x] and rng.random()>.2):
                continue
            r = int(rng.integers(7,19))
            if not libre(x,y,r):
                continue
            a = g-4 if g else .2
            rot = np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
            uv = np.array([[-.8,-.58],[.8,-.58],[.8,.58],[-.8,.58]])
            p = (([x,y]+uv@rot*r)/(m-1)-.5)*ancho
            h0 = altura(p)
            if np.ptp(h0)>.014*k or (not g and not masks["campo"][y,x] and np.mean(h0)>.12*k):
                continue
            o = len(v)
            for dz in (-.005,.003):
                v.extend(np.column_stack([p,h0+dz*k]).tolist())
            f.append((o+4,o+5,o+6,o+7))
            for b in range(4):
                c = (b+1)%4
                f.append((o+b,o+c,o+c+4,o+b+4))
            reservar(x,y,r)
            parcelas += 1
        if v:
            campos = malla("Cultivos "+color,v,f,mat[color])
            uv = campos.data.uv_layers.new(name="Surcos")
            coords = np.array([[0,0],[1,0],[1,1],[0,1]],dtype="f")
            indices = np.empty(len(campos.data.loops),dtype="i")
            campos.data.loops.foreach_get("vertex_index",indices)
            uv.data.foreach_set("uv",coords[indices%4].ravel())
    arboles, errores = bosque(z,ancho,ocupado,masks,mat,excl)
    errores += sum(bool(excl[y,x]) for x,y in edificios)
    centro_tramos = (camino[:-1]+camino[1:])/2
    diferencia = (eje[:-1]+eje[1:])/2-altura(centro_tramos)
    return dict(edificios=len(edificios),arboles=arboles,parcelas=parcelas,
                sobre_via_o_agua=errores,separacion_max_mm=float(max(abs(diferencia))*1000))


def bosque(z,ancho,ocupado,masks,mat,excl):
    import bpy,bmesh
    from mathutils import Matrix
    n,m = len(z),len(ocupado)
    k = ancho/10
    margen = ocupado.copy()
    for axis in (0,1):
        margen = np.logical_or.reduce([np.roll(margen,i,axis) for i in range(-4,5)])
    ok = ~margen.reshape(n,3,n,3).any(axis=(1,3))
    ok &= np.roll(ok,-1,axis=0)&np.roll(ok,-1,axis=1)&np.roll(np.roll(ok,-1,0),-1,1)
    j,i = np.where(ok[:-1,:-1])
    x,y = np.meshgrid(*[np.linspace(-ancho/2,ancho/2,n)]*2)
    v = np.column_stack([x.ravel(),y.ravel(),z.ravel()])
    f = j*n+i
    ob = malla("Arboleda",v.tolist(),np.column_stack([f,f+1,f+n+1,f+n]).tolist(),mat["campo"])
    densidad = ob.data.attributes.new("densidad","FLOAT","FACE")
    bosque_osm = masks["bosque"][j*3,i*3]
    ruido = np.sin(i*.13)*np.cos(j*.15)+np.sin((i+j)*.07)
    densidad.data.foreach_set("value",((75+900*bosque_osm.astype(float)+340*(ruido>.92))/k**2).astype("f"))
    g = bpy.data.node_groups.new("Árboles de la Sabana","GeometryNodeTree")
    for modo in ("INPUT","OUTPUT"):
        g.interface.new_socket(name="Geometry",in_out=modo,socket_type="NodeSocketGeometry")
    node,link = g.nodes.new,g.links.new
    inp,out = node("NodeGroupInput"),node("NodeGroupOutput")
    attr = node("GeometryNodeInputNamedAttribute")
    attr.data_type = "FLOAT"
    attr.inputs["Name"].default_value = "densidad"
    dist = node("GeometryNodeDistributePointsOnFaces")
    link(inp.outputs[0],dist.inputs["Mesh"])
    link(attr.outputs[0],dist.inputs["Density"])
    inst = node("GeometryNodeInstanceOnPoints")
    inst.inputs["Pick Instance"].default_value = True
    link(dist.outputs["Points"],inst.inputs["Points"])
    protos = node("GeometryNodeGeometryToInstance")
    for idx,color in enumerate(("menta","lima","nieve")):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=.003*k,radius2=.002*k,depth=.032*k,
                              matrix=Matrix.Translation((0,0,.012*k)))
        if idx==2:
            bmesh.ops.create_cone(bm,cap_ends=True,segments=8,radius1=.018*k,radius2=0,depth=.058*k,
                                  matrix=Matrix.Translation((0,0,.045*k)))
        else:
            bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.017*k,
                                       matrix=Matrix.Translation((0,0,(.022+.014*idx)*k)))
        me = bpy.data.meshes.new(color)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat[color])
        arbol = bpy.data.objects.new("Prototipo "+color,me)
        bpy.context.scene.collection.objects.link(arbol)
        arbol.hide_render = True
        arbol.hide_set(True)
        info = node("GeometryNodeObjectInfo")
        info.inputs["Object"].default_value = arbol
        link(info.outputs["Geometry"],protos.inputs[0])
    link(protos.outputs[0],inst.inputs["Instance"])
    link(inst.outputs[0],out.inputs[0])
    ob.modifiers.new("Bosque","NODES").node_group = g
    ob.update_tag()
    dg = bpy.context.evaluated_depsgraph_get()
    geo = ob.evaluated_get(dg).evaluated_geometry()
    pc = geo.instances_pointcloud()
    if pc is None:
        return 0,0
    errores = 0
    for t in pc.attributes["instance_transform"].data:
        x,y,_ = t.value.translation
        errores += int(excl[round((y/ancho+.5)*(m-1)),round((x/ancho+.5)*(m-1))])
    return len(pc.points),errores
