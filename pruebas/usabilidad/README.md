# Captura y correlación de una sesión de usabilidad

Instrumentos de la sesión en teléfono (plan de usabilidad 2026-12-16):

```bash
# 1. El teléfono llega al proxy por USB (el SAN del certificado incluye localhost)
adb reverse tcp:8443 tcp:8443

# 2. La persona usa la app mientras se captura (Ctrl-C corta antes)
pruebas/usabilidad/capturar_logs.sh /tmp/opencode/sesion-2026-12-17 600

# 3. Correlación por request_id, latencias y anomalías (sale 1 si hay alguna)
python3 pruebas/usabilidad/correlacionar.py /tmp/opencode/sesion-2026-12-17 --pyme 7
python3 pruebas/usabilidad/correlacionar.py --autoprueba
```

Requisitos:

- Build de depuración con `--dart-define=API_URL=https://localhost:8443`.
- La CA local instalada como CA de usuario en el teléfono (Ajustes → Seguridad → Cifrado y credenciales →
  Instalar un certificado → Certificado de CA). La configuración de red de `src/debug` la acepta solo en
  depuración; la release conserva la estricta.
- Datos sintéticos: nunca la base de una PYME real.
- El directorio de captura no se versiona: si se guarda una evidencia, se copia ya revisada a `docs/calidad/`.
