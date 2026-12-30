# Vídeo de mi línea de tiempo de Google Maps

Crea un vídeo vertical que anime todos mis trayectos de un año sobre un mapa satelital nítido. Los datos están en los JSON de Google Maps Timeline que adjunto: puede ser uno o pueden ser muchos. No hay vídeo de referencia: todo el estilo está descrito aquí. Usa los scripts de la carpeta `scripts/` de `https://github.com/Maito1794/timeline-video` en vez de empezar de cero: su README explica los comandos. Los parámetros de abajo se pasan a `config.yaml`, y `etiquetas_extra` corresponde a `lugares`.

**Trabaja en dos fases.** Primero unificas y verificas los datos, me enseñas un resumen y esperas mi aprobación (sección 4). Solo después haces el vídeo, y lo haces a partir del archivo aprobado.

Los números de la sección 6 salen de una versión que ya aprobé tras varias pruebas. Respétalos en la primera entrega.

## 1. Parámetros

Usa estos valores salvo que yo cambie alguno.

```yaml
año: AÑO                     # el año que se va a animar
titulo: "My Travel Timeline AÑO"
idioma_textos: en            # en | es
duracion_s: 28               # SIEMPRE entre 28 y 30, sin excepción (ver sección 6)
formato: 1080x1920           # 9:16, 30 fps, H.264, sin audio
marcador: punto               # todo se ve como punto, salvo lo de abajo
avion_3d: siempre            # todos los vuelos usan el avión 3D
tren_3d_min_km: 100          # un tren más corto que esto se ve como punto
modelo_avion: https://raw.githubusercontent.com/Maito1794/timeline-video/main/modelos/avion.glb
modelo_tren: https://raw.githubusercontent.com/Maito1794/timeline-video/main/modelos/tren.glb
zoom_zona_base: si           # acercar la cámara donde vivo
color_por: trayecto          # trayecto | transporte
vuelos: incluir              # incluir | excluir
km_vuelos_en_contador: si    # si | no (si es no, mostrar los km de vuelo aparte al final)
transportes_corregidos: {moto: auto}   # nunca he viajado en moto
verificar_antes: si          # si = esperar mi aprobación antes de hacer el vídeo
fuente_calles: auto          # auto | osm | gps (ver sección 3, punto 5)
recorte_privacidad_m: 0      # p. ej. 500 = no dibujar nada a menos de 500 m de mi casa
uso_comercial: no            # decide qué mosaico satelital se puede usar
etiquetas_extra: []          # nombres conocidos: {nombre: "X", lat: 0.0, lon: 0.0, radio_km: 0.6}. Se usan solo si paro ahí
```

## 2. Resultado visual

**Escena.** Mapa satelital oscuro a pantalla completa. Un punto brillante recorre mis trayectos en orden cronológico y deja una línea de color que permanece hasta el final. La cámara lo sigue de cerca, ágil pero sin tirones. Al terminar, se aleja rápido y muestra todos los viajes juntos.

**Encabezado**, centrado arriba y siempre visible:

| Línea | Contenido | Tipografía | Centro vertical |
|---|---|---|---|
| 1 | Contador, "1,560 km" | Open Sans Bold, 108 px | y = 137 |
| 2 | Mes del trayecto en curso, "Jul AÑO" | Open Sans Bold, 42 px | y = 216 |
| 3 | Título | Gelasio Bold con cifras de estilo antiguo, 59 px | y = 283 |

Texto blanco con sombra negra difusa. Alinea por línea base fija para que el contador no salte cuando aparece la coma de miles. Oscurece un poco el borde superior del mapa para que se lea.

**Líneas.** Grosor de 6 px para viajes regionales y 4 px para los locales, con antialias y una sombra oscura suave debajo. Con `color_por: trayecto`, cada trayecto tiene un color único y vivo: en HSL, saturación de 85% o más y luminosidad entre 50% y 65%, sin tonos pastel ni blanquecinos. Avanza el tono por el ángulo áureo (0.381966) para que dos trayectos seguidos contrasten.

