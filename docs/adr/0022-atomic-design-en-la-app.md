# La app se construye con Atomic Design y componentes puros

Estado: **aceptada** (2026-11-16). Cierra el diseño de DT-43; DT-34 (accesibilidad) y DT-35 (usabilidad) se verifican en los componentes.

**Contexto.** `DESIGN.md` §5 define 20 componentes, pero la app tiene 0 componentes compartidos (DT-43): cada pantalla tendría que repetir la accesibilidad, los estados y los tokens. Las 8 pantallas están vacías y `nucleo/estados/estados.dart` mezcla el estado de conexión con widgets. El 2026-11-14 se ejecutaron por primera vez las pruebas de la app (58 en verde), así que ya se puede verificar lo que se construya.

**Decisión.**
1. **Cinco niveles** en `app/lib/ui/`: `atomos/`, `moleculas/`, `organismos/`, `plantillas/`. Las **páginas** son `funciones/<función>/presentacion/pantalla_*.dart`. Un nivel solo importa niveles inferiores.
2. **Componentes puros.** Nada de `ui/` importa `flutter_riverpod`, `nucleo/red`, `nucleo/sesion`, `datos/` ni `funciones/`: reciben datos y callbacks.
3. **Solo las páginas** leen providers y llaman casos de uso, y se dibujan con una plantilla.
4. **Un solo modelo de estado de pantalla:** `EstadoDePantalla<T>` sellado (`cargando`, `vacio`, `error`, `datos`, `sinConexion`) en `nucleo/estados/estado_de_pantalla.dart`.
5. **Tokens como única fuente visual:** ningún `Color(0x…)`, `Colors.*` ni `fontSize:` literal fuera de `nucleo/tema/`.
6. **Hexagonal en cada función:** `funciones/<f>/dominio/` no importa Flutter, `http` ni Drift.
7. **Sin `print`** en `lib/` (los registros no deben llevar tokens ni datos personales).

Las reglas 1, 2, 5, 6 y 7 las comprueba `app/test/arquitectura/capas_test.dart`, que lee los `import` y los literales de `lib/`; falla si alguien las rompe (equivalente en Dart del import-linter de los servicios).

**Definición de terminado de un componente.** Prueba de widget por estado de `DESIGN.md` §5; `meetsGuideline` con `androidTapTargetGuideline`, `labeledTapTargetGuideline` y `textContrastGuideline`; golden en tema claro y oscuro y con texto al 200 %; sin literales prohibidos.

**Estado de implementación (2026-11-16).** El primer organismo es `CamposDeAcceso` (`app/lib/ui/organismos/`), puro y reutilizable, con prueba por estado, las tres pautas de accesibilidad y goldens en claro, oscuro y texto al 200 %. La página P1 se dibuja con `PlantillaDeFormulario` y solo cablea providers y servicio (regla 3). La app comprueba el contrato publicado de C-03 en `app/test/contratos/nucleo_contrato_test.dart`: si el servidor renombra una ruta de auth o un campo de la respuesta, `flutter test` falla antes que el usuario.

**Consecuencias.** Las pantallas se escriben más rápido y la accesibilidad se prueba una vez por componente. Cuesta una capa más de archivos. Los goldens dependen del motor de dibujo: se generan en un solo entorno.

**Alternativas descartadas.** Widgets por pantalla sin catálogo (repite accesibilidad y diverge del diseño); un paquete de componentes aparte (acoplamiento de versiones para una sola app).
