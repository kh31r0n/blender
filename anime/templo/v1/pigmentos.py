"""Sillería, oro y cal en la paleta del proyecto. La junta se proyecta en metros."""
import bpy
import tema_anime as T
from pintura import G,t,mix,escala,banda,sombra,luz,toque,atributo,mat

M={}
def aire():
    g=G("Templo · Aire del atardecer")
    c=g.entra("Pigmento","C")
    d=g.n("ShaderNodeCameraData").outputs["View Distance"]
    c=g.mezcla(g.rampa(d,45,320,0,.105),c,t("Lino crudo"))
    c=g.mezcla(g.rampa(d,267,640,0,.44),c,mix(t("Gris piedra"),t("Lino crudo","Claro"),.38))
    c=g.mezcla(g.rampa(d,540,1200,0,.74),c,mix(t("Bruma azul"),t("Crema cálida"),.58))
    g.sale(Color=("C",c))
    return g.t

def fin(nombre,m,g,c):
    T._sale(g,g.grupo(AIRE,Pigmento=c)[0])
    M[nombre]=m
    return m

def sillar(nombre,base,sol,som,tam=None,suelo=False,oro=False):
    m,g=mat("Templo · "+nombre,base)
    p=g.n("ShaderNodeNewGeometry")
    x,y,z=g.xyz(p.outputs["Position"])
    nx,ny,nz=g.xyz(p.outputs["Normal"])
    u=g.suma(x,y)
    v=g.mezcla(g.rampa(g.m("ABSOLUTE",nz),.55,.87),z,y,"FLOAT")
    uv=g.vec(u,v)
    if suelo:
        uv=g.mezcla(g.rampa(g.m("ABSOLUTE",nz),.35,.75),uv,g.vec(x,y),"VECTOR")
    r=toque(g,uv,.57,1.32)
    b=toque(g,g.gira(uv,.28),3.7,1.05)
    l=g.suma(luz(g),g.por(g.resta(r,.50),.139))
    l=g.suma(l,g.por(g.resta(b,.50),.08))
    c=g.mezcla(g.rampa(l,.029,.426),som,sol)
    c=escala(g,c,g.rampa(l,.02,.89,.77,1.02))
    if oro:
        fr=g.n("ShaderNodeLayerWeight").outputs["Facing"]
        punto=g.suma(g.m("SINE",g.por(g.suma(x,y),.81)),g.por(fr,1.3))
        c=g.mezcla(g.rampa(l,.32,.85,0,.39),c,t("Crema casa","Claro"))
        c=g.mezcla(g.rampa(punto,1.52,2.1,0,.55),c,t("Flor crema"))
    if tam:
        q=g.n("ShaderNodeTexBrick",label="Módulo y junta · metros")
        q.offset=.50 if not suelo else .0
        q.offset_frequency=2
        q.squash=.79 if not suelo else 1
        q.squash_frequency=3
        coords=g.vec(g.suma(u,g.por(g.resta(r,.5),.044)),g.suma(v,g.por(g.resta(b,.5),.029)))
        g.con(uv if suelo else coords,q.inputs["Vector"])
        for k,val in [("Scale",1.),("Mortar Size",tam[2]),("Mortar Smooth",.55),("Bias",.0),("Brick Width",tam[0]),("Row Height",tam[1])]:
            q.inputs[k].default_value=val
        d=.043 if nombre=="Mármol" else (.079 if suelo else .115)
        q.inputs["Color1"].default_value=(1-d,1-d,1-d,1)
        q.inputs["Color2"].default_value=(1+d,1+d,1+d,1)
        q.inputs["Mortar"].default_value=(.59,.59,.59,1)
        c=escala(g,c,g.rgb(q.outputs["Color"])[0])
        c=escala(g,c,g.resta(1,g.por(q.outputs["Fac"],.42)))
    pincel=g.suma(g.rampa(r,.39,.59,-.061,.065),g.por(g.resta(b,.50),.27))
    c=escala(g,c,g.suma(1,pincel))
    c=sombra(g,c,1.44 if not suelo else 2.17,.76)
    if nombre in {"Caliza","Basamento","Muro"}:
        c=escala(g,c,g.rampa(z,0,7,.79,1))
    if oro:
        c=g.hsv(c,.5,1.18,1.055)
    return fin(nombre,m,g,c)

def simple(nombre,base,a,b):
    m,g=mat("Templo · "+nombre,base)
    v=g.suma(g.rampa(luz(g),.045,.63,0,.71),g.por(atributo(g),.33))
    c=g.mezcla(v,a,b)
    return fin(nombre,m,g,c)

