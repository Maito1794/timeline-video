# timeline-video

Convierte la exportación de Google Maps Timeline en un vídeo vertical de 28 a 30 s con todos los viajes de un año sobre un mapa satelital. Funciona con una cuenta o con muchas.

| Ruta | Contenido |
|---|---|
| [`prompt.md`](prompt.md) | Instrucciones completas para que Claude haga el vídeo |
| [`scripts/`](scripts/) | Programa en Python. Su README explica cómo usarlo |
| `modelos/avion.glb` | Avión 3D |
| `modelos/tren.glb` | Locomotora y 3 vagones (nodos `locomotora`, `vagon_1`, `vagon_2`, `vagon_3`) |

## Cómo funciona

1. **Verificar:** `verificar.py` une las cuentas, limpia los datos y crea un resumen con preguntas y un mapa numerado.
2. **Aprobar:** se responden las dudas y se aprueba el resultado.
3. **Hacer el vídeo:** `hacer_video.py` usa solo el archivo aprobado.

Los modelos miran hacia +X, con +Y arriba. Los scripts todavía no los usan: dibujan los vuelos y trenes largos como punto.

## Privacidad

Este repositorio es público. No subas `Timeline.json`, `config.yaml`, `correcciones_*.yaml`, la carpeta `salida/` ni vídeos: contienen tu historial de ubicaciones. El `.gitignore` ya los excluye, pero no protege si los subes desde la web de GitHub.

## Mapas

Los créditos salen en el vídeo. El mosaico predeterminado, EOxCloudless 2024, tiene licencia CC BY-NC-SA 4.0: solo para uso no comercial.
