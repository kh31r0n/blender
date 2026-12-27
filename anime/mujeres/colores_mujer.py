"""Colores de las mujeres, medidos en referencia/: (sombra, medio, sol, claro). Se suman a la gama al importar; no cambian los que ya había."""
import hojas, colores
import gama
NUEVOS = {
    # medidos en las láminas de María
    "Piel canela": ("#8E5F49", "#A97860", "#DFAD87", "#EFC9AB"), "Pelo moreno": ("#231C19", "#2B2421", "#423735", "#6A5D58"), "Iris castaño": ("#22130D", "#4A2F24", "#7B5442", "#A0755F"),
    "Lino marfil": ("#8F7C6C", "#AF9A87", "#E4D3BA", "#F1E6D5"), "Manto añil": ("#2A243C", "#423B5A", "#605980", "#7C759C"), "Faja ciruela": ("#33222F", "#4D3649", "#76586E", "#8F7087"),
    "Cuero nogal": ("#38241A", "#4A3022", "#6D5040", "#8E6E59"), "Tinta oscura": ("#1F1512", "#33241F", "#54403A", "#7C655D"),
    # medidos en la hoja repintada por el usuario (referencia/maria_pintada.jpeg)
    "Piel melocotón": ("#A9694F", "#C98F74", "#F5CAA3", "#FCE3CB"), "Pelo castaño oscuro": ("#251D1A", "#342A27", "#4F413A", "#8C6A53"), "Iris ámbar": ("#2E1B12", "#5E4223", "#94703A", "#C9A560"),
    "Lino claro": ("#94806E", "#B09C88", "#EEDEC4", "#F7ECDA"), "Labio rosado": ("#B9705C", "#D98F78", "#EFB095", "#FBE0D2"), "Rubor": ("#D58C74", "#E59C82", "#F1AC90", "#F6BDA4"), "Boca abierta": ("#5A2A26", "#7C3B35", "#CF7F70", "#E39A89"),
    # para otras mujeres con las mismas piezas
    "Manto grana": ("#3A1518", "#5E2529", "#8C3E40", "#AD6362"), "Manto oliva": ("#272B1B", "#434A2F", "#6B7449", "#8E976A"), "Manto arena": ("#6B5641", "#8E7558", "#BFA37F", "#D9C3A2"), "Lino tostado": ("#6A5139", "#8E7252", "#C2A27A", "#D9BF9B"),
    "Faja ocre": ("#5A3D1E", "#80592E", "#B98A4C", "#D2AA70"), "Faja azul": ("#1F2C40", "#334761", "#587391", "#7F99B4"), "Pelo castaño rojizo": ("#2F1A12", "#42261A", "#6B4130", "#8E5F49"), "Pelo canoso": ("#55504D", "#77716D", "#A7A19C", "#CFCAC5"), "Piel oliva": ("#7A553F", "#9A7156", "#CB9E7A", "#E0BC9C"),
}
for n, v in NUEVOS.items(): gama.GAMA.setdefault(n, ("Obra", "obra", v))