def preparar():
    global AIRE
    AIRE=aire()
    marfil=t("Crema cálida")
    ceniza=mix(t("Cuerda de yute","Medio"),t("Carbón"),.29)
    cal=t("Crema casa","Claro")
    sombra_cal=mix(t("Lino crudo","Sombra"),t("Teja pizarra"),.20)
    sillar("Caliza","Crema casa",mix(cal,t("Piedra rosada"),.41),ceniza,(1.64,.69,.021))
    sillar("Muro","Crema casa",mix(cal,t("Lino crudo","Claro"),.38),sombra_cal,(1.42,.62,.016))
    sillar("Basamento","Cuerda de yute",t("Piedra rosada"),ceniza,(2.06,.89,.029))
    sillar("Enlosado","Lino crudo",mix(cal,t("Lino crudo","Claro"),.48),sombra_cal,(1.48,1.19,.015),True)
    sillar("Mármol","Nieve lila",mix(t("Flor crema"),t("Nieve lila"),.48),mix(sombra_cal,t("Niebla"),.43),(3.7,2.11,.008))
    sillar("Alabastro","Crema cálida",marfil,sombra_cal)
    sillar("Arena","Lino crudo",t("Lino crudo"),ceniza)
    sillar("Pórfido","Piel trigueña",mix(t("Rosa palo"),t("Cuerda de yute"),.43),mix(t("Castaño"),t("Teja pizarra"),.18))
    sillar("Oro","Trigo",mix(t("Mostaza"),t("Crema casa"),.29),mix(t("Corteza cálida"),t("Cuerda de yute","Medio"),.57),oro=True)
    sillar("Bronce","Corteza cálida",t("Corteza cálida"),t("Corteza gris","Medio"),oro=True)
    sillar("Cedro","Cuero curtido",t("Cuero curtido"),t("Castaño","Sombra"))
    sillar("Barro","Teja vieja",mix(t("Teja vieja"),t("Pardo oso"),.56),t("Castaño","Medio"))
    sillar("Tejas","Teja roja",mix(t("Teja vieja"),t("Manto teja"),.40),t("Pardo oso","Medio"))
    simple("Vano","Tinta sepia",mix(t("Tinta sepia","Sombra"),t("Carbón","Medio"),.52),t("Castaño","Medio"))
    simple("Junta","Castaño",t("Castaño","Medio"),t("Cuerda de yute","Medio"))
    simple("Olivo","Follaje olivo",mix(t("Abeto profundo"),t("Corteza gris","Sombra"),.63),mix(t("Verde oliva"),t("Follaje olivo"),.61))
    simple("Ciprés","Abeto profundo",mix(t("Corteza gris","Medio"),t("Abeto profundo"),.57),mix(t("Abeto profundo"),t("Follaje olivo"),.42))
    simple("Savia","Corteza gris",t("Corteza gris","Sombra"),t("Corteza cálida","Medio"))
    return M

def cielo():
    w=bpy.data.worlds.new("Nubes sobre Jerusalén")
    g=G(arbol=w.node_tree)
    x,y,h=g.xyz(g.n("ShaderNodeTexCoord").outputs["Generated"])
    a=g.m("ARCTAN2",x,y)
    u=g.m("PINGPONG",g.suma(1.0,g.por(a,.66)),1)
    v=g.suma(.16,g.por(h,g.suma(3.32,g.por(.69,g.m("SINE",g.suma(g.por(a,4.79),.95))))))
    r=g.rgb(g.tex("cielo.jpg",g.vec(u,v),ext="EXTEND")[0])[0]
    tiza=mix(t("Crema casa","Claro"),t("Nieve lila"),.50)
    sol=g.rampa(a,-1.38,-.35,1,0)
    c=banda(g,h,[(-.03,t("Crema cálida")),(.019,tiza),(.16,mix(t("Bruma azul"),t("Cielo de mañana"),.74)),(.32,t("Azul cielo")),(.8,t("Azul de sombra"))])
    c=g.mezcla(g.por(sol,g.rampa(h,.0,.36,.83,0)),c,t("Crema casa","Claro",1.10))
    n=banda(g,r,[(.08,t("Teja pizarra")),(.29,mix(t("Niebla"),t("Lino crudo"),.4)),
                  (.51,t("Lino crudo","Claro")),(.7,t("Crema cálida")),(.91,t("Flor crema","Sol",1.06))])
    f=g.por(g.rampa(h,-.025,.04),g.rampa(v,.96,.84))
    f=g.por(g.por(f,g.rampa(r,.05,.31)),g.rampa(h,0,.129,.60,.99))
    c=g.mezcla(f,c,n)
    bg=g.n("ShaderNodeBackground")
    g.con(c,bg.inputs[0])
    g.con(g.n("ShaderNodeLightPath").outputs["Is Camera Ray"],bg.inputs[1])
    g.con(bg.outputs[0],g.n("ShaderNodeOutputWorld").inputs[0])
    return w
