# Rendimiento de la app · 2026-12-24

## Medido
APK de publicación `arm64-v8a`, Flutter 3.47.4, rama `buzon-de-recomendaciones` en `5723da0`: **22.494.416 bytes (22,5 MB)**. No hay umbral de tamaño fijado; sirve de línea base.

```bash
cd app && flutter build apk --release --target-platform android-arm64 --analyze-size
```

## Sin medir
No había teléfono conectado. Faltan, en el moto g52 y en modo profile:

| Medida | Umbral aceptado |
|---|---|
| Fotogramas en Hoy y Paros con 500 registros | 99 % en menos de 16 ms |
| Arranque en frío | menos de 2 s |

```bash
cd app && flutter run --profile            # DevTools → Performance, desplazar Hoy y Paros
adb shell am start -S -W <paquete>/.MainActivity   # TotalTime = arranque en frío
```

No se ha optimizado nada: sin medida no hay incumplimiento que corregir.
