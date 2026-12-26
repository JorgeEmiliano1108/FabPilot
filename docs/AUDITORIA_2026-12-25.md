# Auditoría técnica: ¿está lista la app para una prueba gratuita?

Fecha: 2026-12-25. Código auditado: `fd558aa` (rama `buzon-de-recomendaciones`). Método: `skills-main/` (`improve-codebase-architecture`, `qa`).

## 1. Veredicto

**Las funciones alcanzan para que un técnico pruebe la app. El servidor publicado todavía no está listo para recibir a empresas reales.**

| Tipo de prueba | ¿Se puede hoy? | Motivo |
|---|---|---|
| Demostración guiada con la cuenta demo y datos ficticios | Sí | Paros, bitácora, tablero y plan funcionan |
| Prueba de 30 días de una PYME con sus propios datos | No, hasta cerrar los bloqueos de §3 | Clave de administración expuesta, servidor atrasado y sin recordatorios diarios |
| Venta de la licencia | No | No hay licencia, ni respaldos en Render, ni pruebas con técnicos reales |

## 2. Prueba realizada

Se construyó la imagen de Render con este código y se recorrió como una PYME nueva, sin sensores, en una base desechable. No se tocó la demo pública ni la pila local.

| Paso | Resultado |
|---|---|
| Dar de alta una PYME | **Falla la primera vez (409); la segunda funciona** |
| Dar de alta un técnico | Correcto |
| Registrar 25 máquinas | 23 aceptadas; **la 7 y la 9 fallan (409)**. Ningún límite las detiene |
| Registrar 3 paros y una nota de bitácora | Correcto |
| Tablero | Correcto: 6 h de paro, 246 h entre fallas, 2 h por reparación |
| Plan de mantenimiento | Funciona, pero dice «riesgo bajo» sin tener lecturas |
| Informe técnico | Correcto |
| Otra PYME intenta ver esos datos | No puede: 404 y cero paros |
| Recordatorios | **0 durante el uso; 23 de golpe tras reiniciar** |
| Asistente | **503: deshabilitado** |
| Datos tras reiniciar | Se conservan |

Las respuestas medidas tardaron menos de 200 ms y la memoria fue de 297 MB, en esta computadora y con un solo usuario. No predice el tiempo en Render gratuito, que tiene mucha menos CPU.

La demo pública tardó 51 s en despertar. `hoy/` y `recomendaciones/` respondieron 404: su servidor es anterior a este código.

## 3. Deuda técnica en el código

### Bloquea la prueba con datos reales

| # | Hallazgo | Evidencia | Corrección |
|---|---|---|---|
| B1 | La clave de la demo se publicó en un repositorio público (DT-136). La comparte la cuenta `admin@demo`, que crea PYMES y usuarios | `docs/deuda-tecnica.md` DT-136; `sembrar_demo.py` | Cambiar `DEMO_CLAVE`; no sembrar la demo donde haya clientes |
| B2 | El servidor publicado está atrasado | 404 en `hoy/` y `recomendaciones/` | Publicar la versión actual |
| B3 | La demo fija los id 1, 7 y 9 y no avanza el contador de la base; el primer registro real que cae en ellos falla con un mensaje engañoso | `sembrar_demo.py:44` y `:50`; `pymes_pyme_pkey` duplicada en el registro de PostgreSQL | No fijar id, o ajustar el contador al sembrar |
| B4 | En Render, los recordatorios solo se generan al arrancar | `infra/render/entrypoint.sh:37`; el temporizador solo existe en `infra/quadlet/` | Tarea diaria |
| B5 | No hay límite de máquinas ni vencimiento | 23 máquinas aceptadas; ningún campo en `Pyme` | Límite por PYME, comprobado en el servidor |

### Resta confianza

| # | Hallazgo | Evidencia |
|---|---|---|
| C1 | La API del plan responde «riesgo bajo» en Modo Básico (la app no lo muestra en ese modo) | `mantenimiento/servicio.py:73-76` |
| C2 | «Sin evidencia suficiente» no queda con ese estado. **Rectificado:** un diagnóstico sin citas no puede quedar «completo» con el modelo real | `modelo_nim.py`, `PropuestaDeDiagnostico` |
| C3 | La app ofrece el chat aunque el servidor lo tenga apagado | `config/settings.py:24`; `detalle_de_alerta.dart:40`; `pantalla_notificaciones.dart:114` |
| C4 | Con clientes reales, la limpieza de cuentas demo escribe sus correos en el registro del servidor | `depurar_usuarios_demo.py`, comprobado al reiniciar |

### Mantenibilidad

El estado general es bueno: las suites pasaron en esta rama (682 pruebas de la app y 961 del núcleo, 93 % de cobertura) y no hay `TODO` ni `FIXME` pendientes en el código revisado.

- **`paros/importacion.py:77`:** `validar` tiene complejidad 25, con un máximo recomendado de 10. Es la primera que conviene dividir. Hay otras 10 señaladas; 5 son copias generadas de `seguridad.py`.
- **`infra/render/entrypoint.sh`:** mezcla demo y producción. Es la causa común de B1, B3, B4 y C4.
- **`modelos.dart`:** 772 líneas con todos los modelos de la API. Dividir solo al tocarlo (DT-108).
- **Rendimiento:** Paros (91.6–94.0 %) y Hoy (94.6–99.5 %) no llegan a la meta de 99 % de fotogramas a tiempo.

