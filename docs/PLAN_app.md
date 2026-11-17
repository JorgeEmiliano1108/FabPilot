# Plan de la app: de las pantallas vacías a la v0.2 piloto

Aprobado por el responsable el 2026-11-14 («procede»). Complementa `PLAN_v0.2.md` (calendario y servidor) y concreta la app con el ADR 0022 (Atomic Design, **aceptado** el 2026-11-16).

## 1. Punto de partida (2026-11-14)
- **Servidor:** sesión endurecida, `/auth/yo/`, aislamiento por PYME, decidir borradores, importación CSV con P-S18, roles Administrador y Técnico, respaldo cifrado. Núcleo: 307 passed y 9 xfailed.
- **App:** tema, tokens, navegación por rol, Drift cifrado y servicio de autenticación. **Las 58 pruebas se ejecutaron por primera vez y pasan**: Flutter está instalado en la estación, solo faltaba en el `PATH` (se ejecuta con `PATH=<flutter>/bin:$PATH pruebas/ci-local.sh --solo app`). 0 componentes compartidos (DT-43).

## 2. Reglas de arquitectura
Las del ADR 0022, comprobadas por `app/test/arquitectura/capas_test.dart`.

## 3. Catálogo por nivel (`DESIGN.md` §5)
| Nivel | Componentes |
|---|---|
| Átomos | `CampoDeTexto` cubre el «Campo de formulario» completo (etiqueta siempre visible, ayuda y error con icono), así que no hay molécula `CampoDeFormulario`. `BotonPrincipal`, `BotonSecundario`, `BotonDestructivo`, `ChipDeEstado`, `IconoDeRiesgo` (Bajo círculo, Medio triángulo, Alto octágono: DT-53, DU-1), `CampoDeTexto`, `ControlSegmentado`, `Insignia`, `BloqueEsqueleto`, `IndicadorDeProgreso` |
| Moléculas | `BarraDeRiesgo` (el nivel lo decide quien llama: DU-4 sigue abierta), `FilaDeEvidencia`, `BannerDeEstado`, `EstadoVacio`, `DialogoDeConfirmacion`, `SelectorDeMaquina` |
| Organismos | `TarjetaDeMaquina`, `TarjetaDeBorrador`, `TarjetaDeIndicador`, `TarjetaDeDiagnostico`, `FormularioDeParo`, `ResumenDeImportacion`, `BarraSuperior`, `BarraInferior`, `Cajon` |
| Plantillas | `PlantillaDeLista`, `PlantillaDeDetalle`, `PlantillaDeFormulario` |
| Páginas | P1 acceso, P2 máquinas, P3 paros, P4 alerta, P5 borradores, P6 tablero, P7 notificaciones, P8 importar [propuesto] |

