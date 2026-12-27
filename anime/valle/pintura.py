"""Materiales EEVEE del valle. Cada superficie conserva su pincelada en el espacio local."""
import bpy
import tema_anime as T
from nodos import G

t = T.tono
def mix(a,b,f):
    return tuple(x+(y-x)*f for x,y in zip(a,b))

def mat(nombre, base):
    m = bpy.data.materials.new(nombre)
    m.diffuse_color = t(base)
    m["gama"] = base
    return m, G(arbol=m.node_tree)

def escala(g, c, fuerza):
    return g.vm("SCALE", c, esc=fuerza)

def atributo(g, n="tono"):
    return g.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]

def luz(g):
    # La misma fuente que ilumina a los personajes del tema.
    b = g.n("ShaderNodeBsdfDiffuse")
    b.inputs[0].default_value = (1,1,1,1)
    c = g.n("ShaderNodeShaderToRGB")
    g.con(b.outputs[0], c.inputs[0])
    return g.rgb(c.outputs[0])[0]

def banda(g,x,puntos):
    a, out = puntos[0]
    for b, c in puntos[1:]:
        out = g.mezcla(g.rampa(x,a,b), out, c)
        a=b
    return out

def sombra(g,c,r,f):
    a=g.n("ShaderNodeAmbientOcclusion")
    a.inputs["Distance"].default_value=r
    return escala(g,c,g.rampa(a.outputs["AO"],.27,.97,1-f,1))

def bruma():
    g=G("Valle · Perspectiva aérea")
    c=g.entra("Pigmento","C")
    d=g.n("ShaderNodeCameraData").outputs["View Distance"]
    # Polvo cálido bajo, aire azul contra las crestas.
    c=g.mezcla(g.rampa(d,11,88,0,.14),c,t("Lino crudo"))
    c=g.mezcla(g.rampa(d,58,235,0,.25),c,t("Gris piedra"))
    c=g.mezcla(g.rampa(d,140,460,0,.46),c,t("Bruma azul"))
    c=g.mezcla(g.rampa(d,400,900,0,.60),c,t("Bruma azul"))
    g.sale(Color=("C",c))
    return g.t

def termina(m,g,c):
    # El pigmento se oscurece en las medias tintas antes de entrar en la bruma.
    c=g.hsv(c,.5,1.04,g.rampa(g.rgb(c)[0],.025,.74,.72,1.0))
    T._sale(g,g.grupo(BRUMA,Pigmento=c)[0])
    return m

def toque(g,uv,s,ancho=1):
    xy=g.vm("MULTIPLY",uv,(1,ancho,1))
    a=g.ruido(xy,s)
    b=g.ruido(g.gira(uv,.46),s*3.36)
    c=g.ruido(uv,s*12)
    return g.suma(a,g.suma(g.por(g.resta(b,.5),.50),g.por(g.resta(c,.5),.25)))

def tierra():
    m,g=mat("01  Polvo, rodadas y ocre de las lomas","Crema casa")
    p=g.n("ShaderNodeTexCoord").outputs["Object"]
    x,y,z=g.xyz(p)
    uv=g.vec(x,g.suma(y,g.por(z,.44)),0)
    u=atributo(g,"margen")
    k=atributo(g,"desgaste")
    seco=toque(g,uv,1.46,2.1)
    mancha=toque(g,uv,.26,1.24)
    grano=toque(g,uv,8,1.55)
    grande=toque(g,uv,.064,1.55)
    d=g.suma(u,g.por(g.resta(seco,.51),.52))
    d=g.suma(d,g.por(g.resta(grano,.51),.21))
    r=g.suma(mancha,g.por(g.resta(seco,.50),.58))
    r=g.suma(r,g.por(g.resta(grano,.5),.42))
    r=g.suma(r,g.por(g.resta(grande,.50),1.1))
    # Hierba muy corta, caliza y arena quedan en manchas de contornos recortados.
    ladera=banda(g,r,[
        (.10,t("Corteza gris","Sol",.86)),(.29,mix(t("Verde oliva"),t("Cuerda de yute"),.68)),
        (.36,mix(t("Pardo oso","Claro"),t("Crema casa","Medio"),.47)),(.55,t("Crema casa","Medio")),
        (.59,mix(t("Crema casa"),t("Teja miel"),.40)),(.82,t("Piedra rosada")),(.88,t("Crema casa"))])
    q=g.suma(g.por(g.resta(grano,.5),.55),g.suma(g.por(g.resta(mancha,.5),.39),seco))
    q=g.suma(q,g.por(k,.143))
    q=g.suma(q,g.rampa(d,.45,1.1,0,-.19))
    camino=banda(g,q,[(.06,t("Cuerda de yute","Medio")),(.12,t("Pardo oso","Claro")),
                       (.31,mix(t("Piel trigueña"),t("Cuerda de yute"),.48)),(.345,mix(t("Crema casa"),t("Piel trigueña"),.61)),
                       (.48,mix(t("Crema casa"),t("Piel trigueña"),.34)),(.524,t("Crema casa")),
                       (.73,t("Crema casa")),(.755,t("Crema cálida"))])
    c=g.mezcla(g.rampa(d,.68,1.12),camino,ladera)
    l=g.suma(luz(g),g.por(g.resta(grano,.5),.26))
    os=g.mezcla(.17,escala(g,c,.36),mix(t("Castaño"),t("Carbón"),.42))
    c=g.mezcla(g.rampa(l,.04,.72),os,c)
    c=escala(g,c,g.suma(g.rampa(l,.08,1.08,.81,.954),g.por(g.resta(grano,.5),.29)))
    return termina(m,g,sombra(g,c,.34,.61))

