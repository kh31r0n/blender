"""Iluminación y materiales de la maqueta menta."""
import bpy
from mathutils import Vector
import comic_parametros as CP
import tecnico as T
import tema_arcilla as TA
import blenderkit_mat as BKM


def preparar(sc, ancho):
    T.TEMA.update(CP.TEMAS_RUTA["menta"], nombre="menta")
    CP.PALETA_TECNICA.update(T.TEMA["paleta"])
    CP.PALETA_TECNICA.update({"#BCE5CF":"#BCE5CF","#96D4B6":"#96D4B6","via":"#507CA6"})
    TA.render(sc, {})
    BKM.mundo_hdri(sc)
    TA.luces_estudio(Vector((0,0,0)),ancho,sc.collection)
    sc.render.resolution_x, sc.render.resolution_y = 1080,1920
    sc.render.resolution_percentage = 50
    sc.cycles.samples = 12
    sc.cycles.max_bounces = 4
    sc.view_settings.exposure = -1.92
    sc.view_layers[0].use_pass_mist = True
    sc.world.mist_settings.falloff = "LINEAR"
    g = sc.compositing_node_group
    rl = next(n for n in g.nodes if n.type=="R_LAYERS")
    out = next(n for n in g.nodes if n.type=="GROUP_OUTPUT")
    mix = g.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs[7].default_value = (3.6,3.75,4.,1)
    g.links.new(rl.outputs["Mist"],mix.inputs[0])
    g.links.new(out.inputs[0].links[0].from_socket,mix.inputs[6])
    g.links.new(mix.outputs[2],out.inputs[0])
    mats = {c:TA.material_arcilla(c,rugosidad=.2 if c=="cobalto" else .42,relieve=.04)
            for c in ("via","blanco","nieve","palido","menta","campo","lima","cobalto","hielo","#BCE5CF","#96D4B6")}

    for color in ("menta","#BCE5CF","#96D4B6","campo"):
        mat = mats[color].copy()
        mats[color] = mat
        nt = mat.node_tree
        uv = nt.nodes.new("ShaderNodeTexCoord")
        onda = nt.nodes.new("ShaderNodeTexWave")
        onda.inputs["Scale"].default_value = 5
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .27
        bump.inputs["Distance"].default_value = .0008*ancho/10
        nt.links.new(uv.outputs["UV"],onda.inputs["Vector"])
        nt.links.new(onda.outputs["Fac"],bump.inputs["Height"])
        for n in nt.nodes:
            if n.type=="BSDF_PRINCIPLED":
                nt.links.new(bump.outputs[0],n.inputs["Normal"])
    return mats


def vista_general(d, avance=0):
    k = d["ancho"]/10
    if d.get("norte_izquierda"):
        # La proyección local tiene +Y al norte. Desde el oeste, +Y queda a la izquierda.
        return (0,-.24*k,.12*k),(-1,0,1.45),(25.6-.8*avance)*k
    return (0,.64*k,.12*k),(-.49,-1,1.35),(18.8-.8*avance)*k