**Marcador.** Un solo punto a la vez: círculo blanco de 14 px de radio, anillo de 20 px del color del trayecto y halo difuso del mismo color. En trayectos de 8 km o más, muestra al lado "+N km" con lo recorrido en ese trayecto, colocado donde no tape nombres de lugares.

**Lugares.** Punto blanco pequeño y nombre en Open Sans Bold de 39 px durante el recorrido y 33 px en la vista final. Aparecen con un fundido corto medio segundo antes de que llegue el marcador, y se quedan. Colócalos con un cálculo, no a mano: elige para cada uno la posición que tape menos líneas, puntos y nombres, y que no quede más cerca de otro punto que del suyo. Si hace falta, aléjalo con una línea guía o mueve un poco el encuadre final. Un nombre nunca tapa su propio punto ni el marcador cuando pasa cerca, ni sale cortado por el borde: si no cabe entero, se desvanece.

**Tiempos.**

- 0.5 s de fundido desde negro.
- 23.5 s de recorrido.
- 4 s finales: alejamiento corto, de 1.3 s, con aceleración y frenado suaves, y luego imagen quieta. El mes cambia a "N trips · Jan–Dec AÑO".

**Créditos.** Dos líneas pequeñas abajo a la izquierda con la atribución exacta que pida cada fuente de mapas.

## 3. Datos: fusionar y limpiar

El total de km tiene que ser defendible, así que haz esto antes de dibujar.

1. **Lee la estructura real del archivo.** Lo habitual es `semanticSegments` con `activity`, `visit` y `timelinePath`, más `rawSignals`. Filtra por el año. Dime hasta qué fecha y hora llegan los datos. Conserva el orden original de los puntos que comparten el mismo minuto: reordenarlos crea zigzags falsos.
2. **Admite cualquier número de cuentas, de una a muchas.** No supongas cuántas hay, cómo se llaman los archivos ni en qué orden vienen: el resultado debe ser el mismo. Ignora los archivos repetidos. Con una sola, este punto no cambia nada. Con dos o más, compáralas. Mira si son el mismo teléfono: señales crudas iguales o puntos GPS repetidos. Une los puntos sin duplicar. Agrupa las actividades que se solapan en el tiempo y quédate, en cada grupo, con la versión que mejor coincide con el GPS y con el punto donde empieza el trayecto siguiente. Nunca sumes el mismo viaje dos veces. Si dos cuentas son teléfonos distintos que llevaba a la vez, no mezcles sus puntos dentro de un mismo trayecto: usa la traza de uno solo. Si están en lugares distintos al mismo tiempo, pregúntame si una es de otra persona.
3. **Busca lo que falta.** Si un trayecto termina a 1 km o más de donde empieza el siguiente, hay un tramo sin registrar. Recupéralo con los puntos GPS intermedios. A menudo Google puso mal el inicio o el final: compáralo con el lugar de la visita que hay entre los dos y corrige el extremo que no coincida. Si una actividad dura más de 10 horas, revisa si son dos viajes. Si entre dos trayectos estuve quieto en el mismo sitio, la diferencia de posición es un extremo mal puesto, no un viaje nuevo.
4. **Quita errores de GPS.** Elimina picos de ida y vuelta con velocidades imposibles para ese transporte, y los puntos que en `rawSignals` tengan 300 m o más de imprecisión. No borres un desvío real solo porque haya pocos puntos: contrasta con la distancia de Google y con los puntos de inicio y fin. Ignora el vaivén del GPS durante una visita.
5. **Reconstruye las calles.** Google guarda un punto cada 1 a 5 minutos, y unirlos con rectas cruza manzanas y montañas. Hay dos métodos. Los dos cambian solo el dibujo, nunca los km.

   **Con un mapa de calles real (`osm`).** Úsalo en `auto` si la red permite `download.geofabrik.de`. Si está bloqueado, dime que puedo permitirlo y sigue con `gps`.
   - Descarga el extracto de OpenStreetMap del país (Costa Rica: `https://download.geofabrik.de/central-america/costa-rica.html`) y ajusta los puntos a las calles **aquí mismo**. No mandes mis puntos a servidores públicos de rutas como OSRM o Valhalla: recibirían mi historial de ubicaciones.
   - Usa la red que corresponde a cada transporte: carreteras, vías de tren o caminos peatonales.
   - Este método aún no está probado. Compáralo primero con `gps` en tres viajes. Si la ruta se aleja más de 150 m de un punto GPS preciso, usa `gps` en ese tramo.
   - Añade "© OpenStreetMap contributors" a los créditos.

   **Con mis propios puntos (`gps`).** Es el método de la versión aprobada. No conoce las calles: deduce la carretera juntando todas las veces que pasé por ella.
   - **Red:** junta los puntos en movimiento de todos mis viajes, más los GPS de `rawSignals` con 25 m o menos de imprecisión, agrupados en celdas de 18 m. Conecta cada punto con sus 13 vecinos más cercanos (hasta 9 km) y con todos los que estén a menos de 160 m. Si la red queda partida en grupos aislados, únelos por el salto más corto.
   - **Camino:** para cada recta de más de 220 m, busca la ruta por esa red con Dijkstra y costo distancia^1.7, o distancia^2.4 si la recta mide más de 800 m, porque con 1.7 recorta curvas reales. Úsala si no alarga más de 1.8 veces.
   - **Huecos de más de 5 km:** acepta hasta 3 veces, solo si el tramo completo no supera en más de 10% los km de Google.
   - **Si no hay camino creíble, deja la recta.** Nunca inventes una curva: cada vértice debe ser un punto por el que pasé.
   - **Picos:** quita los puntos sueltos que se salen de una carretera y vuelven, salvo que otro viaje los confirme.
   - **Suavizado:** 70 m en viajes regionales y 30 m en locales.

   En ambos casos compara antes y después en una imagen: las curvas reales deben seguir ahí. Mide qué parte del recorrido queda en rectas de más de 1 y 2 km. Como referencia, con `gps` lo normal es cerca de 17% y 7%.