def piedra(clase):
    monte=clase=="Sierra"
    m,g=mat(clase+" · Vetas de caliza","Piedra rosada")
    p=g.n("ShaderNodeTexCoord").outputs["Object"]
    x,y,z=g.xyz(p)
    uv=g.vec(g.suma(x,g.por(y,.78)),g.suma(z,g.por(y,-.47)),0)
    if monte:
        r=toque(g,uv,.058,1.65)
        l=g.vm("DOT_PRODUCT",g.n("ShaderNodeNewGeometry").outputs["Normal"],(-.80,-.12,.56))
        v=g.suma(l,g.por(g.resta(r,.5),1.03))
        c=banda(g,v,[(-.4,t("Noche azul","Sol",.64)),(.12,t("Noche azul")),
                     (.27,t("Teja pizarra","Sol",.64)),(.34,t("Madera dorada","Sol",.74)),
                     (.70,t("Crema casa","Medio")), (1,t("Crema casa"))])
        return termina(m,g,c)
    esc={"Cantiles":.55,"Pedernal":2.68,"Gravilla":18}[clase]
    def pigmento(s,proporcion):
        q=g.n("ShaderNodeTexNoise")
        g.con(g.vm("MULTIPLY",p,proporcion),q.inputs[0])
        q.inputs["Scale"].default_value=s
        q.inputs["Detail"].default_value=3.0
        return q.outputs["Fac"]
    r=pigmento(esc,(1,1,.66))
    b=pigmento(esc*4,(1,1,2))
    huella=g.suma(r,g.por(g.resta(b,.5),.50))
    huella=g.suma(huella,g.por(g.resta(atributo(g),.5),.4))
    marca=g.suma(g.rampa(r,.49,.56,-.08,.05),g.rampa(b,.57,.612,0,.088))
    huella=g.suma(huella,marca)
    l=g.por(luz(g),.82)
    nz=g.xyz(g.n("ShaderNodeNewGeometry").outputs["Normal"])[2]
    v=g.suma(g.suma(l,g.por(g.resta(huella,.5),.83)),g.por(nz,.201))
    corte=atributo(g,"corte")
    valle=g.rampa(corte,-.6,-.12,-.21,0)
    v=g.suma(g.suma(v,valle),g.rampa(corte,.21,.69,0,.062))
    base=mix(t("Castaño","Medio"),t("Carbón"),.35)
    lado=mix(t("Castaño"),t("Teja pizarra"),.25)
    c=banda(g,v,[(-.32,base),(-.085,lado),(.09,mix(t("Cuerda de yute","Medio"),t("Gris piedra"),.20)),
         (.22,mix(t("Cuerda de yute"),t("Castaño"),.36)),(.39,t("Madera dorada")),
         (.46,t("Pardo oso","Claro")),(.75,mix(t("Piedra rosada"),t("Piel trigueña"),.52)),
         (.86,t("Piedra rosada")),(1.03,t("Crema casa")),(1.09,t("Crema casa","Claro")),(1.36,t("Crema casa","Claro",1.12))])
    c=escala(g,c,g.suma(g.rampa(huella,.1,.80,.81,1.09),g.por(g.resta(b,.5),.4)))
    c=escala(g,c,g.rampa(corte,-.88,-.10,.46,1))
    if clase=="Pedernal":
        c=escala(g,c,g.rampa(z,-.04,.46,.68,1))
    c=sombra(g,c,{"Cantiles":1.6,"Pedernal":.25,"Gravilla":.08}[clase],.62)
    return termina(m,g,c)

