# Catalogo de COMPONENTES 3D detallados de los dioramas (temas con TEMA["componentes"]). Sin bpy: lo usan el agente (para
# que Gemini elija) y la validacion; los modela blender/componentes.py, una funcion por nombre.
# Un componente VISTE una pieza del guion: ocupa su caja (ancho, fondo, alto) y conserva su sitio, sus mangueras, su
# animacion y su resalte. Por eso se puede poner a un guion ya escrito sin tocarlo (arte.json).
#   nombre: (que es y cuando usarlo, proporcion natural ancho:fondo:alto, palabras que lo sugieren en el nombre de la pieza)
CATALOGO = {
    "servidor": ("torre de servidor con cuchillas, ranuras y LED: aplicacion, backend, sistema propio", (1, 1, 1.5),
                 ("servidor", "server", "backend", "sistema", "aplicacion", "app", "host", "cluster", "computo", "mcp", "erp", "crm")),
    "base_datos": ("tres discos apilados con luz entre ellos: base de datos, almacen de datos, SIEM, memoria", (1, 1, 1.3),
                   ("base de datos", "basedatos", "datos", "database", "bd", "sql", "dynamo", "siem", "memoria", "historico", "warehouse")),
    "vectores": ("cubo de cristal con una nube de puntos unidos: base vectorial, embeddings, busqueda semantica", (1, 1, 1.1),
                 ("vector", "embedding", "semantic", "indice", "rag")),
    "cola": ("tubo de cristal tumbado con capsulas dentro: cola de mensajes, bandeja de espera, buffer", (2, 0.8, 0.8),
             ("cola", "queue", "sqs", "buffer", "bandeja", "espera", "kafka")),
    "modelo_ia": ("procesador con capas translucidas y nucleo encendido: LLM, modelo de IA, inferencia", (1, 1, 0.9),
                  ("llm", "modelo", "gpt", "gemini", "claude", "inferencia", "red neuronal", "ia generativa", "chip", "gpu")),
    "agente": ("robot de mesa con visor y ojos de luz: agente de IA, asistente, copiloto, orquestador", (1, 0.8, 1.2),
               ("agente", "asistente", "copiloto", "bot", "robot", "orquestador", "chatbot")),
    "api": ("modulo con un gran puerto circular encendido y conector: API, puerta de enlace, integracion, webhook", (1, 1, 1),
            ("api", "gateway", "puerto", "conector", "integracion", "webhook", "endpoint", "enlace")),
    "funcion": ("modulo pequeno con la lambda en relieve: funcion, herramienta, microservicio", (1, 1, 1),
                ("funcion", "lambda", "herramienta", "tool", "microservicio", "script")),
    "nube": ("nube blanca sobre un soporte: proveedor en la nube, SaaS, internet", (1.4, 0.8, 1), ("nube", "cloud", "aws", "azure", "saas", "internet")),
    "escudo": ("escudo grueso de pie: seguridad, proteccion, politica, EDR, antivirus", (1, 0.5, 1.2),
               ("escudo", "seguridad", "proteccion", "edr", "antivirus", "politica", "guardrail", "defensa", "privacidad")),
    "cortafuegos": ("muro de ladrillos con cristal delante: cortafuegos, filtro, WAF, limite", (1.4, 0.5, 1), ("cortafuegos", "firewall", "waf", "muro", "filtro", "bloqueo")),
    "boveda": ("caja fuerte con volante: secretos, credenciales, cifrado, cumplimiento", (1, 1, 1),
               ("boveda", "vault", "credencial", "secreto", "clave", "cifrado", "caja fuerte", "llave", "token")),
    "portatil": ("portatil abierto con la pantalla encendida: usuario, analista, desarrollador, aplicacion web", (1.4, 1, 0.9),
                 ("portatil", "laptop", "ordenador", "computador", "desarrollador", "web")),
    "movil": ("telefono de pie con mensajes: cliente, notificacion, chat", (0.7, 0.4, 1.3), ("movil", "telefono", "celular", "whatsapp", "notificacion", "cliente")),
    "monitor": ("pantalla de escritorio con graficas: panel de control, monitorizacion, resultados", (1.4, 0.6, 1.1),
                ("monitor", "panel", "dashboard", "tablero", "pantalla", "observabilidad", "metricas", "lista", "traza")),
    "ventana": ("ventana de aplicacion que flota, con barra, menu y graficas: aplicacion web, SIEM, CRM, ERP, Jira, consola", (1.2, 0.6, 1.2),
                ("ventana", "siem", "crm", "erp", "jira", "consola", "portal", "aplicacion web", "interfaz")),
    "conector": ("enchufe redondo pequeno: puerto, toma, conector fisico (piezas pequenas pegadas a otra)", (1, 1, 1), ("puerto", "conector", "enchufe", "toma")),
    "documento": ("hoja gruesa de pie con lineas: documento, informe, contrato, prompt", (0.8, 0.3, 1.1), ("documento", "informe", "contrato", "prompt", "politica", "manual", "reporte")),
    "ticket": ("ficha de pie con sello de aprobado: ticket, caso, incidencia, tarea hecha, evidencia", (0.8, 0.3, 1.1), ("ticket", "jira", "caso", "incidencia", "tarea", "evidencia", "resultado")),
    "correo": ("sobre grueso con aviso: correo, mensaje, phishing", (1.3, 0.4, 0.9), ("correo", "email", "mail", "mensaje", "phishing", "sobre")),
    "archivador": ("mueble de cajones: archivo, repositorio, base de conocimiento, almacenamiento", (1, 1, 1.2),
                   ("archivo", "archivador", "repositorio", "conocimiento", "almacenamiento", "s3", "bucket", "sharepoint", "carpeta", "wiki")),
    "persona": ("figura de una persona: usuario, analista, directivo, cliente", (0.7, 0.7, 1.3), ("persona", "usuario", "analista", "empleado", "humano", "gerente", "ciso", "manager", "equipo")),
    "aprobacion": ("consola con un gran pulsador: aprobacion humana, decision, control manual", (1, 1, 0.7), ("aprobacion", "aprobar", "decision", "human", "boton", "control", "validacion", "revision")),
    "proceso": ("maquina con engranajes: motor de reglas, automatizacion, transformacion, ETL", (1, 1, 1), ("proceso", "motor", "automatiza", "transforma", "etl", "regla", "pipeline", "workflow", "validador")),
    "buscador": ("lupa de cristal sobre documentos: busqueda, recuperacion, investigacion, analisis", (1, 1, 1), ("busca", "lupa", "recupera", "search", "analiza", "retriever", "investiga")),
    "coste": ("pilas de monedas: coste, ahorro, presupuesto, facturacion", (1, 1, 0.8), ("coste", "costo", "dinero", "ahorro", "moneda", "presupuesto", "factura", "pago")),
    "alerta": ("baliza con cupula encendida: alerta, incidente, amenaza, aviso", (1, 1, 1), ("alerta", "alarma", "incidente", "amenaza", "aviso", "ataque", "baliza")),
    "reloj": ("reloj de mesa: tiempo de respuesta, espera, plazo, latencia", (1, 0.5, 1.1), ("reloj", "tiempo", "latencia", "plazo", "sla")),
}
FORMAS_VESTIBLES = ("caja", "cilindro", "panel", "esfera", "disco", "cono", "capsula", "cerebro", "biohazard", "tubo")
TAM_CONECTOR = 0.03           # m: un puerto o conector pequeno se viste con el modelo 'conector'
TAM_MINIMO = 0.085            # m: por debajo de esto una pieza es un detalle (un puerto, un boton) y se queda como primitiva