6. **Distancia.** Usa la de Google. Si contradice claramente al GPS ya limpio, usa la del GPS. Es una contradicción clara cuando el GPS mide más de 1.25 veces lo de Google más 0.25 km, o cuando quitaste un pico y Google mide más de 1.4 veces el GPS más 0.2 km.
7. **Une las paradas intermedias.** Google corta un viaje en cada parada. Una parada para comer, cargar combustible o cambiar de bus no empieza un viaje nuevo. Dos tramos seguidos son el mismo viaje si se cumplen las tres condiciones:
   - **Parada corta para lo recorrido:** dura como máximo 10 min + 0.6 min por km en línea recta de los dos tramos, con tope de 60 min.
   - **Sigue avanzando:** ir de A a C pasando por la parada B mide como máximo 1.35 veces la línea recta de A a C. Casa, tienda y casa son dos viajes.
   - **No desanda el camino:** si el tramo siguiente vuelve por la misma carretera en más del 40% del tramo más corto, B era un destino y ahí termina el viaje.

   Un viaje unido lleva un solo color, un solo "+N km" y cuenta una vez en el total. Si un viaje tiene varios tramos de 20 km o más y Google mezcla bus y auto entre ellos, usa bus en todos: nadie cambia de vehículo en una parada de carretera.
8. **Comprueba.** Ningún par de trayectos se solapa, y la suma coincide con el total. Si comparas con una versión anterior, compara viaje por viaje: dos totales casi iguales pueden esconder errores que se cancelan.

## 4. Verificación antes del vídeo

### Fase 1: unificar y verificar

Hazla siempre, con una cuenta o con varias. Todavía no descargues mapas satelitales ni renderices nada. Entrégame tres archivos:

