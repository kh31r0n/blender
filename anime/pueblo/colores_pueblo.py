"""Colores de los hombres del pueblo, medidos en referencia/pescador_lamina.jpeg: (sombra, medio, sol, claro). Se suman a la gama al importar; no cambian los que ya había."""
import papel, colores
import gama
NUEVOS = {
    # medidos en la hoja del pescador
    "Lino ocre": ("#4A3520", "#8E6C45", "#B7925F", "#CDAD7C"), "Faja parda": ("#33261B", "#66503C", "#85694D", "#A2886A"), "Calzón de lana": ("#2F261D", "#57473A", "#81694F", "#9B866C"), "Cuero crudo": ("#33251B", "#5C4634", "#80614A", "#A3866A"),
    "Piel curtida": ("#74483A", "#A5745A", "#D29D75", "#E6BC97"), "Pelo pardo": ("#1C1614", "#2D2421", "#453832", "#76685C"), "Barba parda": ("#332A26", "#3C322D", "#443832", "#6E5F55"), "Tinta parda": ("#1E1410", "#33231B", "#5A4234", "#7F6552"), "Avellana": ("#241914", "#45342A", "#6C5342", "#9A8068"), "Gris pardo": ("#1F1B19", "#413B38", "#6E6763", "#A09994"), "Cordel": ("#3A2A1C", "#6A5138", "#92754F", "#B99D74"), "Red de cáñamo": ("#4C3E2C", "#7C6A4E", "#AA9670", "#CDBB97"),
    # para otros hombres del pueblo con las mismas piezas
    "Lino crudo": ("#6B5F4C", "#A79A82", "#D6CAB0", "#EDE5D2"), "Lana añil": ("#1E2A3C", "#36455A", "#516682", "#7B90A9"), "Lana teja": ("#4A2016", "#7C3A28", "#A9573E", "#C98467"), "Lana musgo": ("#262B18", "#454D2C", "#69723F", "#949C66"), "Faja granate": ("#331013", "#5A1E22", "#7F3234", "#A65A58"), "Barba cana": ("#4F4A47", "#7C7671", "#A9A39D", "#D3CEC8"), "Pelo cano": ("#4A4542", "#6C665F", "#A69E96", "#D2CCC4"), "Piel aceituna": ("#74513F", "#9F7153", "#D6A77B", "#EAC49C"), "Piel morena": ("#4F3024", "#7A4E3A", "#BD8762", "#D3A27C"),
}
for n, v in NUEVOS.items(): gama.GAMA.setdefault(n, ("Obra", "obra", v))
