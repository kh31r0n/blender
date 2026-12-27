"""Colores nuevos de los personajes, medidos en sus referencias: (sombra, medio, sol, claro). Se suman a la gama al importar; no cambian los que ya había."""
import tema_anime as T   # deja la carpeta de la paleta en la ruta
import gama
NUEVOS = {
    # medidos en referencia/antagonista_*.png
    "Paño vino": ("#4E161A", "#6A2126", "#842D33", "#A8484B"), "Seda vino": ("#4A141A", "#5E1B21", "#7C262D", "#B04A4C"), "Algodón blanco": ("#A9A5AE", "#C8C5CB", "#F0EEEB", "#FCFBF8"), "Piel clara": ("#8B6352", "#C99379", "#F0CBAC", "#F8DEC8"),
    "Pelo negro": ("#0D0D0F", "#171719", "#29292B", "#68686D"), "Barba negra": ("#161413", "#242120", "#3A3735", "#575350"), "Cuero negro": ("#0F0F10", "#1B1B1C", "#2E2C2C", "#75726F"), "Tinta negra": ("#0C0809", "#1B1215", "#35262B", "#5B474D"), "Azul hielo": ("#1E3448", "#4A7898", "#86B6D2", "#CDE6F2"), "Acero": ("#4A4848", "#7F7C7A", "#B9B6B3", "#EFEDEA"),
    # para otros personajes con las mismas piezas
    "Paño marino": ("#141A2C", "#1F2942", "#2E3B5C", "#4C5D86"), "Paño gris": ("#2F3136", "#45484F", "#62666F", "#8A8F99"), "Paño negro": ("#101114", "#1B1D21", "#2B2E34", "#4B5059"), "Seda negra": ("#0E0E11", "#19191D", "#2A2A30", "#5C5C66"), "Pelo ceniza": ("#4B4A4C", "#6B6A6C", "#949395", "#C4C3C5"), "Pelo rubio": ("#6B4A26", "#94693A", "#C9995A", "#EBCB8E"),
}
for n, v in NUEVOS.items(): gama.GAMA.setdefault(n, ("Obra", "obra", v))