- **`viajes_{año}.json`**: los datos ya unificados y limpios, con `estado: pendiente`. Incluye los viajes (inicio, fin, km, zona y tramos con transporte, km y puntos), los lugares (nombre, coordenadas, fuente y si está confirmado), las uniones y separaciones, y todas las correcciones hechas, también las manuales.
- **`verificacion_{año}.md`**: el resumen para que yo lo revise.
- **`verificacion_{año}.png`**: un mapa sencillo con las rutas fuera de la zona base, los nombres y el mismo número que lleva cada parada en el resumen.

El resumen empieza por las preguntas y después trae el detalle:

| Parte | Qué incluye |
|---|---|
| 1. Preguntas | Solo lo dudoso, numerado, con tu propuesta. Debo poder contestar "1 sí, 2 se llama X, 3 sepáralo" |
| 2. Totales | Km, viajes, transportes y hasta qué fecha y hora llegan los datos |
| 3. Cuentas | Solo si hay dos o más: si son el mismo teléfono, qué periodo cubre cada una y qué versión elegiste cuando no coincidían |
| 4. Rutas | Cada viaje fuera de la zona base: fecha, salida, paradas, llegada, km y transporte |
| 5. Unidos y separados | Viajes de más de 25 km, con la duración de la parada y el motivo |
| 6. Paradas y lugares | Visitas a menos de 300 m agrupadas como un mismo sitio: cuántas veces, fechas, nombre propuesto, fuente y distancia al poblado. Incluye los puntos donde se corta un tramo aunque Google no registre una visita |
| 7. Correcciones | Huecos recuperados, viajes partidos y los mayores cambios de km |
| 8. Dibujo | Rectas de más de 2 km que no pudiste reconstruir |

**Qué cuenta como dudoso:**
- un lugar sin nombre, o cuyo poblado más cercano queda a más de 500 m (dentro de una ciudad basta con el nombre de la ciudad);
- una parada que se repite y no tiene nombre propio;
- una unión o separación que queda a menos de 10% de algún límite de la sección 3, punto 7, si afecta a un viaje de más de 25 km;
- un viaje de más de 25 km con transporte mezclado o con probabilidad menor de 0.5;
- un viaje de más de 25 km que Google marca como auto con probabilidad menor de 0.75, pero que para donde otros días paró el bus;
- una corrección que cambia un viaje en más de 5 km;
- un punto o un tramo que quitaste o añadiste a mano.

Los viajes dentro de la zona base van solo como totales. No escribas las coordenadas ni la dirección de mi casa en el resumen.

**Espera mi respuesta.** Aplica lo que te diga, enséñame solo lo que cambió y, cuando lo apruebe, pon `estado: aprobado` en el JSON. Si no respondo, no hagas el vídeo. Con `verificar_antes: no`, entrega el resumen y sigue sin esperar.

### Fase 2: hacer el vídeo

- Usa solo `viajes_{año}.json` con `estado: aprobado`. No vuelvas a leer ni a unir los Timeline.
- El contador final, el número de viajes y los nombres deben ser los del archivo.
- Si al dibujar encuentras un error en los datos, no lo arregles en silencio: dímelo, corrige el JSON y vuelve a pedirme aprobación de ese cambio.
- Si adjunto un `viajes_{año}.json` ya aprobado, empieza directamente aquí.
- Si adjunto un Timeline más reciente, repite la fase 1, vuelve a aplicar las correcciones que ya aprobé y enséñame solo las diferencias.

**Regla para el código:** nada de un año, una cuenta o una persona concreta va escrito en los scripts. Lo que vale siempre va en `config.yaml`. Mis respuestas y los arreglos a mano de un año van en `correcciones_{año}.yaml`.

## 5. Mapa

Usa solo fuentes gratuitas. La nitidez es prioritaria.

