"""Genera la guía visual en PDF a partir de los renders de la versión completa."""
from pathlib import Path
from io import BytesIO
from math import pi
from subprocess import check_output, run
from tempfile import TemporaryDirectory

import cairo

RAIZ = Path(__file__).resolve().parent
PLANOS = RAIZ / "interiores" / "planos"
PAPEL = "FCF8EE"
TINTA = "29243B"
ACENTO = "944822"
ORO = "D6AD69"
GRIS = "514C5D"
ANCHO, ALTO = 930, 708
FICHA = 411
FOTO = FICHA * 9 / 16

# Nombre, uso y distancia focal en milímetros. La 04 es ortográfica.
TOMAS = {
    1: ("Jerusalén", "Abre la secuencia con la ciudad y las murallas.", 28.15),
    2: ("Puerta oriental", "Muestra el acceso desde el camino y la escalinata.", 24.88),
    3: ("El santuario", "Sitúa la fachada al fondo del atrio.", 12.51),
    5: ("El pórtico", "Recorre las columnas de la basílica del sur.", 23.68),
    6: ("El Lugar Santo", "Muestra la nave, el altar y el velo intacto.", 21.4),
    7: ("Las siete lámparas", "El candelabro ocupa el lado sur de la nave.", 28),
    8: ("Tras el velo", "Interior del Lugar Santísimo en el modelo del siglo I.", 22),
    9: ("Panes de la Presencia", "Dos grupos de seis panes sobre la mesa del norte.", 40),
    10: ("El consejo", "Gradas de piedra y mesas de los escribas.", 15.3),
    11: ("Cámara del tesoro", "Vasos y arcas en el depósito de bienes.", 16.1),
    12: ("El arca de la ofrenda", "Para la ofrenda de la viuda, en la galería pública.", 29),
    13: ("La sala del fuego", "El hogar central ilumina los lechos y la cúpula.", 13.91),
    14: ("La panadería", "Dos hornos, molino, mesas y provisiones.", 14.15),
    15: ("Cisterna", "El cursor está en el andén a 2,102 m de altura.", 13.32),
    16: ("Pozo y pilas", "El acceso al agua está arriba, a 7,20 m.", 25),
    17: ("Músicos levitas", "Vista de conjunto de los bancos y los instrumentos.", 16.79),
    18: ("Vestuario", "Túnicas y arcas en la cámara posterior.", 17.66),
    19: ("Instrumentos", "Arpas en primer término y bancos al fondo.", 22),
    20: ("Pórtico de Salomón", "La galería oriental para el paseo de Jesús.", 20.51),
    21: ("Ante el altar del incienso", "Deja espacio junto al altar para el relato de Zacarías.", 32),
}

# Centros de las zonas del decorado en X, Y. No representan ubicaciones arqueológicas.
ZONAS = [
    ("A", 0, -92, "Puerta oriental", "02", 2),
    ("B", -60.8, -36, "Basílica del sur", "05", 2),
    ("C", 0, 44, "Santuario", "03, 06–09, 21", 3),
    ("D", 43, 30, "Consejo", "10", 5),
    ("E", 42, 54, "Tesoro", "11", 5),
    ("F", 25, -23, "Ofrendas", "12", 5),
    ("G", 39, -3.45, "Sala del fuego", "13", 6),
    ("H", -41, -13.6, "Panadería", "14", 6),
    ("I", 40, -23, "Cisterna y pozo", "15, 16", 6),
    ("J", -43, 30.3, "Salas de levitas", "17–19", 7),
    ("K", 47, -85.64, "Pórtico de Salomón", "20", 5),
]


def color(hexadecimal):
    ctx.set_source_rgb(*(int(hexadecimal[i:i+2],16)/255 for i in (0,2,4)))


def rect(x,y,w,h,c):
    color(c)
    ctx.rectangle(x,y,w,h)
    ctx.fill()