def encuadrar(sc, centro, direccion, distancia, lente, enfoque):
    cam = sc.camera
    if not cam:
        cam = bpy.data.objects.new("Cámara de revisión",bpy.data.cameras.new("Maqueta"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.location = Vector(centro)+Vector(direccion).normalized()*distancia
    cam.rotation_euler = (Vector(centro)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.lens = lente
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = distancia
    cam.data.dof.aperture_fstop = enfoque
    sc.world.mist_settings.start = distancia*.98
    sc.world.mist_settings.depth = distancia*.64


# Las piezas móviles se crean en coordenadas locales. El eje X apunta al frente.
import math
import bmesh
from mathutils import Matrix
from tema_cobalto import material_pulso
import marca


def objeto(nombre, padre=None, datos=None, pos=(0,0,0)):
    ob = bpy.data.objects.new(nombre,datos)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = padre
    ob.location = pos
    if not datos:
        ob.empty_display_size = .02
    return ob


def material(nombre, color, brillo=.35, luz=0, cristal=0):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    rgba = CP.color_lineal(color)
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Roughness"].default_value = brillo
    b.inputs["Coat Weight"].default_value = .32
    b.inputs["Transmission Weight"].default_value = cristal
    b.inputs["Emission Color"].default_value = rgba
    b.inputs["Emission Strength"].default_value = luz
    m.diffuse_color = rgba
    return m


def solido(nombre,padre,bm,pos,m,bisel=0):
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ob = objeto(nombre,padre,me,pos)
    if bisel:
        mod = ob.modifiers.new("Cantos redondeados","BEVEL")
        mod.width = bisel
        mod.segments = 4
        mod.harden_normals = True
        ob.modifiers.new("Normales","WEIGHTED_NORMAL")
    return ob


def caja(padre,pos,tam,m,bisel=.001,nombre="Panel"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Diagonal((*tam,1)))
    return solido(nombre,padre,bm,pos,m,bisel)


def disco(padre,pos,radio,fondo,m,nombre="Disco"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=48,radius1=radio,radius2=radio,depth=fondo)
    return solido(nombre,padre,bm,pos,m,min(fondo*.18,radio*.1))


def rotulo(padre,txt,pos,tam,maximo,m,fuente):
    curva = bpy.data.curves.new(txt,"FONT")
    curva.body = txt
    curva.font = fuente
    curva.align_x = "CENTER"
    curva.align_y = "CENTER"
    curva.size = tam
    curva.extrude = tam*.005
    tinta = bpy.data.materials.get("Tinta "+m.name)
    if not tinta:
        tinta = m.copy()
        tinta.name = "Tinta "+m.name
        bsdf = tinta.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Specular IOR Level"].default_value = 0
        bsdf.inputs["Coat Weight"].default_value = 0
        bsdf.inputs["Roughness"].default_value = 1
    curva.materials.append(tinta)
    ob = objeto(txt,padre,curva,pos)
    bpy.context.view_layer.update()
    if ob.dimensions.x>maximo:
        curva.size *= maximo/ob.dimensions.x
    ob.visible_shadow = False
    return ob


def vehiculo(tipo,m):
    raiz = objeto("Vehículo "+tipo)
    if tipo=="peaton":
        disco(raiz,(0,0,.005),.012,.006,m["blanco"])
        disco(raiz,(0,0,.009),.008,.004,m["azul"])
        return
    bus = tipo in ("articulado","bus")
    rojo = tipo=="articulado"
    largo = {"articulado":.158,"bus":.122,"camper":.105,"moto":.059}.get(tipo,.091)
    ancho = .013 if tipo=="moto" else .036
    alto = .041 if bus or tipo=="camper" else .025
    carroceria = m["rojo"] if rojo else m.get("carroceria_"+tipo,m["blanco"])
    tramos = [(-.043,.070),(.040,.078)] if rojo else [(0,largo)]
    for x,l in tramos:
        caja(raiz,(x,0,.009+alto*.5),(l,ancho,alto),carroceria,.004,"Carrocería")
        if tipo!="moto":
            if bus or tipo=="camper":
                caja(raiz,(x,0,alto+.010),(l*.69,ancho*.63,.004),m["plata"],.0018,"Ventilación")
                for j in range(5):
                    caja(raiz,(x+.003*j,0,alto+.012),(.0014,.014,.0006),m["grafito"],.0002)
            else:
                caja(raiz,(-.006,0,.035),(.051,.031,.018),m["vidrio"],.007,"Cabina")
                caja(raiz,(-.006,0,.043),(.035,.028,.004),carroceria,.002)
            for lado in (-1,1):
                y = lado*ancho*.5
                if bus or tipo=="camper":
                    cantidad = round(l/.017)
                    for j in range(cantidad):
                        xx = x-l/2+.004+(j+.5)*(l-.008)/cantidad
                        caja(raiz,(xx,y,.035),((l-.008)/cantidad-.001,.0015,.017),m["vidrio"],.0007,"Ventana")
                caja(raiz,(x,y,.019),(l-.006,.0016,.0035),m["blanco" if rojo else "azul"],.0006)
    if rojo:
        for j in range(6):
            caja(raiz,(-.008+j*.0017,0,.029),(.0015,.034,.038),m["grafito" if j%2 else "plata"],.0006,"Fuelle")
    if bus or tipo=="camper":
        caja(raiz,(largo/2,0,.034),(.002,.032,.021),m["vidrio"],.001,"Parabrisas")
    for lado in (-1,1):
        caja(raiz,(largo/2,lado*ancho*.33,.017),(.002,.006,.003),m["faro"],.0008,"Faro")
    for x in ([-.059,.018,.058] if rojo else [-largo*.32,largo*.32]):
        for lado in ([0] if tipo=="moto" else [-1,1]):
            rueda = objeto("Eje",raiz,pos=(x,lado*ancho*.47,.009))
            rueda["radio"] = .009
            for radio,fondo,mat in ((.009,.006,"grafito"),(.005,.0064,"plata")):
                disco(rueda,(0,0,0),radio,fondo,m[mat],"Rueda").rotation_euler.x = math.pi/2
            caja(rueda,(0,0,.002),(.002,.0068,.002),m["grafito"],.0004)
    return raiz


def pildora(padre,w,h,z,m):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=64,radius1=h/2,radius2=h/2,depth=.012)
    for v in bm.verts:
        v.co.x += math.copysign((w-h)/2,v.co.x)
    placa = solido("Cristal",padre,bm,(0,0,z),m,.004)
    placa.visible_shadow = False
    return placa


def indicadores(sc,g,params):
    m = {n:material(n,c) for n,c in dict(rojo="#E62939",azul="#155BC8",blanco="#F9FCFF",
        grafito="#152039",plata="#A8BCCF").items()}
    m.update(vidrio=material("Cristal ahumado","#163454",.12,cristal=.14),
             placa=material("Vidrio esmerilado","#F5FAFF",.30,1.4,.20),
             faro=material("Luz cálida","#FFF3CC",.2,4),
             pulso=material_pulso("Aro de llegada",.5,"cobalto"))
    if (params or {}).get("color_bus"):     # p. ej. "#F5C518": bus intermunicipal amarillo
        m["carroceria_bus"] = material("Carrocería del bus",params["color_bus"])
    for tipo in sorted({e["vehiculo"] for e in g["escenas"] if e["vehiculo"]}):
        vehiculo(tipo,m)
    fuente = bpy.data.fonts.load(marca.fuente(params),check_existing=True)
    for i,e in enumerate(g["escenas"]):
        tarjeta = objeto(f"Tarjeta {i}",sc.camera)
        pildora(tarjeta,.424,.104,0,m["placa"])
        disco(tarjeta,(-.158,0,.009),.039,.006,m["azul"])
        icono(tarjeta,e,m)
        rotulo(tarjeta,e["tarjeta"]["nombre"],(.031,.016,.009),.038,.273,m["grafito"],fuente)
        rotulo(tarjeta,e["tarjeta"]["dato"],(.031,-.019,.009),.025,.265,m["azul"],fuente)
    for i in range(2):
        pin = objeto(f"Pin {i}")
        disco(pin,(0,.061,0),.032,.012,m["azul"])
        disco(pin,(0,.061,.007),.021,.003,m["blanco"])
        disco(pin,(0,.061,.009),.012,.003,m["azul"])
        bm = bmesh.new()
        bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=.002,radius2=.021,depth=.045)
        punta = solido("Aguja",pin,bm,(0,.024,0),m["azul"])
        punta.rotation_euler.x = -math.pi/2
        bpy.ops.mesh.primitive_torus_add(major_radius=.035,minor_radius=.0025,major_segments=48,minor_segments=8)
        aro = bpy.context.object
        aro.name = f"Pulso {i}"
        aro.data.materials.append(m["pulso"])


def icono(padre,e,m):
    # Pictogramas en relieve en el disco de la tarjeta.
    def pieza(x,y,w,h,color="blanco",giro=0):
        z = .014 if color=="blanco" else .017
        p = caja(padre,(-.158+x,y,z),(w,h,.002),m[color],.0009)
        p.rotation_euler.z = giro
        p.visible_shadow = False
    if e["vehiculo"]=="peaton":
        for x,y in [(-.009,.006),(.009,-.007)]:
            pieza(x,y,.011,.022,giro=.19)
            pieza(x+.003,y-.016,.01,.006,giro=.19)
    elif e["vehiculo"] in ("articulado","bus"):
        pieza(0,.002,.035,.038)
        pieza(0,.006,.028,.017,"azul")
        for x in (-.011,.011):
            pieza(x,-.019,.007,.007)
            pieza(x,-.01,.005,.004,"azul")
    else:
        for x,y,radio,color in [(0,.005,.018,"blanco"),(0,.005,.009,"azul")]:
            disco(padre,(-.158+x,y,.014 if color=="blanco" else .017),radio,.002,m[color])
        pieza(0,-.012,.017,.017,giro=math.pi/4)
