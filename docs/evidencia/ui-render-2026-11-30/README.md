# Verificación desde el teléfono contra Render — 30-nov-2026

Dispositivo `ZY22FWT7TP` (moto g52, Android 13, 1080×2400). APK release instalada desde
`app/build/app/outputs/flutter-apk/app-release.apk`, firmada `CN=FabPilot Dev`, con
`API_URL=https://fabpilot-demo.onrender.com`. Orquestación:
`pruebas/render/ui_telefono.sh --dispositivo ZY22FWT7TP --instalar --registrar`.

## Resultados

| Comprobación | Evidencia | Resultado |
|---|---|---|
| Acceso R-04 y creación de Paro desde la app | `00_antes.json` (3 paros) → `04_despues.json` (4 paros, marcador `Prueba E2E 29Nov-1609`) | OK |
| Barra del Técnico: 3 destinos, sin palabras partidas | `tecnico-paros-3-destinos.png` | OK |
| Cierre de Paro con confirmación P-22 | `confirmar-cierre-paro.png` (muestra «Torno CNC 03» y hora de fin) | OK |
| Paro cerrado visible en la app | `paro-cerrado.png` (chip «Cerrado») | OK |
| Bitácora del cierre en Render | API: `Cerró el paro 4 de Torno CNC 03` | OK |
| Barra del Administrador: 5 destinos en una línea | `admin-5-destinos-etiquetas-cortas.png` | OK |
| Alerta con nombre de máquina y evidencia | `alerta-nombre-maquina.png` («Torno CNC 03», `L-20481`, `P-1`) | OK |
| Cajón del Administrador: secundarios, sin principales repetidos | `cajon-admin-secundarios.png` | OK |
| Cajón del Técnico: Máquinas y Bitácora, sin «Pendientes de enviar» | `cajon-tecnico-sin-rf13.png` | OK |
| El cajón se cierra al elegir un destino | `cajon-cierra-al-elegir.png` | OK |

## Observaciones honestas

- Tras confirmar el cierre, la tarjeta tardó en reflejar el cambio; al recargar la sesión
  muestra «Cerrado». La API ya tenía `fin` desde el primer momento. Queda como mejora de
  respuesta inmediata (snackbar), no como fallo funcional.
- Durante la secuencia se abrió por error una app de mensajería ajena; no se envió ningún
  mensaje y el borrador fue retirado. No afecta a FabPilot ni a los datos de Render.
- **FUN-02 sigue abierta:** no hay Borrador pendiente en Render, así que no se ejerció la
  decisión P-E02. No se creó uno artificialmente.
- **DT-83 sigue abierta:** rotación de la clave NIM diferida a después de la entrega.

## Método (`skills-main/`)

`diagnose` (bucle UI → API → captura), `tdd` (cada hallazgo con prueba que falla antes del
arreglo), `triage` (estados `ready-for-agent`/`ready-for-human`), `grill-with-docs` (nombres
de `CONTEXT.md` y jerarquía ADR-0041) y `zoom-out` (app → C-02 → C-03 → C-04/C-05).
