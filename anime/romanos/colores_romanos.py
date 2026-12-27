"""Colores de los romanos, medidos en referencia/ (sombra, medio, sol, claro). Se suman a la gama al importar; no cambian los que ya había."""
import papel, colores
import gama
NUEVOS = {
    # medidos en las hojas del centurión
    "Piel soldado": ("#A56C50", "#D59D78", "#EAB88F", "#F3CDA9"), "Paño crudo": ("#A08B72", "#CDB99C", "#E0D0B6", "#EEE2CC"), "Lino blanco": ("#6E6057", "#B1A396", "#E7DACA", "#F6EFE2"),
    "Grana": ("#35100F", "#602024", "#843036", "#A4484A"), "Franja grana": ("#451517", "#6C272B", "#8A3338", "#A8504F"), "Forro grana": ("#200B0C", "#3C1214", "#5E1F22", "#7A2F32"),
    "Hierro": ("#211E1D", "#494543", "#75716D", "#B4B0AA"), "Cuero pardo": ("#1D110A", "#40291D", "#5F4332", "#8A6A54"), "Correa parda": ("#24150D", "#432B1E", "#664936", "#94735B"),
    "Latón": ("#3A2408", "#8A6A31", "#BC9750", "#F2D894"), "Crin roja": ("#3E0F10", "#6D1F1D", "#97302B", "#C2584A"), "Vid": ("#33200F", "#6B4727", "#A07044", "#C99C6C"), "Hoja de vid": ("#28260F", "#57521F", "#847B3E", "#ABA365"),
    "Pelo cano": ("#544C46", "#8B8178", "#B4AA9F", "#DAD4CB"), "Barba cana": ("#6E6056", "#9A8A7C", "#BFAC9B", "#D3C4B5"), "Ceja oscura": ("#1D1410", "#33251E", "#4A382E", "#6B564A"), "Acero": ("#3A3D42", "#787D84", "#B4B9BE", "#EEF1F2"), "Miel oscura": ("#220E08", "#5A3520", "#8E6344", "#CCA379"), "Gris acero": ("#1A1B1C", "#3E4042", "#65686A", "#A9ACAE"),
    "Tinta romana": ("#24140C", "#3A2418", "#5E4030", "#866650"),
    # para otros hombres con las mismas piezas
    "Piel morena": ("#6E4430", "#A06A4B", "#C48A64", "#DBA983"), "Piel tostada": ("#8A5A40", "#BD825F", "#D9A177", "#EABD97"), "Pelo castaño romano": ("#1F1510", "#3A281D", "#58402F", "#7E604A"), "Barba castaña": ("#5C4536", "#7D604B", "#9C7D64", "#B89A80"), "Paño rojizo": ("#4C1D17", "#813A2D", "#AB5641", "#C97E64"), "Pelo negro romano": ("#120F0E", "#241F1D", "#3A3330", "#5D5450"),
}
for n, v in NUEVOS.items(): gama.GAMA.setdefault(n, ("Obra", "obra", v))
# con qué tonos está pintado cada material en cada hoja (para pasar de luminosidad a tono)
HOJA = {"piel cuerpo": ("#B07A5D", "#D29B77", "#E7B48D", "#EFC6A2"), "piel cabeza": ("#A8745A", "#D09B78", "#EEBE96", "#F6D2AF"), "rapado": ("#8C7C70", "#A9978A", "#C4A994", "#D2BBA8"), "barba": ("#917F6F", "#A89584", "#BAA795", "#C8B7A7"), "paño": ("#B19D85", "#CDBBA0", "#E0D0B6", "#EADCC5"), "pelo": ("#5A5A59", "#8E8E8F", "#C4C4C3", "#E8E8E6"), "lino": ("#8D8074", "#C4B7A9", "#E7DACA", "#F2E8DA")}