def tronco():
    m,g=mat("Olivo · Corteza de madera retorcida","Corteza gris")
    uv=g.vec(atributo(g,"anillo"),atributo(g,"altura"),0)
    q=toque(g,uv,6,.35)
    p=g.suma(g.por(atributo(g),.53),g.por(q,.47))
    izq=g.vm("DOT_PRODUCT",g.n("ShaderNodeNewGeometry").outputs["Normal"],(-.84,-.44,.32))
    lateral=g.rampa(izq,.22,.91,0,.43)
    v=g.suma(g.suma(lateral,g.por(luz(g),.36)),g.por(g.resta(p,.51),1.69))
    c=banda(g,v,[(-.4,mix(t("Carbón","Medio"),t("Tinta sepia","Sombra"),.6)),
         (-.20,mix(t("Castaño","Sombra"),t("Carbón","Medio"),.40)),(.04,mix(t("Carbón"),t("Corteza gris","Medio"),.67)),
         (.24,mix(t("Carbón"),t("Castaño"),.5)),(.35,t("Cuerda de yute","Medio")),
         (.54,t("Corteza gris")),(.72,t("Cuerda de yute")),(.88,t("Lino crudo")),(1.08,t("Crema casa"))])
    c=escala(g,c,g.rampa(q,.24,.73,.72,1.13))
    return termina(m,g,sombra(g,c,.20,.48))

def vegetal(tipo):
    hoja=tipo=="Olivo"
    pasto=tipo=="Esparto"
    m,g=mat(tipo+" · Dorso y haz","Cuerda de yute" if pasto else "Follaje olivo")
    a=atributo(g)
    l=luz(g)
    v=g.suma(g.por(l,.33),a)
    if pasto:
        colores=[(0,t("Cuero curtido","Medio")),(.26,t("Cuerda de yute","Medio")),
            (.39,t("Corteza gris")),(.63,t("Cuerda de yute")),(.82,mix(t("Corteza cálida","Claro"),t("Crema casa"),.38)),
            (1.12,t("Crema casa","Claro"))]
    else:
        colores=[(.02,mix(t("Carbón","Medio"),t("Corteza gris","Sombra"),.55)),
            (.22,mix(t("Abeto profundo"),t("Corteza gris","Medio"),.56)),
            (.4,mix(t("Abeto profundo"),t("Corteza gris"),.30)),
            (.59,mix(t("Abeto profundo"),t("Follaje olivo"),.23)),
            (.75,mix(t("Verde oliva"),t("Follaje olivo"),.48)),(.90,t("Follaje olivo")),
            (1.1,t("Salvia pálida","Claro"))]
        if not hoja:
            colores=[(h,mix(c,t("Corteza gris","Medio" if h<.5 else "Sol"),.29)) for h,c in colores]
    c=banda(g,v,colores)
    return termina(m,g,c)

def cielo():
    # Cilindro celeste infinito. La cámara ve las nubes, los materiales conservan su luz de anime.
    w=bpy.data.worlds.new("Valle · Cúmulos al mediodía")
    g=G(arbol=w.node_tree)
    x,y,z=g.xyz(g.n("ShaderNodeTexCoord").outputs["Generated"])
    h=z
    a=g.m("ARCTAN2",x,y)
    u=g.m("PINGPONG",g.suma(.51,g.por(a,.717)),1)
    # Abrir el centro deja respirar el paso entre los dos macizos.
    v=g.suma(.020,g.por(h,g.rampa(g.m("ABSOLUTE",a),.06,.55,3.88,3.11)))
    r=g.rgb(g.tex("cielo.jpg",g.vec(u,v,0),ext="EXTEND")[0])[0]
    c=banda(g,h,[(-.02,t("Bruma azul","Sol",1.14)),(.08,mix(t("Bruma azul"),t("Azul cielo"),.32)),
           (.19,mix(t("Azul cielo"),t("Cielo alpino"),.28)),(.32,mix(t("Azul cobalto"),t("Cielo alpino"),.48)),
           (.84,t("Azul cobalto","Sol",.63))])
    n=banda(g,r,[(.12,mix(t("Teja pizarra"),t("Cielo de mañana"),.33)),(.44,t("Bruma azul")),
               (.63,mix(t("Nieve lila"),t("Bruma azul"),.50)),(.84,t("Nieve lila")),(.96,t("Nieve lila","Sol",1.06))])
    f=g.por(g.rampa(h,.01,.070),g.rampa(v,1,.89))
    f=g.por(g.por(f,g.rampa(r,.054,.29)),g.rampa(h,0,.19,.54,.99))
    c=g.mezcla(f,c,n)
    b=g.n("ShaderNodeBackground")
    g.con(c,b.inputs[0])
    g.con(g.n("ShaderNodeLightPath").outputs["Is Camera Ray"],b.inputs[1])
    g.con(b.outputs[0],g.n("ShaderNodeOutputWorld").inputs[0])
    return w

def preparar():
    global BRUMA
    BRUMA=bruma()
    materiales={"suelo":tierra(),"tronco":tronco()}
    for n in ("Cantiles","Pedernal","Gravilla","Sierra"):
        materiales[n]=piedra(n)
    for n in ("Olivo","Mata","Esparto"):
        materiales[n]=vegetal(n)
    m,g=mat("Hendiduras · Sepia","Castaño")
    materiales["tinta"]=termina(m,g,mix(t("Castaño","Sombra"),t("Carbón","Medio"),.32))
    return materiales