## 4. Rebanadas (cada una: rojo, verde, mutación; servidor con contrato y matriz de denegación)
| # | Rebanada | Depende de | Terminado cuando |
|---|---|---|---|
| 1 | `capas_test.dart`, `EstadoDePantalla`, pantallas en `funciones/<f>/presentacion/` | — | **Hecha el 2026-11-14:** `capas_test.dart` (6 reglas sobre el código real y 5 controles negativos), `EstadoDePantalla`, 6 páginas movidas a `presentacion/`, `Colors.black54` sustituido por `scrim`; app 72 pruebas en verde y `flutter analyze` sin hallazgos |
| 2 | Átomos e `IconoDeRiesgo` | 1 | **Hecha el 2026-11-14:** 10 átomos en `app/lib/ui/atomos/`; 23 pruebas (estados, `meetsGuideline` con las 3 pautas, 6 goldens en claro, oscuro y texto al 200 % con Roboto y Material Icons reales); 6 mutaciones detectadas; app 95 pruebas en verde y `flutter analyze` sin hallazgos |
| 3 | Moléculas y plantillas | 2 | **Hecha el 2026-11-14:** 6 moléculas (`EstadoVacio`, `BannerDeEstado`, `BarraDeRiesgo` (el nivel lo decide quien llama: DU-4 sigue abierta), `FilaDeEvidencia`, `DialogoDeConfirmacion`, `SelectorDeMaquina`) y 3 plantillas (`PlantillaDeLista`, `PlantillaDeDetalle`, `PlantillaDeFormulario`) sobre `CuerpoSegunEstado`, que pinta los 5 casos; `nucleo/estados/estados.dart` queda solo como conector (banner y reautenticación usan `ui/`); 29 pruebas y 11 goldens nuevos; 7 mutaciones detectadas; app 124 pruebas en verde y `flutter analyze` sin hallazgos |
| 4 | P1 con el servicio de autenticación | 3 | **Hecha el 2026-11-16:** organismo `CamposDeAcceso` (prueba por estado, 3 pautas y 3 goldens) y página P1 sobre `PlantillaDeFormulario`; refresco **serializado** (dos 401 comparten un refresh, el servidor lo rota), refresh rechazado borra tokens, logout revoca en servidor y borra igual sin red; prueba de contrato de las rutas de auth contra `nucleo.openapi.yaml`; 3 mutaciones detectadas (single-flight, `Future.value(true)`, contrato roto); app 153 pruebas en verde y `flutter analyze` sin hallazgos |
| 5 | Servidor: lista de borradores y paros (crear, cerrar, listar); P2 y P3 en línea | 3 | P-S02 y contrato; widget y golden |
| 6 | Lote sin conexión idempotente y RF-13 | 5 | P-I05 y P-E03 en dispositivo |
| 7 | `Repuesto`, edición de cantidad (D-34) y P5 | 3 | P-S07 con la edición |
| 8 | Alertas y P4 | modelo local (D-32, D-28) | Estados «en proceso», «sin evidencia», «incompleto» |
| 9 | P6, P7 y P8 | 5, 8 | Golden y P-U05 |

## 5. Seguridad por capa
| Capa | Control | Evidencia |
|---|---|---|
| Sesión | Tokens solo en el almacén seguro; refresco serializado y con rotación; reautenticación verificada (DT-50); cierre en el servidor (DT-51) | `autenticacion_test.dart`, `red_y_estados_test.dart` (5 mutaciones detectadas); contrato de auth en `test/contratos/nucleo_contrato_test.dart` |
| Datos locales | Drift cifrado solo en Android; nada en web (D-09) | `base_cifrada_test.dart`; P-S14 en dispositivo |
| Privacidad | Sin `print`; notificaciones del sistema sin datos sensibles | `capas_test.dart` |
| Red | Un solo cliente y solo `/api/` (RNF-01); fijar certificado: D-37 [propuesto], diferido hasta D-35 | `red_y_estados_test.dart` |
| Servidor | Denegar por defecto, PYME del token, bitácora de solo inserción, transacciones | Matriz de denegación, P-S02, P-S07, P-S08, P-S18 |
| Dependencias | `pubspec.lock` versionado; auditoría de Dart en `ci.yml`, `ci-local.sh --seguridad` y el escaneo semanal (DT-41) | `pruebas/seguridad/auditoria_dart.sh` |

## 6. Riesgos
| Riesgo | Prob. | Impacto | Cómo se evita |
|---|---|---|---|
| Componentes con lógica de negocio | Media | Alto | Regla 2 en `capas_test.dart` |
| Accesibilidad repetida por pantalla | Alta | Medio | Vive en átomos y plantillas; `meetsGuideline` por componente |
| La app y el servidor se separan | Media | Alto | Prueba de contrato contra `docs/contratos/nucleo.openapi.yaml` (hecha en la rebanada 4 para auth; crece con cada rebanada) |
| Goldens frágiles | Media | Medio | Fuente fija y un solo entorno de generación |
| `ci-local.sh` omite la app si Flutter no está en el `PATH` | Alta | Medio | Añadir Flutter al `PATH` del responsable o indicar la ruta en `ci-local.sh` (decisión del responsable) |
| Pila viva desactualizada | Alta | Medio | Aplicar con confirmación y etiquetas `:previo` |

## 7. Decisiones pendientes
ADR 0022 (aceptado el 2026-11-16); DU-1 (octágono para Alto, recomendado); D-37 (fijar certificado, diferir); D-32, D-28, D-30 y D-35 (sin cambio).
