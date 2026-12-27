// Forma de motion.json (lo escribe comic/paneles_mc.py). Fotogramas 0-based: el f de aqui es el f+1 de Blender.
export interface Numero { pre: string; v: number; suf: string; dec: number }
export interface Item { etiqueta: string; valor: string; color: string; puntos?: number[]; num?: Numero }
export interface Visual {
  tipo: 'ninguno' | 'contador' | 'cifras' | 'barras' | 'linea' | 'unidades' | 'pasos' | 'tarjeta' | 'medidor' | 'cola';
  f: number;            // aparece
  f_accion: number;     // el contador rueda, las barras crecen... (cuando la voz dice la cifra)
  titulo?: string; etiqueta?: string; valor?: string; hasta?: string; resultado?: string; color?: string; total?: number;
  items?: Item[]; valor_num?: Numero; hasta_num?: Numero;
  pasos?: string[]; activo?: number; rapido?: boolean; hechos?: number[];
}
export interface Palabra { t: string; f: number; clave: boolean; tn?: string }      // tn: con las mayusculas del guion (diseno editorial)
export interface Titular { palabras: Palabra[]; color: string; bloque: boolean; grande: boolean }
export interface Cinta { pasos: string[]; activo: number; hechos: number[]; rapido: boolean }
export interface Panel { escena: number; inicio: number; fin: number; titular: Titular; visual: Visual; cinta: Cinta | null }
export interface Tramo { inicio: number; fin: number; entra: boolean; sale: boolean }
export interface Paleta { fondo: string; texto: string; bueno: string; problema: string; espera: string; neutro: string; tenue: string; acento: string; velo?: number; sobre?: string; tinta_bueno?: string; tinta_espera?: string; sub_fondo?: string; sub_texto?: string; sub_activa?: string }
// subtitulos (subtitulos_mc.py): un bloque cada vez; cada palabra se enciende en su fotograma f
export interface PalabraSub { t: string; f: number }
export interface Bloque { inicio: number; fin: number; palabras: PalabraSub[] }
export interface Subtitulos { fs: number; ancho: number; x: number; y: number; bloques: Bloque[] }
// miniaturas (agente_comic.modo_miniatura): un fotograma por variante sobre el render de la maqueta
export interface VarianteMiniatura { enfoque: string; titular: string; clave: string[]; cifra: string; etiqueta: string; color: string }
export interface Miniaturas { fondo: string; variantes: VarianteMiniatura[]; logo?: string }
// anuncio (comic/anuncio.py, estilo anuncio): textos de pantalla por escena y cartela final de la firma
export interface TextoAnuncio { inicio: number; fin: number; titular: string; apoyo: string; clave: string[]; posicion: string; proposito: string }
export interface CierreAnuncio { inicio: number; fin: number; cta: string; firma: string; web: string; pie: string }
export interface ColoresAnuncio { texto: string; acento: string; segundo: string; sombra: string; cierre_fondo: string; cierre_texto: string; cierre_acento: string }
export interface Anuncio { textos: TextoAnuncio[]; cierre: CierreAnuncio; colores: ColoresAnuncio; seguro: { arriba: number; abajo: number } }
// parabola (comic/parabola.py, estilo parabola): gancho, tarjeta de la cita y llamada final
export interface TextoParabola { inicio: number; fin: number; texto: string }
export interface Parabola {
  gancho: TextoParabola & { clave: string[] };
  cita: (TextoParabola & { ref: string; version: string; x: number; y: number; alto: number; fs: number }) | null;
  cta: TextoParabola;
  colores: { texto: string; clave: string; sombra: string; tarjeta: string; tarjeta_borde: string; ref: string };
  seguro: { arriba: number; abajo: number; derecha: number };
}
// curso «IA para abogados» (~/blender/curso/agente_curso.py, modo motion): una escena por tramo, fotogramas de la voz real
export interface Resalte { texto: string; f: number }
export interface MensajeCurso { rol: 'usuario' | 'ia' | 'sistema'; texto: string; f: number; f_fin: number; rojo?: Resalte[]; verde?: Resalte[] }
export interface CasoCurso { fecha: string; titulo: string; resumen: string; fuente?: string; f: number }
export interface PasoCurso { numero: number; titulo: string; detalle: string; f: number }
export interface ColoresCurso {
  fondo: string; panel: string; cabecera: string; borde: string; texto: string; texto_2: string; tenue: string;
  azul: string; azul_claro: string; violeta: string; rojo: string; verde: string; ambar: string; burbuja_ia: string; hecho: string;
}
export interface Curso {
  escena: 'curso_chat' | 'curso_caso' | 'curso_checklist' | 'curso_norma' | 'curso_comparativa' | 'curso_flujo' | 'curso_cifra' | 'curso_apertura' | 'curso_cierre';
  titulo: string; clave: string; subtitulo?: string; rotulo?: string; fuente_pie?: string; f_titulo: number;
  colores: ColoresCurso;
  chat?: { mensajes: MensajeCurso[] };
  caso?: { casos: CasoCurso[] };
  checklist?: { pasos: PasoCurso[] };
  norma?: { referencia: string; texto: string; palabra_clave: string; f: number; f_clave: number;
            citas?: { referencia: string; texto: string; palabra_clave: string; f: number; f_clave: number }[] };
  comparativa?: { columnas: string[]; filas: string[][]; f: number; f_filas: number[] };
  flujo?: { nodos: string[]; f_nodos: number[] };
  cifra?: { valor: string; f: number };
  /** lecciones sin presentador: el gancho (camino de riesgo y mapa de tareas) y la despedida con el logo real */
  apertura?: { leccion: string; riesgo: string; rotulo_riesgo: string; nodos: string[]; pregunta: string;
               f_riesgo: number; f_rotulo: number; f_mapa: number; f_pregunta: number };
  cierre?: { pasos: { titulo: string; detalle: string; f: number }[]; f_logo: number; logo: string; logo_ancho: number; logo_alto: number };
}
export interface Motion {
  diseno?: 'editorial';          // temas de maqueta fotografiada: sin banda opaca (paneles) y pastilla oscura (subtitulos)
  tipo?: 'paneles' | 'subtitulos' | 'miniatura' | 'anuncio' | 'parabola' | 'curso';     // que escena se renderiza (sin tipo: paneles)
  curso?: Curso;
  subtitulos?: Subtitulos;
  miniaturas?: Miniaturas;
  anuncio?: Anuncio;
  parabola?: Parabola;
  ancho: number; alto: number; fps: number; frames: number; orientacion: 'vertical' | 'horizontal';
  banda: { x: number; y: number; w: number; h: number };
  paleta: Paleta; icono_flujo: string; tramos: Tramo[]; paneles: Panel[];
  render?: { desde: number; hasta: number | null };
}