- **Tierra:** EOxCloudless (Sentinel-2) en `https://tiles.maps.eox.at/wmts/1.0.0/{capa}/default/g/{z}/{y}/{x}.jpg`. Ojo: en la URL va primero `y` y después `x`.
  - `uso_comercial: no` → `s2cloudless-2024_3857`, la más nítida que probé en Costa Rica (CC BY-NC-SA 4.0).
  - `uso_comercial: si` → `s2cloudless_3857`, de 2016 (CC BY 4.0).
  - Para otra zona, compara dos o tres años y elige el que tenga menos nubes. Confirma la licencia en `WMTSCapabilities.xml`.
- **Océano:** NASA Blue Marble con batimetría, en `https://raw.githubusercontent.com/freetiler/nasa-bluemarble/main/tiles/{z}/{x}/{y}.jpeg` (hasta z8).
- **Costa:** GSHHG, incluida en el paquete `basemap-data-hires` de PyPI. Úsala como guía y deja que la imagen satelital defina la orilla exacta.
- **Lugares:** GeoNames, por ejemplo con el paquete `cities.json` de npm. Solo trae poblaciones medianas y grandes, así que no basta (ver sección 7).

**Resolución.** Calcula qué zoom necesita la toma más cercana y descarga solo las teselas que la cámara muestra. Para una vista de 0.5° a 0.6° de ancho en 1080 px hace falta z12. En la zona base usa z14, con z13 y z12 alrededor. Para la vista general basta z10. Descarga con pocas conexiones simultáneas.

**Sin parpadeo.** Prepara versiones reducidas del mapa en pasos de √2 y mezcla las dos más cercanas al zoom de cada fotograma.

**Color.** Verdes naturales, algo oscuros, con los blancos de ciudades y nubes atenuados para que resalten las líneas. Océano azul profundo.

Si la red bloquea un dominio, dímelo y dime cuál hay que permitir. No entregues un mapa borroso sin avisar.

## 6. Ritmo y cámara

La sensación que busco: dinámico y fácil de seguir. Ni una cámara nerviosa que cambia de zoom a cada momento, ni planos lejanos y lentos.

### Ritmo del punto

- **Zona base:** detecta dónde vivo por los datos. Un trayecto es local si no se aleja más de 12 km de ahí. Los demás son regionales o internacionales.
- **Velocidad constante, sin pausas.** Todos los km regionales duran lo mismo, sin importar el transporte. El punto nunca frena ni se detiene en un lugar, tampoco la primera vez que llega. Ningún trayecto ni lugar se destaca.
- **Un viaje a la vez, siempre.** Nunca hay dos marcadores en pantalla, y un viaje no empieza hasta que llega el anterior.
- **El punto pinta todas las líneas. Sin excepción.** Ninguna línea aparece si el punto no pasó por ella, y el punto nunca se teletransporta. No recortes ni omitas rutas para ganar tiempo.
- **En la zona base** los viajes repiten casi siempre las mismas calles. Planea un recorrido continuo: en orden cronológico, el punto pinta cada calle la primera vez que se usa (más de 110 m de distancia a lo ya pintado) y, para llegar a la siguiente, avanza por calles ya pintadas. Un viaje que repite calles no dibuja nada nuevo, pero sí suma en el contador. Avanza 0.64 km por fotograma al pintar y 1.15 al desplazarse (unos 37 y 67 px con una vista de 0.17°). Resta ese tiempo del resto para mantener la duración.
- **Fuera de la zona base**, cada viaje empieza exactamente donde quedó el punto.
- **Contador:** siempre refleja los km reales. Reparte en varios fotogramas los km de los viajes que solo repiten calles, para que no salte de golpe.

### Cámara

- **Ancho fijo según la fase**, no según la velocidad ni la distancia del viaje:

| Fase | Ancho de la vista |
|---|---|
| Local de 1.6 s o más | 0.17° |
| Local de 1 a 1.6 s | 0.34° |
| Local de menos de 1 s | el mismo de la fase anterior, sin acercarse |
| Regional, más de norte a sur | 0.53° |
| Regional, más de este a oeste | 0.60° |

