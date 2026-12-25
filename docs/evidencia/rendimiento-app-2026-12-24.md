# Rendimiento de la app · 2026-12-24

## Medido
APK de publicación `arm64-v8a`, Flutter 3.47.4, rama `buzon-de-recomendaciones` en `5723da0`: **22.494.416 bytes (22,5 MB)**. No hay umbral de tamaño fijado; sirve de línea base.

```bash
cd app && flutter build apk --release --target-platform android-arm64 --analyze-size
```

## Medido en el teléfono (2026-12-25)
moto g52, Android 13, modo profile. Datos falsos en memoria (sin red): 500 paros, 8 deslizamientos por pantalla, tres corridas con `app/integration_test/rendimiento_test.dart` (el comando y su advertencia están en la cabecera del archivo).

| Medida | Umbral | Resultado | ¿Cumple? |
|---|---|---|---|
| Arranque en frío (`am start -S -W`, 7 veces) | menos de 2 s | mediana 947 ms (902–1155) | Sí |
| Paros: fotogramas en menos de 16,7 ms | 99 % | 91,6 a 94,0 % | **No** |
| Hoy: fotogramas en menos de 16,7 ms | 99 % | 94,6 a 99,5 % | **No** (una corrida de tres lo alcanza) |

Un fotograma cuenta como dentro del plazo si construcción y rasterizado caben cada uno en él. La construcción en Dart va holgada (p99: 4,4 ms en Paros, 2,2 ms en Hoy); el tiempo se va en el rasterizado (p99: 27 a 31 ms en Paros, 16 a 20 ms en Hoy). La causa no se ha investigado y no se ha optimizado nada.