def texto(x,y,cadena,tam=12,c=TINTA,negrita=False,serif=False,alinear="izq",maximo=None):
    ctx.select_font_face("STIX Two Text" if serif else "Lato",
                         cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if negrita else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(tam)
    ancho=ctx.text_extents(cadena).x_advance
    if maximo is not None and ancho>maximo+.5:
        raise ValueError((cadena,round(ancho,1),maximo))
    if alinear=="centro":
        x-=ancho/2
    elif alinear=="der":
        x-=ancho
    color(c)
    ctx.move_to(x,y)
    ctx.show_text(cadena)


def parrafo(x,y,lineas,tam=13.5,ancho=390,interlinea=20):
    for j,linea in enumerate(lineas):
        texto(x,y+j*interlinea,linea,tam,GRIS,maximo=ancho)


def foto(toma,x,y,w,h=None):
    ruta=PLANOS/("toma_%02d.png"%toma if isinstance(toma,int) else toma+".png")
    # Mantener la resolución de la planta para que pueda consultarse con zoom.
    if toma==4:
        im=cairo.ImageSurface.create_from_png(str(ruta))
    else:
        datos=check_output(["convert",str(ruta),"-resize","880x495","png24:-"])
        im=cairo.ImageSurface.create_from_png(BytesIO(datos))
    h=h if h else w*9/16
    escala=max(w/1920,h/1080)
    ctx.save()
    ctx.rectangle(x,y,w,h)
    ctx.clip()
    ctx.translate(x+(w-1920*escala)/2,y+(h-1080*escala)/2)
    ctx.scale(escala*1920/im.get_width(),escala*1080/im.get_height())
    ctx.set_source_surface(im)
    ctx.paint()
    ctx.restore()


def enlace(x,y,w,h,pagina):
    ctx.tag_begin(cairo.TAG_LINK, f"rect=[{x} {y} {w} {h}] page={pagina}")
    ctx.tag_end(cairo.TAG_LINK)


def sello(x,y,letra,r=10):
    ctx.new_path()
    ctx.arc(x,y,r,0,2*pi)
    color(TINTA)
    ctx.fill_preserve()
    color(ORO)
    ctx.set_line_width(1.2)
    ctx.stroke()
    texto(x,y+r*.37,letra,r*1.11,PAPEL,True,alinear="centro")


def cabecera(n,titulo,tema,pie):
    pdf.add_outline(cairo.PDF_OUTLINE_ROOT,titulo,"page=%d"%n,cairo.PDFOutlineFlags.OPEN)
    rect(0,0,ANCHO,ALTO,PAPEL)
    texto(38,27,"JERUSALÉN     /     GUÍA DE RODAJE",10,ACENTO,True)
    texto(892,27,tema.upper(),10,ACENTO,True,alinear="der")
    texto(37,65,titulo,32,TINTA,False,True)
    rect(38,674,854,.78,ORO)
    texto(38,693,pie,11,GRIS,maximo=707)
    if n!=1:
        texto(819,693,"VOLVER A LA PLANTA",9,ACENTO,True,alinear="der")
        enlace(713,677,110,23,1)
    texto(892,693,f"0{n}   /   07",10,TINTA,True,alinear="der")


def ficha(toma,x,y):
    titulo,uso,focal=TOMAS[toma]
    foto(toma,x,y,FICHA)
    y+=FOTO
    texto(x,y+23,f"{toma:02}",14,ACENTO,True)
    texto(x+30,y+23,titulo,18,TINTA,True,True,maximo=314)
    texto(x+FICHA,y+22,f"{focal:g} mm".replace(".",","),11,GRIS,alinear="der")
    texto(x,y+42,uso,12.3,GRIS,maximo=FICHA)


def planta():
    cabecera(1,"Templo de Jerusalén","Plano 04    /    21 escenas de Blender",
             "Modelo para anime · Blender 5.2 · EEVEE · 1920 × 1080 · 24 fps")
    # La cámara 04 está en (0, 4, 310) con una anchura ortográfica de 406 metros.
    x,y,w,h=38,86,550,472
    foto(4,x,y,w,h)
    escala=h/(406*9/16)
    for j,(letra,X,Y,sector,tomas,pagina) in enumerate(ZONAS):
        u,v=x+w/2+(4-Y)*escala,y+h/2-X*escala
        sello(u,v,letra,11.5)
        enlace(u-12,v-12,24,24,pagina)
        yy=140+j*37.75
        sello(622,yy,letra,9)
        texto(642,yy+4,sector,13.2,TINTA,True,maximo=149)
        texto(892,yy+4,tomas,12,ACENTO,True,alinear="der")
        rect(612,yy+18,280,.55,"DCCFB7")
        enlace(611,yy-17,282,35,pagina)
    rect(x+10,y+10,42,24,TINTA)
    texto(x+31,y+27,"N ↑",13,PAPEL,True,alinear="centro")
    texto(612,102,"ZONA",10,ACENTO,True)
    texto(892,102,"ESCENAS",10,ACENTO,True,alinear="der")
    texto(38,590,"Cómo elegir una toma",20,TINTA,True,True)
    parrafo(38,614,["Pulsa una letra en la planta para saltar a su sección. En Blender, abre Jerusalen_interiores.blend, elige la escena",
                     "en la barra superior y pulsa F12. La escena 01 muestra la ciudad y la 04 corresponde a esta planta con el norte arriba."],
                     ancho=850)
    texto(38,658,"Las marcas indican zonas del decorado. La ubicación exacta de las salas auxiliares es interpretativa.",11.6,ACENTO)
    ctx.show_page()


def cuatro(n,titulo,tema,pie,tomas):
    cabecera(n,titulo,tema,pie)
    if n==3:
        texto(892,62,"VER EL RASGADO EN LA PÁGINA 4",10,ACENTO,True,alinear="der")
        enlace(713,45,180,23,4)
    for i,toma in enumerate(tomas):
        ficha(toma,38+(i%2)*443,86+(i//2)*299)
    ctx.show_page()


def velo():
    cabecera(4,"El velo y el Lugar Santísimo","Colección 11    /    Efecto de rasgado",
             "Mateo 27,50–51  ·  Hebreos 9,1–7  ·  Flavio Josefo, Guerra de los judíos, libro V, capítulo 5")
    ficha(8,38,86)
    foto("velo_rasgado",481,86,FICHA)
    texto(481,340,"06",14,ACENTO,True)
    texto(511,340,"El velo rasgado",18,TINTA,True,True)
    texto(481,359,"La misma cámara de la página anterior con Rasgado en 1.",12.3,GRIS)
    rect(38,385,854,.75,ORO)
    texto(38,422,"Qué muestra el modelo",21,TINTA,True,True)
    parrafo(38,452,["Hebreos 9 describe el arca en el tabernáculo. Para el",
                      "Segundo Templo en tiempos de Jesús se siguió el testimonio",
                      "histórico de Flavio Josefo y se dejó vacía la sala interior.",
                      "",
                      "Mateo indica que el velo se rasgó de arriba abajo. Aplicar",
                      "el efecto a este velo interior es una decisión de puesta",
                      "en escena. La duración se puede elegir según el montaje."],ancho=407)
    texto(481,422,"Prueba de un segundo",21,TINTA,True,True)
    parrafo(481,452,["En la escena 06, selecciona «Velo · control de rasgado».",
                       "Abre las propiedades personalizadas del objeto e inserta",
                       "dos claves en la propiedad Rasgado."],ancho=409)
    for i,(f,v) in enumerate([("Fotograma 1","0    /    Velo intacto"),("Fotograma 25","1    /    Rasgado completo")]):
        y=531+i*36
        rect(481,y-18,411,31,"F1E6D2")
        texto(494,y+2,f,12,TINTA,True)
        texto(658,y+2,v,12,ACENTO,True)
    parrafo(481,610,["En 0,5 se abren los tres tramos superiores de cada mitad.",
                       "El control se comparte entre todas las cámaras."],12.5,411,18)
    ctx.show_page()


def levitas():
    cabecera(7,"Músicos y vestuario","Colección 18    /    Montaje de personajes",
             "1 Crónicas 9,31–33  ·  Nehemías 12,27  ·  El mobiliario y la planta de la sala se interpretaron a partir de las ilustraciones.")
    ficha(17,38,86)
    ficha(18,481,86)
    ficha(19,38,385)
    rect(481,385,411,274,"F1E6D2")
    texto(501,421,"Colocar una figura",22,TINTA,True,True)
    for i,lineas in enumerate([
        ["Elige la toma. Crea una colección de actores bajo", "la raíz de esa escena para limitar su aparición."],
        ["Selecciona el esqueleto en modo Objeto. Usa", "Mayús + S y elige «Selección al cursor»."],
        ["Revisa los pies y la ropa desde la cámara.", "En esta sala el suelo está a 7,26 m."]]):
        yy=454+i*56
        texto(501,yy,"0"+str(i+1),12,ACENTO,True)
        parrafo(531,yy,lineas,13.2,339,18)
    texto(501,638,"El fuego, el humo y el agua del decorado son estáticos.",12,GRIS)
    ctx.show_page()


def generar(ruta):
    global pdf, ctx
    pdf=cairo.PDFSurface(str(ruta),ANCHO,ALTO)
    pdf.set_metadata(cairo.PDF_METADATA_TITLE,"Templo de Jerusalén · Guía de rodaje")
    ctx=cairo.Context(pdf)
    planta()
    cuatro(2,"Del camino al atrio","Exteriores    /    Colecciones 01–10",
           "La toma 05 recorre el lado sur. Para el pórtico oriental de Salomón, consulta la toma 20 en la página 5.",[1,2,3,5])
    cuatro(3,"El Lugar Santo","Santuario    /    Colección 11",
           "Lucas 1,8–11  ·  Éxodo 25,23–40 y 26,31–35  ·  Levítico 24,5–9  ·  Éxodo 30,1–10",[6,7,9,21])
    velo()
    cuatro(5,"El consejo, las ofrendas y el pórtico","Colecciones 12–14 y 19",
           "Marcos 12,41–44  ·  Juan 10,22–23  ·  Mateo 26,57–58 sitúa la comparecencia ante Caifás en casa del sumo sacerdote.",[10,11,12,20])
    cuatro(6,"El fuego, el pan y el agua","Colecciones 15–17",
           "La preparación del pan se inspira en 1 Crónicas 9,31–33. El pozo y la cisterna comparten la colección 17.",[13,14,15,16])
    levitas()
    pdf.finish()


if __name__=="__main__":
    # El PDF final conserva las letras de la planta como enlaces internos.
    with TemporaryDirectory(dir=RAIZ) as tmp:
        origen=Path(tmp)/"maqueta.pdf"
        final=Path(tmp)/"guia.pdf"
        generar(origen)
        run(["gs","-q","-dSAFER","-dBATCH","-dNOPAUSE","-sDEVICE=pdfwrite",
             "-dCompatibilityLevel=1.7","-dAutoFilterColorImages=false",
             "-dColorImageFilter=/DCTEncode","-dJPEGQ=94",
             f"-sOutputFile={final}",str(origen)],check=True)
        final.replace(RAIZ/"Guia_del_templo.pdf")
