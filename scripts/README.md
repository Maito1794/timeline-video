# Vídeo anual de Google Maps Timeline

Funciona con una cuenta o con muchas, para cualquier año y cualquier persona. Nada personal va en el código.

## Usar

1. `pip install -r requirements.txt`, además de `ffmpeg`. Red: `tiles.maps.eox.at`, `raw.githubusercontent.com`, `registry.npmjs.org` y PyPI.
2. Copia `config.ejemplo.yaml` como `config.yaml`, junto a los scripts, y cambia el año.
3. Pon en `datos/` todos los JSON exportados de Timeline (Android). Da igual cuántos sean y cómo se llamen.
4. **Fase 1:** `python3 verificar.py`. Crea en `salida/` el resumen (`verificacion_AÑO.md`), el mapa numerado (`.png`) y los datos (`viajes_AÑO.json`).
5. Responde las preguntas del resumen en `correcciones_AÑO.yaml` y repite el paso 4 hasta que esté bien.
6. `python3 verificar.py --aprobar`
7. **Fase 2:** `python3 hacer_video.py`. Solo lee el JSON aprobado. Si está pendiente, no arranca. Tarda de 2 a 4 minutos con 2 núcleos.

## correcciones_AÑO.yaml

Todas las claves son opcionales:

```yaml
quitar_puntos: ["2027-03-13T15:20"]      # minuto de un punto falso
transporte:                              # tramos que empiezan entre esas horas
  - {desde: "2027-01-31T19:40", hasta: "2027-01-31T22:00", desde_km: 20, tipo: bus}
separar: ["2027-09-06T21:55"]            # hora dentro de la parada
unir: []
omitir_paradas:                          # no preguntar ni etiquetar
  - {lat: 0.0, lon: 0.0, motivo: "sin importancia"}
respondidas: ["km5"]                     # la clave que sale al final de cada pregunta
```

Los nombres de lugares van en `lugares`, dentro de `config.yaml`, porque sirven para todos los años.

## Archivos

| Archivo | Qué hace |
|---|---|
| `comun.py` | Configuración, zona horaria y distancias |
| `datos.py` | Lee N cuentas, detecta si son el mismo teléfono, elige versiones, corrige, reconstruye calles y une paradas |
| `verificar.py` | Fase 1: preguntas, resumen, mapa y JSON |
| `aprobado.py` | Abre el JSON y exige que esté aprobado |
| `plan.py` | Recorrido continuo del punto |
| `cam.py` | Duración, contador y cámara |
| `etiquetas.py` | Coloca los nombres |
| `tiles.py`, `mos.py`, `pyr.py` | Mapa satelital |
| `render.py` | Dibujo |
| `met.py`, `chk.py` | Mediciones. `chk.py` detiene el proceso si falta un nombre o el total no coincide |
| `hacer_video.py` | Fase 2 completa |

## Duración

Siempre entre 28 y 30 s. Si no cabe, primero usa 30 s y luego acelera todo por igual.

## Límites

- Solo lee la exportación de Android (`semanticSegments`). Con otro formato, avisa y se detiene.
- Los vuelos y los trenes de 100 km o más se dibujan como punto y avisa. El avión y el tren 3D no están programados aquí.
- `recorte_privacidad_m`, `color_por`, `vuelos` y `km_vuelos_en_contador` del prompt no están programados. Si se necesitan, hay que añadirlos.
- Las calles salen de tus propios puntos, no de un mapa real. Una carretera usada una sola vez puede quedar con rectas.

## Privado

No subas a un repositorio público `datos/`, `salida/`, `config.yaml` ni `correcciones_*.yaml`: tienen fechas, lugares y la posición de tu casa.