- **No abras más de 0.60° durante el recorrido**, salvo en el caso que se explica abajo. El único plano general es el final. Los vuelos siguen la sección 9.
- **Seguimiento:** centra la cámara en la posición del punto unos 4 fotogramas por delante, suavizada con un filtro gaussiano de 12 fotogramas. Usa el mismo filtro para el logaritmo del ancho.
- **Cambios de zoom:** empieza a abrir un poco antes de que el punto salga de la zona base, para que nunca se escape del cuadro.
- **Márgenes:** el punto queda a 170 px o más de los lados, 420 px de arriba y 230 px de abajo. Corrige la cámara de forma gradual, nunca con un salto.
- **Nombres nuevos:** la primera vez que aparece un lugar, mantén su nombre entero en pantalla durante unos 38 fotogramas moviendo la cámara, no frenando el punto.
- **Posición:** el centro de interés va al 55% de la altura.
- **Etiqueta de la zona base:** se aparta de las líneas mientras dura el zoom.

### Límites que debes medir antes de renderizar

Si algún valor se pasa, ajusta la cámara y vuelve a medir.

**La duración manda sobre todo lo demás: el vídeo dura siempre entre 28 y 30 s.** Si los viajes del año no caben:

1. Usa hasta 30 s.
2. Si aún no caben, acelera toda la animación por igual, zona base incluida, hasta que quepan. En ese caso puedes pasarte de los límites de velocidad, tirón y tiempo de lectura de esta tabla. Dime cuánto aceleraste.
3. Al acelerar, abre la vista regional en la misma proporción, con tope de 0.75°, para que se pueda seguir.

Nunca omitas rutas ni alargues el vídeo. Si el año tiene pocos km, ve más despacio en vez de acortarlo.

| Medida | Límite |
|---|---|
| Velocidad de la cámara | máximo 50 px por fotograma; percentil 90 entre 30 y 36 |
| Tirón (cambio de velocidad entre dos fotogramas) | máximo 5 px |
| Cambio de escala en 1 s, antes del final | máximo 2.8 veces |
| Cambios de zoom durante el recorrido | como máximo 2 por cada fase local de 1.6 s o más |
| Lectura de cada nombre al aparecer | 0.9 s o más |
| Velocidad del punto en viajes regionales | constante, con menos de 10% de variación |

## 7. Nombres de lugares

Los nombres se deciden en la fase 1 y se confirman con el resumen. Todo destino de un viaje regional o internacional debe llevar nombre. No elijas las etiquetas solo entre las ciudades grandes.

1. Lista el punto más lejano y cada parada relevante de cada viaje fuera de la zona base.
2. Mira primero `etiquetas_extra`. Si no está ahí, busca el pueblo o distrito más cercano. Para Costa Rica, la División Territorial Electoral del TSE (`https://tse.go.cr/2024/docus/DTE-Digital2024.pdf`) da las coordenadas de cada poblado en CRTM05. Si tampoco aparece, búscalo en la web y verifica las coordenadas.
3. Si el poblado más cercano queda a más de 500 m de donde paré, proponlo como pregunta en el resumen. Si no logras identificar alguno, ponlo también ahí, con fecha y coordenadas. No inventes nombres.

## 8. Avión y tren en 3D

Todo se ve como punto: auto, bus, moto, a pie y trenes cortos. Solo hay dos excepciones:

| Transporte | Cuándo usa modelo 3D |
|---|---|
| Avión (`FLYING`) | Siempre |
| Tren (`IN_TRAIN`) | Solo si el viaje mide `tren_3d_min_km` o más |

Busca `avion.glb` y `tren.glb` en este orden: archivos adjuntos en el chat, archivos de la carpeta o proyecto, y las direcciones `modelo_avion` y `modelo_tren`. Si solo hay viajes que se ven como punto, no los necesitas. El frente mira hacia +X y arriba es +Y. En el tren, la locomotora y los tres vagones son nodos separados (`locomotora`, `vagon_1`, `vagon_2`, `vagon_3`), con 4.6 unidades entre centros. Si no los encuentras en ningún lado, dímelo y modela un avión comercial y un tren de alta velocidad propios, sin marcas.