## 4. Congruencia entre documentos y código

| Documento | Dice | El código hace | Se corrige |
|---|---|---|---|
| ADR 0062 | No confundir «sin datos» con «riesgo bajo» | El plan responde «bajo» | Código (C1) |
| Matriz, RF-07 | Sin datos responde «sin evidencia suficiente» | El modelo sin evidencia dejaba `incompleto` | Código (C2) |
| ADR 0020, RF-18 | Importar CSV está «por aprobar» | Está implementado | Documento, si apruebas la función |
| Matriz, RF-13 | Sincronizar paros está «propuesto» | Está implementado y en uso | Documento, si apruebas la función |
| ADR 0044 | Búsqueda de manuales por similitud | Solo busca palabras; no genera vectores | Documento: marcarlo como no implementado |
| DT-108 | `pantalla_hub_maquina.dart` 720 líneas, `modelos.dart` 719 | 462 y 772 | Documento |
| `docs/README.md` | El plan vigente es el del 24-dic | Existe `PLAN_2026-12-25.md` | Documento |
| Registro de deuda | No menciona B3, B4, B5, C1, C3 ni C4 | Existen | Documento: darlos de alta |

**El registro de deuda:** 136 filas: 105 hechas o cerradas y 31 pendientes. Su verificador pasa porque revisa que el registro no se contradiga a sí mismo, no que coincida con el código. Además hay filas de hasta 2 337 caracteres, difíciles de mantener.

## 5. Estrategia recomendada

**Un solo producto sencillo, medido con usuarios reales, antes de añadir más IA.** El valor comprobado está en paros, bitácora y mantenimiento. La predicción necesita lecturas que la mayoría de tus clientes no tendrá.

### Límites propuestos para la prueba

| Límite | Valor | Razón |
|---|---|---|
| Duración | 30 días | Da tiempo a acumular paros y ver el tablero |
| Máquinas activas | 5 | Igual que la licencia: se prueba lo que se compra |
| Técnicos | 3 | Permite probar el trabajo en equipo con poca carga |
| Asistente y predicción | Apagados y ocultos | No prometer lo que no se puede respaldar |
| Al vencer | Solo lectura | El cliente no pierde su historial |

Al llegar al límite solo se impide registrar otra máquina. **Nunca se bloquea un paro.** Son valores de partida, por ajustar con el piloto.

Referencia de mercado: [Fiix aparece con un plan gratuito de órdenes y activos ilimitados](https://www.capterra.com/maintenance-management-software/s/free/); sobre MaintainX las fuentes se contradicen, y [una le atribuye 2 usuarios y 5 activos](https://hackceleration.com/labs/free/cmms-software). Son comparativas de terceros, sin confirmar con los fabricantes. Competir por «gratis» no basta: la diferencia debe ser la sencillez, el español y el trabajo sin conexión.

### Orden de trabajo

1. **Separar demo y producción:** B1, B3, B4 y C4. Terminado cuando una PYME nueva se registra al primer intento y recibe su recordatorio sin reiniciar.
2. **Decir solo la verdad:** C1, C2 y C3. Terminado cuando ninguna pantalla muestra riesgo sin lecturas ni ofrece un chat apagado.
3. **Límites de la prueba:** B5. Terminado cuando la sexta máquina se rechaza con un mensaje claro y los paros siguen funcionando.
4. **Congruencia:** corregir los documentos de §4 y añadir una comprobación automática de rutas y tamaños citados.
5. **Publicar:** B2, en un plan de pago y con respaldos. El gratuito [se duerme a los 15 minutos y su base vence a los 30 días](https://render.com/docs/free), lo mismo que dura la prueba.
6. **Piloto:** 3 técnicos de 2 o 3 PYMES (cubre CQ-04, pendiente). Seguir si al menos 2 empresas registran paros cada semana sin que se les recuerde.

Quedan para después del piloto: vectores, extracción web, cobro automático y más agentes. Ninguno resuelve un bloqueo de esta lista.

## 6. Lo que no se comprobó

- El uso por técnicos reales, TalkBack y varios usuarios a la vez.
- La demo pública por dentro: no se inició sesión. Por eso no se sabe si B3 ya ocurrió allí ni si su panel activa el chat.
- Las respuestas del modelo de IA: la prueba se hizo sin salida a internet.
- Las suites completas no se repitieron para este informe; los resultados son de la misma rama, de esta sesión.

## 7. Correcciones aplicadas (2026-12-25)

Desplegadas en Render el 2026-12-26 con `4951089`. Allí solo se comprobó que el servidor responde y que las rutas nuevas existen (401 sin sesión).

Lo de arriba describe `fd558aa`. En `main` quedan resueltos B3, B4, C1, C2, C3 y C4 (DT-137 a DT-142, evidencia en `calidad/iso25012-25040.md` §3). B2 quedó resuelto al publicar. Siguen abiertos B1 (cambiar `DEMO_CLAVE`), B5 (DT-143) y la creación del primer Administrador sin demo (DT-144).