def vocabulario():
    return "; ".join(f"{k}: {v[0]}" for k, v in CATALOGO.items())

def medidas(p):
    """Caja (ancho, fondo, alto) que ocupa una pieza del guion; el panel, que es una lamina, da fondo al componente."""
    f = p["forma"]; r = max(p.get("radio") or 0.0, (p.get("radio2") or 0.0) if f == "cono" else 0.0)
    if f == "caja": return p["ancho"], p["fondo"], p["alto"]
    if f == "panel": return p["ancho"], max(p.get("grosor") or 0.02, 0.42 * p["ancho"]), p["alto"]
    if f in ("cilindro", "disco", "cono", "tubo"): return 2 * r, 2 * r, p["alto"]
    if f in ("esfera", "capsula"): return 2 * r, 2 * r, max(2 * r, p.get("alto") or 0.0)
    if f == "cerebro": return 2.0 * r, 1.7 * r, 1.9 * r
    if f == "biohazard": return p["alto"], p["alto"], p["alto"]
    return None

def admite(p):
    """La pieza se puede vestir: forma con volumen propio, de pie, sin giro y que no sea un detalle diminuto."""
    if p["forma"] not in FORMAS_VESTIBLES: return False
    if es_conector(p): return True
    if any(abs(p.get(k) or 0) > 1 for k in ("rot_x", "rot_y")): return False
    m = medidas(p)
    return bool(m) and max(m) >= TAM_MINIMO and p.get("material") != "liquido"

def es_conector(p):
    """Pieza pequena que por su nombre es un puerto o un enchufe (vale girada: el modelo siempre mira al frente)."""
    m = medidas(p) if p["forma"] in FORMAS_VESTIBLES else None
    return bool(m) and TAM_CONECTOR <= max(m) < 0.12 and any(k in _norma(p["id"] + " " + p.get("nombre", "")) for k in ("puerto", "conector", "enchufe", "toma "))

def _norma(s):
    import unicodedata
    return " " + "".join(c for c in unicodedata.normalize("NFD", (s or "").lower()) if unicodedata.category(c) != "Mn").replace("_", " ") + " "

def sugerir(p, pistas=""):
    """Componente por reglas (sin IA), por las palabras del id y del nombre de la pieza y de sus carteles. None si nada encaja.
    Gana la palabra que aparece mas al final: en espanol el nucleo va delante, pero 'Servidor MCP SIEM' lo decide 'servidor'."""
    if not admite(p): return None
    if es_conector(p): return "conector"
    if p["forma"] == "biohazard": return "alerta"
    texto = _norma(p["id"] + " " + p.get("nombre", "")); mejor = None
    for origen, peso in ((texto, 2), (_norma(pistas), 1)):
        for k, (_, _, claves) in CATALOGO.items():
            for c in claves:
                i = origen.find(" " + c)
                if i >= 0:
                    puntos = (peso, len(c), -i)
                    if mejor is None or puntos > mejor[0]: mejor = (puntos, k)
        if mejor: break
    if mejor: return mejor[1]
    return {"cerebro": "modelo_ia", "panel": "monitor", "cilindro": "base_datos"}.get(p["forma"], "servidor" if p["forma"] == "caja" else None)