**No son imágenes fijas.** Renderízalos en cada fotograma, por ejemplo con three.js en un navegador sin ventana, sobre fondo transparente, y compónlos sobre el mapa:

- **Perspectiva:** cámara ortográfica inclinada unos 35° desde la vertical. Corrige la profundidad del suelo para que cada punto del mapa caiga en su píxel exacto.
- **Orientación:** el modelo apunta según la tangente de la ruta en pantalla.
- **Curvatura del avión:** se inclina hacia el lado de la curva, sube la nariz al despegar y la baja al aterrizar. Vuela a cierta altura en pantalla (unos 65 px en crucero) con la sombra separada en el suelo. La estela sube desde el mapa hasta el avión.
- **Curvatura del tren:** cada vagón se apoya en dos puntos de la ruta, así el tren se dobla en las curvas.
- **Luz y sombra:** una luz principal fija y sombra suave sobre el mapa.
- **Color:** motores y cola del avión, y franjas del tren, llevan el color del viaje (material de acento).
- **Tamaño máximo:** avión de unos 145 px de largo y locomotora de unos 60 px. Aparecen y desaparecen creciendo desde el punto en unos 8 fotogramas.

Lista los transportes que aparecen de verdad en mis datos y aplica `transportes_corregidos`. Si un vuelo o tren largo tiene probabilidad menor de 0.5 o una velocidad que no cuadra, pregúntame.

## 9. Viajes fuera del país

Se aplica si algún trayecto sale del país base.

- Reconoce un vuelo por el tipo `FLYING`, o por un salto de más de 100 km a más de 250 km/h con pocos puntos GPS.
- Dibuja los vuelos como arco de círculo máximo, con el mismo grosor de línea. Los km son la distancia de ese círculo.
- Durante el vuelo, la cámara se aleja hasta ver origen y destino, sigue al marcador y se acerca al aterrizar. Cada vuelo dura entre 2 y 4 s, sin importar los km, con salida y llegada suaves. El ancho de la vista crece con la distancia al aeropuerto más cercano.
- Descarga mapa detallado de cada zona visitada y mapa general para el trayecto. Cuida los cruces del meridiano 180°.
- Muestra el nombre del país al llegar.
- Si el alejamiento final deja mi zona base ilegible, muestra primero la vista mundial y después la del país base.

## 10. Proceso y revisión

1. Haz la fase 1 de la sección 4 y espera mi aprobación.
2. Mide los límites de la sección 6. Después dibuja 4 a 6 fotogramas a tamaño real, en los momentos más cargados, y míralos antes de renderizar.
3. Renderiza en dos o más segmentos y únelos sin recomprimir.
4. Revisa el vídeo final con un fotograma por segundo. Comprueba:
   - el contador y el número de viajes coinciden con el JSON aprobado;
   - ninguna etiqueta tapa otra;
   - todos los destinos tienen nombre, también en la vista final, y cada uno se lee al menos 0.9 s la primera vez;
   - el recorrido de cada viaje queda a menos de 200 m de una línea dibujada;
   - nunca hay dos puntos a la vez, el punto no salta y ninguna línea aparece sin que él la pinte;
   - el avión y el tren apuntan hacia donde avanzan;
   - el mapa se ve nítido en la toma más cercana;
   - la duración está entre 28 y 30 s y el tamaño es el pedido, y el archivo pesa menos de 50 MB.
5. Entrega el MP4 y dime en pocas líneas el total, qué corregiste, las licencias y cualquier duda. Avísame si las líneas permiten ubicar mi casa, sobre todo por el zoom en la zona base.

Junta tus dudas en el resumen de la fase 1. En lo demás, decide y cuéntame qué elegiste.