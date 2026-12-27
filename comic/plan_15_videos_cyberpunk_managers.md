# Plan de Producción: 15 Vídeos de IA y LLMs para Managers (Tema Cyberpunk)

![Referencia: 15 Core Concepts](/home/kheiron/.gemini/antigravity-cli/brain/1ed37634-d673-4ff1-8060-dbf73f8bb063/.user_uploaded/uploaded_media_1794156672450.jpg)

Este plan adapta los **15 conceptos clave de IA y LLMs** de la imagen a una serie de vídeos explicativos diseñados específicamente para **Managers, Directores y Tomadores de Decisión** (no ingenieros), renderizados con [`agente_comic.py`](file:///home/kheiron/blender/comic/agente_comic.py) en **`--estilo tecnico --tema cyberpunk`** ([`cyberpunk.py`](file:///home/kheiron/blender/comic/blender/cyberpunk.py)).

> [!IMPORTANT]
> **Enfoque Ejecutivo (Para Managers, no Ingenieros):**
> - **Sin código ni fórmulas:** Cada concepto técnico se traduce a una **maqueta física de operaciones de negocio** (equipos, presupuestos, bóvedas de documentos, controles de calidad, garitas de aprobación y paneles de dirección).
> - **Foco en las ventajas:** Cada vídeo responde a 4 preguntas directivas: *¿Qué problema de negocio resuelve? ¿Cómo ahorra tiempo o dinero? ¿Cómo reduce el riesgo operativo? ¿Cuándo merece la pena invertir en ello?*
> - **RAG basado en Company Brain (`/home/kheiron/yorch/`):** El Vídeo #7 explica el RAG a través del flujo real de [`README.md`](file:///home/kheiron/yorch/README.md) y [`COMPANY_BRAIN.md`](file:///home/kheiron/yorch/doc/COMPANY_BRAIN.md): **compuerta de aprobación gratuita con presupuesto previo**, **triple base de datos local** (Qdrant + Memgraph + Postgres/Temporal) y **verificación determinista de citas** («el modelo propone y el código verifica»).

---

## 1. Configuración Visual y Técnica (`--tema cyberpunk`)

Todos los vídeos comparten la misma identidad visual definida en [`comic_parametros.py`](file:///home/kheiron/blender/comic/comic_parametros.py#L506-L512) y [`cyberpunk.py`](file:///home/kheiron/blender/comic/blender/cyberpunk.py):

| Parámetro | Valor | Justificación |
|---|---|---|
| `--estilo` | `tecnico` | Maqueta isométrica 3D que se construye de izquierda a derecha siguiendo el flujo de valor |
| `--tema` | `cyberpunk` | Mallas 3D con shader toon en 4 bandas + emisión, contornos `Line Art`, fondo casi negro con rejilla azul de neón, peanas con aro cian y mangueras de neón con bloom mínimo |
| **Motor de render** | `EEVEE` (impuesto por el tema) | Necesario para `Shader to RGB` del material toon; rinde a **~0,5 s/fotograma** a 1080p en la RTX 4060 |
| `--formato` / `--orientacion` | `3d` / `horizontal` (1920×1080, 24 fps) | Ideal para presentaciones ejecutivas, LinkedIn y YouTube (ajustable a `vertical` si se prefiere Reels/Shorts) |
| `--voz-narrador` / `--modelo-tts` | `Charon` / `gemini-2.5-pro-tts` | Tono documental claro y ejecutivo a `ritmo_voz=2.6` palabras/s |
| **Duración objetivo por vídeo** | `90–120 s` (~13–17 escenas) | ~20–25 min de render por vídeo en EEVEE (o `150 s` si se desea profundizar más). **En LinkedIn, corte de 30–45 s** con la cifra antes del segundo 15 (ver §6); el completo, para YouTube |

> [!TIP]
> **Reglas de diseño geométrico para el tema `cyberpunk`:**
> 1. Cada componente principal descansa sobre su **`peana`** (`z=0`, `alto=0.04`) y la pieza empieza en `z=0.04`.
> 2. **Paleta de alto contraste sobre fondo negro:** Usar `verde` (núcleo/agente/éxito), `morado` (bases de datos/memoria), `naranja`/`amarillo` (procesadores/filtros), `cielo`/`azul` (modelos/nube), `rojo` (riesgos/alertas/garitas de control), `lima` (aciertos/ahorro/prefijos) y `metal`/`blanco` (soportes/documentos). **Evitar `negro` y `gris_oscuro` en piezas grandes.**
> 3. **Mangueras de neón (`azul_neon`)** de borde a borde a `z=0.06–0.10`, sin atravesar piezas.

```mermaid
flowchart LR
    G["0. Guion (Gemini)\nEnfoque Manager + Ventajas"] --> D["Detalles (Adornos en Malla)\nPantallas, LEDs, Carteles"]
    D --> O["1. Objetos + 2. Rig\nPeanas cian + Mallas Toon"]
    O --> A["3. Audio TTS + 4. Animación\nEfectos GP (flujo, rayo, reloj)"]
    A --> P["Previa (--sin-revision)\nControl visual de hoja.png"]
    P --> R["5. Render EEVEE (~0,5s/f)\n+ Montaje Final MP4/GIF"]
```

---

## 2. Plan Detallado de los 15 Vídeos (Escalera de Valor para Managers)

### Bloque I: Fundamentos de Negocio y Productividad Inmediata (Vídeos 1–4)

#### Vídeo 1: ¿Qué es el Aprendizaje por Refuerzo (Reinforcement Learning)?
* **Subtítulo ejecutivo:** *Cómo la IA aprende a tomar mejores decisiones de negocio a base de recompensas y límites.*
* **El dolor del Manager:** Las reglas fijas quedan obsoletas rápido cuando cambia el mercado (precios dinámicos, rutas logísticas, retención de clientes), pero dejar que un modelo decida sin rumbo es peligroso.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Simulador de Entorno / Mercado (`x=-1.8`):** Escenario con cajas móviles `metal` y `cielo` que representan pedidos, tráfico o demanda cambiante.
  2. **Motor de Decisión RL (`x=-0.5`):** Cubo `verde` sobre peana amplia que prueba una acción (asignar ruta o ajustar oferta) unido por mangueras de ida y vuelta.
  3. **Barrera de Políticas / Guardrails (`x=0.4`, `y=0.7`):** Garita `roja` con barrera que bloquea acciones fuera de presupuesto o margen.
  4. **Marcador de Recompensa / ROI (`x=0.7`, `y=-0.6`):** Torre de cilindros `lima` (puntos de beneficio/satisfacción) y alerta `roja` (penalización por coste o demora).
  5. **Panel Ejecutivo de Optimización (`x=1.8`):** Monitor `metal` con gráfica ascendente.
* **Recorrido y efectos:**
  - *Bloque A (Prueba y error seguro en simulador):* El motor lanza acciones (`flujo`); las malas decisiones reciben `rechazo` y las buenas suman bloques `lima` (`aprobado`).
  - *Bloque B (Alineación con objetivos del negocio — RLHF):* Cómo el feedback humano afina el comportamiento del modelo sin programar miles de reglas manuales.
* **Ventajas clave para el Manager:**
  1. **Optimización continua:** Descubre estrategias de ahorro y conversión que los equipos humanos no ven.
  2. **Entrenamiento sin riesgo real:** Aprende primero en simulación antes de tocar clientes reales.
  3. **Alineación con KPIs:** El negocio define qué se premia (margen, velocidad, seguridad) y qué se penaliza.

---

#### Vídeo 2: Arquitecturas Multi-Agente (Multi-Agent Architectures)
* **Subtítulo ejecutivo:** *Por qué un equipo de especialistas digitales coordinados supera a un único modelo gigante.*
* **El dolor del Manager:** Pedirle a un solo prompt gigante que investigue, redacte, revise cumplimiento legal y actualice el ERP produce resultados mediocres, lentos, caros y difíciles de auditar.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Bandeja de Entrada de Operaciones (`x=-2.0`):** Portátil `cielo` que recibe un caso complejo de cliente.
  2. **Agente Coordinador / Orquestador (`x=-0.9`):** Servidor central `verde` que descompone el problema y reparte tareas.
  3. **Trío de Agentes Especialistas en Paralelo (`x=0.2`, en tres filas Y):**
     - Agente Financiero (cubo `naranja` + cilindro de datos `morado`).
     - Agente de Cumplimiento / Legal (cubo `rojo` con escudo).
     - Agente Técnico / Operaciones (cubo `cielo`).
  4. **Agente Verificador / Auditor (`x=1.2`):** Garita `amarillo` que consolida las tres respuestas.
  5. **Entrega al Cliente / ERP (`x=2.0`):** Monitor `metal` con baliza `lima`.
* **Recorrido y efectos:**
  - El Orquestador dispara `flujo` simultáneo a los 3 especialistas; cada uno trabaja en paralelo (`rayo`) con un modelo más pequeño y barato; el Auditor valida (`aprobado`) o pide corrección a uno solo sin repetir todo el trabajo.
* **Ventajas clave para el Manager:**
  1. **Menor coste operativo:** Usa modelos pequeños y económicos para subtareas rutinarias y reserva el modelo caro solo donde hace falta.
  2. **Velocidad por paralelismo:** Tres análisis que tardaban 30 s en serie se resuelven en 10 s a la vez.
  3. **Responsabilidad y mantenimiento modular:** Si cambia la normativa legal, solo actualizas el agente de cumplimiento sin romper finanzas ni operaciones.

---

#### Vídeo 3: Cómo Funcionan los Asistentes de Chat con IA (How AI Chat Assistants Work)
* **Subtítulo ejecutivo:** *Qué ocurre realmente detrás de la ventana de chat corporativa y cómo convertirla en retorno de inversión.*
* **El dolor del Manager:** Muchos directivos creen que un asistente corporativo es «una caja mágica que sabe todo» o, al contrario, un simple chatbot de árbol de decisión antiguo.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Empleado / Cliente (`x=-2.0`):** Portátil `blanco` enviando una consulta.
  2. **Filtro de Seguridad y Privacidad / DLP (`x=-1.1`):** Garita `roja` que anonimiza datos sensibles antes de salir.
  3. **Ensamblador de Contexto e Historial (`x=-0.2`):** Bandeja `metal` donde se apilan 3 fichas: rol de la empresa (`lima`), historial de conversación (`cielo`) y datos del usuario (`naranja`).
  4. **Cerebro LLM (`x=0.8`):** Esfera `azul` sobre pedestal `metal` que genera la respuesta token a token.
  5. **Verificador de Políticas y Respuesta (`x=1.8`):** Panel `verde` que entrega la respuesta limpia al usuario (`flujo_vuelta`).
* **Recorrido y efectos:**
  - La consulta pasa el filtro (`aprobado`), se une a las fichas de contexto e historial (el modelo no tiene memoria propia: lee la bandeja en cada turno), el LLM responde (`ondas`, `rayo`) y vuelve al usuario.
* **Ventajas clave para el Manager:**
  1. **Disponibilidad 24/7 con coste marginal mínimo:** Absorbe el 70–80 % de consultas repetitivas de soporte o RR. HH.
  2. **Protección de datos corporativos:** Con una pasarela intermedia, ningún dato confidencial se filtra para entrenar modelos públicos.
  3. **Consistencia de marca y políticas:** Todos los empleados y clientes reciben respuestas alineadas con las reglas vigentes.

---

#### Vídeo 4: Flujo de Desarrollo de Software con IA 101 (AI Coding Workflow 101)
* **Subtítulo ejecutivo:** *Cómo multiplicar la velocidad de tu equipo de ingeniería sin llenar producción de deuda técnica.*
* **El dolor del Manager:** El miedo a que la IA escriba código rápido pero inseguro o difícil de mantener, o que los desarrolladores pierdan más tiempo corrigiendo que programando.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Especificación de Producto / Ticket (`x=-2.0`):** Panel `blanco` con bloques de requisitos claros.
  2. **Estación de Diseño + Copiloto IA (`x=-0.9`):** Servidor `cielo` junto a repisa de arquitectura que genera el código base y sus pruebas (`flujo`).
  3. **Túnel de Pruebas Automáticas y Seguridad (`x=0.2`):** Tubo transparente (`rayos_x`) con escáneres `naranja` y `morado` donde pasan las piezas de código.
  4. **Compuerta de Revisión Humana (Tech Lead) (`x=1.1`):** Garita `roja` con barrera en bisagra y consola de revisión.
  5. **Despliegue a Producción (`x=2.0`):** Servidor `verde` con baliza `lima`.
* **Recorrido y efectos:**
  - *Antes vs. Ahora:* La IA redacta el borrador y los tests en segundos (`rayo`); el túnel automático detecta un fallo (`alerta`, `rechazo`) y la IA lo corrige en bucle antes de molestar al ingeniero senior; el humano aprueba (`aprobado`) la arquitectura y se despliega.
* **Ventajas clave para el Manager:**
  1. **Time-to-Market acelerado:** De semanas a días en prototipos, migraciones y pruebas unitarias.
  2. **Ingenieros senior enfocados en negocio:** Menos tiempo en código repetitivo (*boilerplate*) y más en arquitectura y producto.
  3. **Riesgo controlado:** La IA propone rápido, pero las pruebas automáticas y la compuerta humana gobiernan qué llega a producción.

---

### Bloque II: Diseño de Agentes y Conocimiento Verificado con Company Brain (Vídeos 5–7)

#### Vídeo 5: Cómo Diseñar un Agente de IA (How to Design an AI Agent)
* **Subtítulo ejecutivo:** *Los 4 pilares que todo Manager debe exigir antes de aprobar un proyecto de Agente de IA.*
* **El dolor del Manager:** Proyectos de IA que fracasan porque se diseñan como «un agente para todo» sin límites claros, sin permisos acotados y sin forma de medir el éxito.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Pilar 1 — Misión y Alcance Acotado (`x=-1.9`):** Panel `lima` con objetivo único y medible.
  2. **Pilar 2 — Cerebro + Instrucciones de Negocio (`x=-0.7`):** Esfera `azul` sobre pedestal con manual de reglas `amarillo`.
  3. **Pilar 3 — Caja de Herramientas con Permisos Mínimos (`x=0.4`, delante/detrás):** Dos cajas `naranja` con tapa (lectura de CRM permitida `aprobado`, borrado de base de datos bloqueado con candado `rojo`).
  4. **Pilar 4 — Cortafuegos de Presupuesto y Escalado Humano (`x=1.6`):** Garita `roja` con contador de límite de pasos (`reloj`) y desvío a consola de supervisor.
* **Recorrido y efectos:**
  - Se montan los 4 pilares mostrando qué pasa cuando un agente tiene herramientas sin control (`alerta`) frente a un agente diseñado con permisos mínimos, tope de gasto por tarea y escalado humano automático.
* **Ventajas clave para el Manager:**
  1. **Previsibilidad financiera:** Tope máximo de llamadas y coste por tarea (ningún bucle infinito quema el presupuesto).
  2. **Seguridad por diseño:** El agente solo puede ejecutar las acciones explícitamente autorizadas.
  3. **Adopción progresiva:** Empieza como asistente en modo borrador y gana autonomía conforme demuestra fiabilidad.

---

#### Vídeo 6: Cómo Funcionan las Bases de Datos Vectoriales (How Vector Databases Work)
* **Subtítulo ejecutivo:** *Del «Ctrl+F» que fracasa si cambias una palabra al mapa inteligente que busca por significado.*
* **El dolor del Manager:** Los empleados pierden horas buscando contratos, incidencias o manuales porque el buscador tradicional solo encuentra coincidencias exactas de palabras («reembolso» no encuentra «devolución de importe»).
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Documentos y Consultas de Distinto Vocabulario (`x=-2.0`):** Fichas `blanco` y `amarillo` («cancelación de póliza», «baja de seguro», «rescisón contractual»).
  2. **Traductor de Significado / Embedding (`x=-0.9`):** Cubo `naranja` que convierte cada texto en coordenadas de significado (`flujo`).
  3. **Cámara Vectorial 3D (p. ej. Qdrant) (`x=0.3`):** Carcasa transparente grande (`rayos_x`) sobre peana `morado` con esferas agrupadas por regiones de color: zona legal (`azul`), zona finanzas (`verde`), zona soporte (`lima`).
  4. **Filtro de Umbral y Permisos (`x=1.4`):** Barrera `roja`/`verde` que descarta lo que no supera el umbral de relevancia.
  5. **Resultado Relevante al Instante (`x=2.0`):** Monitor `metal` con `rayo` y `aprobado`.
* **Recorrido y efectos:**
  - Una búsqueda tradicional falla (`rechazo`) porque no coincide la palabra exacta; al pasar por la base de datos vectorial, la consulta aterriza en el mismo clúster de significado dentro del cubo transparente (`rayos_x`, `ondas`) y recupera el documento exacto en milisegundos (`rayo`).
* **Ventajas clave para el Manager:**
  1. **Ahorro de horas de búsqueda interna:** Encuentra información aunque esté escrita con otros términos o incluso en otro idioma.
  2. **Detección de duplicados ocultos:** Identifica al instante documentos, tickets o cláusulas repetidas en la empresa.
  3. **Filtro contra respuestas inventadas:** Si ningún documento está cerca en el mapa de significado, el sistema sabe que no tiene la respuesta antes de gastar en el LLM.

---

#### Vídeo 7: Cómo Funciona RAG en el Mundo Real — Caso *Company Brain* (`@/home/kheiron/yorch/`)
* **Subtítulo ejecutivo:** *Cómo interrogar los documentos de tu empresa con citas verificadas al 100 %, privacidad local y presupuesto aprobado antes de gastar un céntimo.*
* **El dolor del Manager:** En un RAG convencional «de juguete», subes miles de PDFs y hojas de cálculo a ciegas:
  1. **La factura llega por sorpresa** (corregir y extraer texto con IA cuesta mucho más que vectorizar, como demuestra la medición real de [`README.md`](file:///home/kheiron/yorch/README.md#L33-L55): corregir un libro se lleva el **65 % del coste** frente al 6 % de los embeddings, o extraer semántica de un lote de 37 documentos factura **$19.75**).
  2. **Nadie verifica las citas:** El modelo redacta un párrafo convincente pero mezcla fragmentos rotos o inventa referencias que no están en tus documentos.
  3. **Pérdida de control de datos:** Tus documentos acaban dispersos en servicios externos.
* **Arquitectura real de [`/home/kheiron/yorch/`](file:///home/kheiron/yorch/README.md) llevada a Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Fuentes Documentales de la Empresa (`x=-2.1`, `y=0.0`):** Pila de bloques `blanco` y `cielo` (PDFs, Word, Excel, vídeos) que entran al espacio local (`docaget/`).
  2. **Etapa Gratuita de Extracción, Perfilado y Troceado Exacto (`x=-1.3`, `y=0.0`):** Procesador `metal`/`cielo` que calcula la huella SHA-256 (si un documento está repetido en dos carpetas, cuesta **$0** reimportarlo), detecta la estructura sin usar IA de pago y corta fragmentos con posiciones exactas al byte.
  3. **Compuerta de Aprobación y Presupuesto Previo — *The Free Approval Gate* (`x=-0.5`, `y=0.0`):** Garita `roja` con barrera en bisagra unida hacia delante (`y=0.85`) a la **Consola del Manager** (monitor `metal` con pantalla de costes e interruptores por etapa: *Corrección LLM*, *Embeddings*, *Extracción Semántica*). **Nada se paga hasta que el Manager revisa el rango de coste y las alertas estructurales y pulsa aprobar.**
  4. **Motor Durable y Catálogo de Costes (Temporal + Postgres) (`x=0.3`, `y=-0.8`):** Cilindros `naranja` y `morado` detrás del flujo que guardan cada paso y cada céntimo gastado: si un proceso de 20 minutos se interrumpe, se retoma sin volver a pagar.
  5. **Doble Motor de Conocimiento Local (`x=0.4`, `y=0.0` y `y=0.75`):**
     - **Qdrant (Búsqueda Híbrida Vectorial + Palabras Clave BM25):** Cilindros `morado` con `rayos_x` que buscan qué pasajes hablan del tema y aplican un suelo de similitud (`0.60`) para declarar *Fuera de Corpus* si el tema no existe en la biblioteca.
     - **Memgraph (Grafo de Conceptos y Afirmaciones en Memoria):** Esfera transparente con nodos interconectados (`verde` y `cielo`) que responde en milisegundos (177 ms) *qué documentos comparten un concepto* y si un documento **afirma, rechaza o cita a un tercero**.
  6. **Generador con Verificador Determinista por Código (`x=1.4` → `x=2.1`):** Esfera LLM `azul` seguida de una **Aduana de Verificación de Citas** (caja `verde` con escáner): **el modelo propone y el código verifica**. Cada cita se comprueba contra los pasajes realmente recuperados; las citas inventadas se descartan y, si una respuesta queda sin respaldo, devuelve *Evidencia Insuficiente* en lugar de engañar al directivo.

```mermaid
flowchart LR
    Doc["1. Documentos Locales\n(PDF, XLSX, Vídeo)"] --> Free["2. Extracción + Huella SHA256\n+ Troceado Exacto ($0)"]
    Free --> Gate{"3. Compuerta de Aprobación\nPrevisualización + Rango de Coste\n+ Interruptores por Etapa"}
    Gate -- "Aprobado por Manager" --> DBs["4. Indexación Local Durable (Temporal)\n• Qdrant (Híbrido Dense + BM25)\n• Memgraph (Grafo Conceptos + Claims)\n• Postgres (Catálogo + Coste Real)"]
    DBs --> Ask["5. Consulta con Umbral (0.60)\n+ Plantillas de Grafo Seguras"]
    Ask --> Verif["6. El Modelo Propone,\nel Código Verifica Citas\n(Cita exacta o Evidencia Insuficiente)"]
```

* **Recorrido de escenas del Vídeo 7:**
  - *Montaje:* Se presenta la maqueta de **Company Brain** destacando que todo vive en tu máquina (`127.0.0.1`).
  - *Bloque A (Transparencia financiera antes de gastar):* Entran los documentos, pasan gratis por extracción y se detienen en la **Compuerta Roja** (`reloj`). En la consola del Manager se ve qué etapa encarece la factura (p. ej. desactivar corrección o semántica si no hace falta) y el Manager da `aprobado`, abriendo la barrera.
  - *Bloque B (Por qué tres bases de datos):* Los fragmentos viajan a **Qdrant** (¿de qué trata este pasaje?), **Memgraph** (¿qué libros conectan esta idea y qué afirman exactamente?) y **Postgres** (¿qué hay en el catálogo y cuánto costó?).
  - *Bloque C (El modelo propone, el código verifica):* Entra una pregunta del directivo. Primero el filtro de **Qdrant** frena preguntas fuera de la biblioteca (`rechazo` limpio = *Off Corpus*). Cuando hay datos, combina vectores + grafo, el LLM redacta con citas y la **Aduana de Código** comprueba cada cita contra el texto real (`aprobado`, `rayo`), entregando una respuesta auditable al 100 %.
* **Ventajas clave para el Manager:**
  1. **Cero facturas sorpresa:** Ves la estructura y apruebas el presupuesto etapa por etapa antes de gastar un solo token.
  2. **Cero alucinaciones encubiertas:** El código verifica cada cita palabra por palabra; si no hay pruebas en tus documentos, el sistema lo declara abiertamente (*insufficient evidence* / *off corpus*).
  3. **Visión transversal del conocimiento (Grafo + Vectores):** No solo responde preguntas puntuales, sino que revela qué informes o libros de toda la empresa conectan los mismos conceptos.
  4. **Soberanía de datos y resiliencia:** Bases de datos y catálogo en local, con flujos durables que nunca cobran dos veces si hay un corte.

---

### Bloque III: Calidad, Fundamentos de Coste y Memoria Operativa (Vídeos 8–10)

#### Vídeo 8: Evaluaciones de LLMs — Conceptos Clave (LLM Evals: Core Concepts)
* **Subtítulo ejecutivo:** *Si no puedes medir la calidad de tu IA automáticamente, no puedes cambiar de modelo ni bajar costes sin ir a ciegas.*
* **El dolor del Manager:** Cada vez que el proveedor actualiza el modelo o alguien toca el prompt, nadie sabe si el sistema ha mejorado o si ha empezado a fallar en casos críticos hasta que se quejan los clientes.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Banco de Casos Reales / Golden Dataset (`x=-2.0`):** Repisa `morado` con fichas doradas (`amarillo`) de preguntas reales y sus respuestas esperadas.
  2. **Candidato en Pruebas (Nuevo Prompt o Modelo más barato) (`x=-0.9`):** Esfera `cielo` sobre peana.
  3. **Tribunal de Evaluación Automática (`x=0.2`):** Tres módulos en paralelo:
     - Reglas exactas de código / citas (`verde`).
     - Juez LLM de fidelidad y tono (`naranja`).
     - Medidor de latencia y coste por respuesta (`lima`).
  4. **Compuerta de Despliegue (`x=1.2`):** Garita `roja` que compara la puntuación contra la versión en producción.
  5. **Panel de Decisión del Manager (`x=2.0`):** Monitor `metal` que muestra «Misma calidad, 60 % menos de coste → Aprobado».
* **Recorrido y efectos:**
  - Pasan 100 casos de prueba en segundos (`flujo`, `rayo`). Si un cambio rompe la precisión, la garita da `rechazo` y `alerta` antes de tocar un solo cliente; si mantiene la calidad bajando el precio, da `aprobado`.
* **Ventajas clave para el Manager:**
  1. **Libertad para cambiar a modelos más baratos:** Puedes probar si un modelo 5 veces más económico rinde igual en tu caso de uso con datos reales, no con opiniones.
  2. **Detección temprana de regresiones:** Ningún cambio sale a producción si baja la precisión o inventa datos.
  3. **Justificación de ROI ante dirección:** Métricas objetivas de precisión, coste y velocidad en cada versión.

---

#### Vídeo 9: Conceptos de LLMs en Profundidad para Managers (LLM Concepts: A Deep Dive)
* **Subtítulo ejecutivo:** *Las 4 palancas que determinan tu factura, tu velocidad y la fiabilidad de tus proyectos con IA.*
* **El dolor del Manager:** Términos como *tokens*, *ventana de contexto*, *temperatura* o *tiempo al primer token* suenan técnicos, pero son directamente las líneas de la factura y de la experiencia del cliente.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Troceadora de Tokens y Taxímetro (`x=-2.0`):** Caja `naranja` donde entran documentos y salen pequeñas fichas (`flujo`): se paga por ficha leída (entrada, más barata) y por ficha escrita (salida, más cara y lenta).
  2. **Mesa de Trabajo / Ventana de Contexto (`x=-0.7`):** Bandeja `metal` con capacidad limitada: si la llenas de paja, sube la factura, sube la espera (`reloj`) y el modelo pierde atención en el centro.
  3. **Dial de Creatividad / Temperatura (`x=0.5`):** Cilindro regulador sobre el LLM (`azul`): a cero da respuestas deterministas para finanzas/auditoría (`aprobado`); alto da variedad para marketing/ideación.
  4. **Selector de Tamaño de Modelo (`x=1.7`):** Esfera pequeña rápida (`lima`, `rayo`) frente a esfera grande de razonamiento profundo (`morado`, `reloj`).
* **Recorrido y efectos:**
  - Se accionan las 4 palancas en la maqueta viendo el impacto inmediato en velocidad (`rayo` vs `reloj`), precisión (`aprobado`) y coste.
* **Ventajas clave para el Manager:**
  1. **Control directo del presupuesto:** Entender por qué limitar la longitud de salida y limpiar la entrada reduce la factura a una fracción.
  2. **Fiabilidad donde importa:** Exigir temperatura baja y salidas estructuradas en procesos críticos de negocio.
  3. **Experiencia de usuario óptima:** Elegir el tamaño de modelo adecuado según si el cliente espera en vivo (1 segundo) o es un análisis nocturno.

---

#### Vídeo 10: Memoria y Estado en Agentes de IA (AI Agent Memory & State)
* **Subtítulo ejecutivo:** *Cómo lograr que tus agentes recuerden a cada cliente, retomen procesos de varios días y nunca pierdan el hilo ante un fallo.*
* **El dolor del Manager:** Un sistema que olvida quién es el cliente en cada llamada, o que si sufre un corte a mitad de un trámite largo tiene que empezar de cero (cobrando dos veces y frustrando al usuario).
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Interacción del Cliente / Operación en Curso (`x=-2.0`):** Portátil `cielo` con identificador de caso.
  2. **Memoria de Corto Plazo / Estado de Trabajo (`x=-0.9`, `y=0.6`):** Bandeja `metal` con fichas del trámite actual.
  3. **Agente Operativo (`x=-0.3`, `y=0.0`):** Servidor `verde` en el centro.
  4. **Checkpointer / Estado Durable Paso a Paso (`x=0.4`, `y=-0.8`):** Base de datos `morado` (tres cilindros) donde se guarda una foto exacta en cada paso.
  5. **Memoria de Largo Plazo / Perfil e Histórico (`x=1.2`, `y=0.6`):** Bóveda `azul` con preferencias del cliente y casos resueltos en el pasado.
  6. **Resultado Personalizado y Auditable (`x=2.0`):** Monitor `metal` con `aprobado`.
* **Recorrido y efectos:**
  - El agente avanza paso a paso guardando fichas en el Checkpointer `morado`; se simula una caída o pausa de 24 h (`alerta`, `reloj`) y el proceso se restaura exactamente en el paso 3 sin repetir los pasos 1 y 2 (`rayo`, `aprobado`), además de consultar preferencias históricas del cliente.
* **Ventajas clave para el Manager:**
  1. **Tolerancia total a fallos sin sobrecoste:** Si un servidor cae o una API externa tarda horas, no se pierde el trabajo ni se vuelve a pagar lo ya procesado.
  2. **Auditoría y «Time-Travel»:** Puedes inspeccionar exactamente qué sabía el agente en el minuto en que tomó una decisión.
  3. **Atención hiper-personalizada:** El sistema aprende preferencias y políticas aplicadas en casos anteriores sin reentrenar el modelo.

---

### Bloque IV: Integración Empresarial, Agentes en Acción y Arquitectura en Producción (Vídeos 11–15)

#### Vídeo 11: Cómo Funciona MCP — Model Context Protocol (How MCP Works)
* **Subtítulo ejecutivo:** *El «USB-C de la Inteligencia Artificial» que evita rehacer integraciones cada vez que cambias de modelo o de herramienta.*
* **El dolor del Manager:** Si tienes 4 aplicaciones de IA (chat interno, copiloto de ventas, agente de soporte, automatización) y 5 sistemas (CRM, ERP, Jira, Base de Datos, Correo), el equipo de TI acaba construyendo y manteniendo 20 conectores a medida que se rompen constantemente.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Aplicaciones y Modelos de IA (`x=-1.9`, tres piezas en Y):** Asistente de dirección (`azul`), Agente de Soporte (`verde`) y Copiloto de Operaciones (`cielo`).
  2. **Bus Estándar MCP — El Conector Universal (`x=-0.1`):** Gran concentrador central `lima`/`metal` con puertos estandarizados y control de permisos.
  3. **Sistemas Corporativos con su Servidor MCP (`x=1.7`, tres piezas en Y):** Base de datos ERP (`morado`), CRM de Clientes (`naranja`) y Repositorio Documental (`blanco`).
* **Recorrido y efectos:**
  - Primero se muestra el caos de cables cruzados (`alerta`); luego entra el concentrador MCP: cada sistema expone una sola vez sus datos y herramientas bajo el estándar MCP, y cualquier agente autorizado se conecta al instante (`flujo`, `flujo_vuelta`, `rayo`, `aprobado`), e incluso puedes cambiar el modelo de IA sin tocar ni un conector.
* **Ventajas clave para el Manager:**
  1. **Reducción drástica de costes de integración TI:** De $N \times M$ integraciones a medida a un único conector reutilizable por sistema.
  2. **Cero dependencia de proveedor (*Vendor Lock-in*):** Cambias de proveedor de IA mañana y todas tus herramientas corporativas siguen funcionando igual.
  3. **Gobernanza centralizada:** Un único punto donde auditar y controlar qué datos expone cada sistema de la empresa a la IA.

---

#### Vídeo 12: Cómo Funcionan los Agentes de IA (How AI Agents Work)
* **Subtítulo ejecutivo:** *La diferencia entre un Chatbot que solo redacta textos y un Agente que investiga, ejecuta en tus sistemas y verifica el resultado.*
* **El dolor del Manager:** Confundir un chat pasivo (donde el humano sigue haciendo todo el trabajo de copiar, pegar y comprobar en 4 pantallas) con un agente autónomo que cierra el ciclo operativo completo.
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Disparador de Negocio (`x=-2.0`):** Alerta de rotura de stock o reclamación de pedido (`rojo`/`naranja`).
  2. **Núcleo del Agente — Ciclo Percibir → Razonar → Actuar → Observar (`x=-0.4`):** Carcasa transparente (`rayos_x`) sobre peana amplia con una esfera `azul` (razonamiento), un planificador de pasos (`lima`) y un bucle interno de verificación.
  3. **Herramientas de Consulta y Acción (`x=0.6`, delante y detrás):** Base de datos de inventario (`morado`), API de logística (`naranja`) y sistema de notificaciones (`cielo`).
  4. **Resultado Cerrado de Punta a Punta (`x=1.9`):** Monitor `metal` con orden de reposición emitida y confirmada (`aprobado`).
* **Recorrido y efectos:**
  - Entra el incidente; dentro del agente (`rayos_x`) se traza el plan, consulta el inventario (`flujo`, `flujo_vuelta`), detecta que el proveedor A no tiene stock (`rechazo`), consulta automáticamente al proveedor B (`aprobado`), prepara el pedido y entrega el caso resuelto (`rayo`).
* **Ventajas clave para el Manager:**
  1. **De asistir tareas a resolver procesos completos:** El equipo humano pasa de operador manual a supervisor de excepciones.
  2. **Adaptación ante imprevistos:** Si una consulta falla o falta un dato, el agente busca la alternativa dentro de sus reglas en lugar de detenerse con un error rígido.
  3. **Escalabilidad elástica en picos de demanda:** Puede absorber un pico de 1 000 incidencias nocturnas sin ampliar plantilla de guardia.

---

#### Vídeo 13: ¿Qué es la Ingeniería de Contexto? (What Is Context Engineering?)
* **Subtítulo ejecutivo:** *Por qué el éxito de la IA no depende de «escribir una frase ingeniosa», sino de qué información de negocio le entregas, en qué orden y cómo la cacheas.*
* **El dolor del Manager:** Equipos que culpan al modelo de IA cuando falla, sin darse cuenta de que le están enviando datos incompletos, desordenados o mezclando instrucciones fijas con datos variables (invalidando la caché y multiplicando la factura por 10).
* **Maqueta Cyberpunk (Izquierda → Derecha):**
  1. **Fuentes Crudas de la Empresa (`x=-2.0`):** Cajas `metal`, `morado` y `naranja` (reglas del negocio, documentos RAG, estado del cliente, herramientas disponibles).
  2. **Ensamblador de Contexto y Pila Ordenada (`x=-0.6`):** Repisa con la **Pila del Contexto**: abajo tres bloques `lima` fijos e idénticos (instrucciones de negocio, definiciones de herramientas, manuales base = **el Prefijo**) y arriba un bloque `blanco` pequeño (el caso actual que cambia).
  3. **Caché de Prefijos / Prompt Caching (`x=0.5`, `y=-0.75`):** Repisa `cielo` donde se guarda el prefijo `lima` para no volver a pagarlo ni procesarlo en cada llamada.
  4. **Cerebro LLM (`x=0.8`, `y=0.0`):** Esfera `azul`.
  5. **Respuesta Precisa y Económica (`x=1.9`):** Monitor `metal` con `rayo` y `aprobado`.
* **Recorrido y efectos:**
  - Muestra cómo meter ruido o cambiar una simple fecha al principio del contexto rompe la caché (`alerta`); en cambio, al estructurar primero el prefijo fijo `lima` (que se guarda en la repisa de caché) y enviar solo el bloque variable `blanco`, el modelo acierta a la primera costando hasta un **90 % menos** en ese bloque y respondiendo mucho más rápido (`rayo`).
* **Ventajas clave para el Manager:**
  1. **Ahorro directo de hasta el 80–90 % en tokens repetidos:** Aprovecha el *Prompt Caching* manteniendo estables las reglas y manuales al inicio.
  2. **Mayor tasa de acierto sin cambiar de modelo:** Un modelo estándar con el contexto exacto y limpio supera al modelo más caro del mercado alimentado con basura.
  3. **Menor latencia percibida por el usuario:** Menos ruido que procesar equivale a respuestas en una fracción del tiempo.

---

#### Vídeo 14: Patrones Agénticos Explicados de Forma Sencilla (Agentic Patterns, Simply Explained)
* **Subtítulo ejecutivo:** *Los 4 planos de construcción probados para automatizar procesos de negocio con fiabilidad industrial.*
* **El dolor del Manager:** Intentar resolver todos los problemas con un agente libre e impredecible cuando el 90 % de los casos de negocio se resuelven mejor combinando 4 patrones estructurados y predecibles.
* **Maqueta Cyberpunk (Izquierda → Derecha, los 4 patrones en secuencia):**
  1. **Patrón 1 — Enrutador Inteligente (Routing) (`x=-1.9`):** Cono/embudo `cielo` que clasifica la entrada y envía lo fácil a una vía rápida barata (`lima`, `rayo`) y lo complejo a un especialista (`azul`).
  2. **Patrón 2 — Paralelización (Fan-out / Fan-in) (`x=-0.7`):** Tres cubos `naranja` en paralelo que analizan riesgo, coste y plazo al mismo tiempo.
  3. **Patrón 3 — Ejecutor + Revisor (Generator-Verifier / Evaluator) (`x=0.5`):** Un cubo redactor `azul` frente a un inspector `amarillo` con bucle corto: si el borrador incumple una regla, vuelve atrás una vez hasta obtener `aprobado`.
  4. **Patrón 4 — Compuerta Human-in-the-Loop (`x=1.7`):** Garita `roja` con barrera y consola del Manager: si el importe supera el umbral, pausa sin bloquear servidores (`reloj`), espera el clic del directivo (`aprobado`) y ejecuta.
* **Recorrido y efectos:**
  - Un caso real recorre los 4 módulos de izquierda a derecha mostrando cómo cada patrón aporta velocidad, calidad o control ejecutivo.
* **Ventajas clave para el Manager:**
  1. **Previsibilidad frente al caos:** Combinas la flexibilidad de la IA con el control determinista de un proceso industrial.
  2. **Calidad autoverificada:** El patrón Ejecutor-Revisor atrapa errores antes de que ningún cliente o empleado los vea.
  3. **Gobernanza en decisiones de alto impacto:** La compuerta humana garantiza que ningún reembolso, contrato o acción crítica se ejecute sin autorización cuando supera el umbral definido.

---

#### Vídeo 15: Diseño de Sistemas de IA en Producción 101 (ML / AI System Design 101)
* **Subtítulo ejecutivo:** *De la demo que impresiona en una reunión al sistema empresarial que ahorra dinero todos los días sin caerse.*
* **El dolor del Manager:** El 80 % de los prototipos de IA funcionan genial en el portátil de una demo con 10 peticiones, pero al pasar a 10 000 usuarios reales se disparan los costes, suben los tiempos de espera y nadie detecta cuándo el sistema falla.
* **Maqueta Cyberpunk Completa de Producción (Izquierda → Derecha):**
  1. **Cola de Entrada y Absorción de Picos (`x=-2.1`):** Tubo transparente tumbado con fichas `blanco` que evita que un pico de tráfico tumbe el sistema.
  2. **Deduplicador y Correlación de Peticiones (`x=-1.3`):** Cubo `naranja` + base de datos `morado` que agrupa peticiones repetidas para no pagar 50 veces por el mismo incidente.
  3. **Caché Semántica y de Respuestas (`x=-0.4`):** Cilindro `lima` que responde al instante (`rayo`, **$0 en LLM**) si la pregunta ya fue resuelta recientemente.
  4. **Enrutador de Modelos + Fallback Automático (`x=0.6`):** Esfera principal `azul` con desvío automático a un modelo de respaldo `cielo` si el proveedor principal sufre una caída (`alerta` → desvío limpio).
  5. **Verificador de Salida + Panel de Observabilidad y Costes en Vivo (`x=1.8`):** Garita `verde` y gran consola ejecutiva `metal` con métricas de coste por operación, latencia y calidad.
* **Recorrido y efectos:**
  - Entra una avalancha de peticiones (`flujo`): la cola absorbe el pico, el correlador elimina duplicados, la caché resuelve al instante las repetidas (`rayo`), las nuevas usan el LLM con respaldo ante caídas y el panel del Manager muestra el ahorro total y el SLA cumplido (`aprobado`).
* **Ventajas clave para el Manager:**
  1. **Protección del margen (Unit Economics):** Elimina llamadas duplicadas e innecesarias antes de llegar al modelo de pago.
  2. **Alta disponibilidad empresarial:** Colas y modelos de respaldo garantizan continuidad de negocio aunque falle un proveedor de IA.
  3. **Visibilidad ejecutiva en tiempo real:** Sabes exactamente cuánto cuesta cada proceso, qué tasa de acierto tiene y cuál es su retorno de inversión.

---

## 3. Resumen Comparativo de la Serie (15 Vídeos)

| # | Concepto (Imagen) | Enfoque para Managers | Caso / Arquitectura en Maqueta | Ventaja Principal de Negocio |
|---|---|---|---|---|
| **1** | Reinforcement Learning | Decisiones óptimas por recompensas y límites | Simulador de mercado + motor de acción + guardrails + marcador ROI | Optimización continua sin arriesgar clientes reales |
| **2** | Multi-Agent Architectures | Equipo de especialistas digitales coordinados | Orquestador + 3 especialistas en paralelo + auditor | Menor coste (modelos pequeños), mayor velocidad y modularidad |
| **3** | AI Chat Assistants | Qué hay detrás del chat corporativo seguro | Filtro DLP + bandeja de contexto/historial + LLM + verificador | Atención 24/7 sin fuga de datos confidenciales |
| **4** | AI Coding Workflow 101 | Velocidad de desarrollo con puertas de calidad | Ticket + copiloto + túnel de tests/seguridad + revisión Tech Lead | Entrega más rápida sin acumular deuda técnica ni fallos |
| **5** | How to Design an AI Agent | Los 4 pilares antes de aprobar un agente | Alcance + reglas + herramientas con permiso mínimo + tope de gasto | Presupuesto acotado y seguridad por diseño |
| **6** | Vector Databases | Búsqueda por significado frente a palabras exactas | Traductor de embeddings + cámara vectorial 3D (`rayos_x`) + umbral | Ahorro de horas de búsqueda y detección de duplicados |
| **7** | **How RAG Works** | **Company Brain (`@/home/kheiron/yorch/`)** | **Extracción gratis → Compuerta de aprobación/coste → Qdrant + Memgraph + Postgres/Temporal → Verificador de citas por código** | **Cero facturas sorpresa, privacidad local y cero citas inventadas** |
| **8** | LLM Evals: Core Concepts | Banco de pruebas antes de cambiar modelo/prompt | Golden Dataset + tribunal automático (código/calidad/coste) + garita | Cambiar a modelos más baratos con certeza matemática |
| **9** | LLM Concepts: Deep Dive | Las 4 palancas de factura, velocidad y precisión | Taxímetro de tokens + ventana de contexto + dial temperatura + tamaño | Reducción de factura y control de determinismo |
| **10** | Agent Memory & State | Continuidad de cliente y recuperación ante caídas | Memoria corto plazo + Checkpointer durable + bóveda largo plazo | Tolerancia a fallos sin pagar dos veces + auditoría paso a paso |
| **11** | How MCP Works | El conector universal («USB-C de la IA») | 3 apps de IA ↔ Bus estándar MCP ↔ ERP, CRM y Documentos | Ahorro en integraciones TI y cero *vendor lock-in* |
| **12** | How AI Agents Work | Del chatbot pasivo al agente que cierra procesos | Disparador + bucle Percibir-Razonar-Actuar-Observar + herramientas | Automatización de procesos completos y absorción de picos |
| **13** | Context Engineering | Ordenar la información y cachear el prefijo fijo | Fuentes → Pila de contexto (Prefijo `lima` + Variable `blanco`) → Caché | Hasta 90 % de ahorro en tokens repetidos y mayor acierto |
| **14** | Agentic Patterns | Los 4 planos industriales de automatización | Enrutador → Paralelización → Ejecutor-Revisor → Human-in-the-loop | Previsibilidad, autoverificación y control ejecutivo |
| **15** | ML System Design 101 | De la demo al sistema de producción rentable | Cola + correlador + caché de respuestas + fallback LLM + observabilidad | Alta disponibilidad, control de gasto y ROI medible |

---

## 4. Flujo de Ejecución y Control de Calidad por Vídeo

Cada vídeo se generará en su propia carpeta dentro de `~/blender/comic/proyectos/` siguiendo las reglas de [`CLAUDE.md`](file:///home/kheiron/blender/CLAUDE.md) y [`supervisar_render.md`](file:///home/kheiron/blender/comic/prompts/supervisar_render.md):

1. **Generación del guion y detalles (con `--tema cyberpunk`):**
   ```bash
   cd ~/blender/comic
   python3 agente_comic.py guion --estilo tecnico --tema cyberpunk --formato 3d \
     --orientacion horizontal --duracion 110 --voz-narrador Charon \
     --modelo-tts gemini-2.5-pro-tts --ritmo-voz 2.6 \
     --descripcion "<DESCRIPCIÓN_DEL_VÍDEO_N>"
   python3 agente_comic.py detalles --proyecto $P --densidad media
   ```
2. **Construcción, rig, audio, animación y previa sin reescritura:**
   ```bash
   for m in objetos rig audio animacion efectos "previa --sin-revision --iteraciones 1"; do
     python3 agente_comic.py $m --proyecto $P
   done
   ```
3. **Verificación visual obligatoria antes del render largo:**
   - Inspeccionar `$P/previa/iter_1/hoja.png` y comprobar que `avisos_adornos` y `revisar_geometria` están limpios, que los adornos son malla (`PincelMalla`), que el contorno de resalte lima no rellena piezas transparentes y que todas las piezas descansan sobre su peana cian.
4. **Render EEVEE en GPU (un solo proceso a la vez) y Montaje:**
   ```bash
   python3 agente_comic.py render --proyecto $P
   python3 agente_comic.py montaje --proyecto $P
   ```
5. **Control de calidad final:**
   - Extraer cuadrícula 4×3 de fotogramas (`hoja.png`), verificar niveles de audio (`ebur128`), silencios (`silencedetect`) y transcripción (`≥ 95 %` de coincidencia).

---

## 5. Estado de Producción en Tema `arcilla` (Vertical 1080×1920, Cycles OptiX)

Los Vídeos **1, 2 y 3** ya cuentan con su versión completa en **`--tema arcilla`** (diorama industrial mate con textura `Leather039`, paneles de datos y subtítulos en claro con Motion Canvas, cierre y esquina de marca Vervux, miniaturas y copy de publicación):

| Vídeo | Proyecto (`proyectos/…`) | Fotogramas / Duración | Coste Cycles (RTX 4060) | Mejoras de maqueta e iluminación aplicadas | Entregables principales |
|---|---|---|---|---|---|
| **1. Aprendizaje por Refuerzo (RL)** | [`20261109-102341_video_1_managers_tema_arcilla`](file:///home/kheiron/blender/comic/proyectos/20261109-102341_video_1_managers_tema_arcilla) | `2 001` render (`87,3 s` final) | ~4,5 s/f | Copia base en `arcilla` del Vídeo 1 para managers | [`final.mp4`](file:///home/kheiron/blender/comic/proyectos/20261109-102341_video_1_managers_tema_arcilla/final/final.mp4) |
| **2. Arquitecturas Multi-Agente** | [`20261110-145227_video_2_para_managers_arquitecturas_mult`](file:///home/kheiron/blender/comic/proyectos/20261110-145227_video_2_para_managers_arquitecturas_mult) | `2 451` render / `2 547` final (`106,13 s`) | **`4,90 s/f`** (`12 006,4 s` / 3 h 20 min) | Topología **Fork-Join compacta** (`peana_orch` y `peana_aud` en el eje central `y=0`, una cinta por cara `-X`, `+X`, `-Y`, `+Y` sin solapes, caminos cortos de `0,42–0,68 m`), textura `Leather039` en plataforma y suelo, pastilla de miniatura abreviada a `"240k €"` (`miniaturas.v2`) | [`final.mp4`](file:///home/kheiron/blender/comic/proyectos/20261110-145227_video_2_para_managers_arquitecturas_mult/final/final.mp4), [`mejor_vertical.png`](file:///home/kheiron/blender/comic/proyectos/20261110-145227_video_2_para_managers_arquitecturas_mult/miniaturas/miniaturas.v2/mejor_vertical.png), [`publicacion.md`](file:///home/kheiron/blender/comic/proyectos/20261110-145227_video_2_para_managers_arquitecturas_mult/publicacion/publicacion/publicacion.md) |
| **3. Asistentes de Chat con IA** | [`20261111-053932_video_3_managers_tema_arcilla`](file:///home/kheiron/blender/comic/proyectos/20261111-053932_video_3_managers_tema_arcilla) | `2 275` render / `2 371` final (`98,79 s`) | **`5,53 s/f`** (`12 581,8 s` / 3 h 30 min) | **Iluminación `2026-11-11`** (`Sol piso` + `Cielo piso` + light linking en Cycles + `188` objetos `Sombra planta` con sombras de follaje animadas sobre el piso `#F3F5F5`), **anillo antihorario compacto de 5 peanas** (`x=±0.72`, `largo_flujo=0.35`, cintas de `0,35–0,97 m` con retorno directo `mang_chk_term`), contador E10 corregido a `"0,8 s"` | [`final.mp4`](file:///home/kheiron/blender/comic/proyectos/20261111-053932_video_3_managers_tema_arcilla/final/final.mp4), [`mejor_vertical.png`](file:///home/kheiron/blender/comic/proyectos/20261111-053932_video_3_managers_tema_arcilla/miniaturas/miniaturas/mejor_vertical.png), [`publicacion.md`](file:///home/kheiron/blender/comic/proyectos/20261111-053932_video_3_managers_tema_arcilla/publicacion/publicacion/publicacion.md) |

---

## 6. Resultados en LinkedIn y Cambios de Estrategia (2026-11-12)

Analítica de las 3 primeras publicaciones desde el perfil personal (exportaciones `SinglePostAnalytics_*.xlsx` en `~/blender/analytics/`). Son pocas publicaciones y cifras pequeñas: tómalo como indicio, no como conclusión firme.

| | Vídeo 1 · Pricing (RL) | Vídeo 2 · Multi-agente | Vídeo 3 · Asistentes |
|---|---|---|---|
| Publicado | 9 nov, 17:23 | 12 nov, 7:30 | 12 nov, 16:15 |
| Personas alcanzadas | 101 | 39 | 27 |
| Impresiones | 228 | 71 | 67 |
| Ven el vídeo (de las impresiones) | 84 (37 %) | 25 (35 %) | 22 (33 %) |
| Visionado medio | 24 s de 87 s (28 %) | 22 s de 106 s (21 %) | **34 s de 99 s (34 %)** |
| Reacciones / comentarios | 4 / 0 | 0 / 0 | 3 / **1** |
| Visitas al perfil / seguidores | 1 / 0 | 0 / 0 | 0 / 0 |

### 6.1 Diagnóstico

1. **El problema es de distribución, no de arranque.** Un tercio de quienes ven la publicación reproduce el vídeo, un buen dato. Pero hay unas 2,3 impresiones por persona: LinkedIn la enseña varias veces a los mismos 30–100 contactos y no sale de ahí.
2. **El alcance cae en cada publicación (101 → 39 → 27).** Los vídeos 2 y 3 salieron el mismo día, con 9 h de diferencia, y compitieron entre sí. El vídeo 2 no tuvo ninguna interacción en sus primeras horas.
3. **La red no coincide con el público de los casos.** Quien ve los vídeos es de Bogotá, del sector de seguridad informática y redes (26 %) y de servicios de TI, y senior en un 45–50 %. Los casos hablan a una aerolínea, a un departamento legal o a RR. HH. El vídeo 3 (asistente con filtro de datos sensibles, el más cercano a seguridad) es el de mejor visionado y el único con comentario.
4. **Nadie llega al final.** Con 22–34 s de media, la cifra de cierre (+15 %, 90 % de ahorro) y la comparativa casi no se ven.
5. **Cero visitas al perfil y cero seguidores.** El vídeo y el copy hablan de Vervux, pero no de la persona que publica.

### 6.2 Cambios para los próximos vídeos

- **Ritmo:** una publicación cada 2–3 días y nunca dos el mismo día. Martes a jueves, entre las 7:30 y las 9 de Bogotá.
- **Primera hora:** antes de publicar, 15 min comentando en publicaciones del sector. Después, contestar cada comentario enseguida y avisar a 4–5 compañeros que de verdad puedan opinar.
- **Ángulo de seguridad y TI:** el caso de negocio queda como ejemplo, pero la pregunta es de seguridad: qué datos ve la IA, quién aprueba, qué se audita. Encajan de forma natural:
  - **5** (permisos mínimos y tope de gasto).
  - **7** (RAG local con citas verificadas).
  - **11** (MCP como punto único de gobernanza).
  - **14** (compuerta *human-in-the-loop*).
  - **10** (auditoría paso a paso).

  Propuesta: adelantarlos frente a 6, 8 y 9.
- **Formato:**
  - **Vídeo:** corte vertical de 30–45 s para LinkedIn, con la cifra clave antes del segundo 15 y el gancho (pregunta) en el segundo 0. El vídeo completo de 90–110 s va a YouTube.
  - **Carrusel:** carrusel PDF de 6–8 láminas con los paneles y las miniaturas del mismo proyecto, publicado otro día de la semana.
- **Copy:**
  - Primera línea en primera persona y con postura, sobre algo visto en seguridad.
  - El texto no resume el vídeo.
  - Sin cifras con «por ejemplo»: o el dato es real o se dice que es una simulación.
  - Sin enlace en el texto; si hace falta, va en el primer comentario.
  - 3 hashtags como mucho.
- **Medición:** 4 semanas apuntando, por publicación, alcance, % que reproduce, visionado medio, comentarios y visitas al perfil. Comparar vídeo corto, carrusel y texto solo, y quedarse con el que gane.

### 6.3 Cambios pendientes en el agente (`publicacion`)

- [x] Corte de 30–45 s para LinkedIn a partir del montaje (gancho, escenas elegidas por Gemini, comparativa y cierre de marca): `corte_linkedin.mp4`, parámetro `corte_redes`.
- [x] Copy de LinkedIn en primera persona, con el ángulo de `audiencia_redes` (seguridad y TI), sin enlace en el texto (va en `copy_linkedin_*_comentario.txt`), sin «por ejemplo» delante de cifras y con 3 hashtags como mucho.
- [x] Carrusel PDF con la miniatura, las láminas de los paneles y el cierre: `carrusel_linkedin.pdf`.
- Probado el 2026-11-12 con el vídeo 3 (`publicacion.v3`): corte de 44,7 s (escenas 1, 2, 3, 11, 12 y 14 + cierre) y carrusel de 7 láminas.
