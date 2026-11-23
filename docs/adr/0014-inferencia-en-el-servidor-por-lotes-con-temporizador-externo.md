# La inferencia de C-05 corre en el servidor, por lotes, disparada por un temporizador externo

Estado: aceptada (aprobada por el responsable el 2026-11-02)

**Principios.** TL-9 (Chollet §6.3.1, PDF 209) y TL-11 (medir antes de optimizar). TL-12 (huella de cómputo) es opcional y no se aplica aquí.

**Contexto.** TL-9 dice que servir el modelo por API exige conexión confiable, tolera un viaje de ida y vuelta cercano a 500 ms y deja los datos visibles para el servidor bajo TLS. Se contrasta con las fuentes:
- **RNF-08:** p95 menor de 500 ms [meta propuesta] en las consultas del BFF *sin agentes*.
- **RF-06:** puntaje cada 15 min [meta propuesta] y alerta como máximo 60 s después del cálculo [meta propuesta].
- **RF-13 y D-10:** sin conexión el teléfono solo escribe paros; el resto se lee de caché o no está disponible, y la base local no guarda alertas.
- **RNF-06:** se refiere a las trazas del grafo de agentes (C-04) hacia LangSmith. C-05 no usa modelo de lenguaje ni LangSmith, así que RNF-06 **no aplica** a C-05.
- **Código (corregido el 2026-11-22, DT-80):** `crear_app` de `ms-prediccion` ya no construye ni descarta `EvaluarMaquina`; solo sirve `ConsultarRiesgo`. Sigue sin haber disparo ni puerto hacia C-03 con máquinas y umbrales (`MaquinaAEvaluar` exige PYME, máquina y umbral), por lo que DT-23 permanece bloqueada por D-05/D-32.

**Decisión.**
1. **Dónde.** La inferencia corre en C-05, en el servidor. No corre en el teléfono (contradice D-10) ni en el BFF.
2. **Cuándo.** Por lotes cada 15 min (RF-06), **no por petición de la app**. La app consulta el último puntaje guardado a través de C-03; abrir una pantalla nunca dispara una inferencia. Así el cálculo queda fuera del p95 de RNF-08 y no depende de la conexión del teléfono: el viaje de ida y vuelta de TL-9 no está en la ruta de ninguna petición del usuario.
3. **Quién dispara.** Un **temporizador externo** a C-05 (systemd de usuario con Quadlet, ADR 0005) invoca un endpoint interno de C-05. No hay planificador dentro del proceso.
4. **Piezas por crear (HU-05, hoy inexistentes):** el endpoint interno de C-05 que dispara el lote y un puerto hacia C-03 con las máquinas y sus umbrales.

**Consecuencias.**
- Sin conexión, el teléfono no recibe alertas nuevas, y esto es coherente con D-10 (nada de alertas en el teléfono).
- **TLS interno.** TL-9 supone datos visibles al servidor *bajo TLS*; esa suposición **no se cumple** entre C-06 → C-05 → C-03: el tráfico va en HTTP. El 2026-11-22 el responsable aceptó el riesgo por escrito mediante **D-35** (HTTP interno hasta el Sprint 12), con defensa compensatoria: red `app` `Internal=true`, ningún servicio publica puertos al host y TLS termina en el proxy. Revisar si el despliegue pasa a host compartido o varias plantas. Ver `docs/operacion/decisiones-pendientes.md` y DT-08.
- Un reinicio de C-05 no pierde ciclos y dos réplicas no duplican el lote, porque el reloj vive fuera.
- La latencia del lote (que RF-06 acota a 60 s tras el cálculo) se mide con la prueba de carga P-I04 antes de optimizar (TL-11).
- **Decidida el 2026-11-22: UNA ALERTA POR EPISODIO** (el responsable respondió «por episodio» a la recomendación fundamentada). Con lotes de 15 min, una alerta por ciclo generaría unas 96 alertas/día por máquina y una avalancha de diagnósticos, y `CONTEXT.md` da a cada Alerta un único Diagnóstico. La regla vive en `servicios/ms-prediccion/src/ms_prediccion/dominio/episodios.py`: se abre un episodio cuando el puntaje **cruza el umbral hacia arriba** y se cierra cuando baja a él o por debajo; el estado se deriva del último puntaje guardado, sin almacenar un flag duplicado. 9 pruebas y dos mutaciones (alerta por ciclo; sin puntaje anterior) verificadas. **Límite:** el último puntaje vive en memoria (ADR 0012) y se pierde al reiniciar C-05, por lo que un reinicio durante un episodio puede abrir uno nuevo; se revisará al persistir el estado del episodio con DT-23.

**Alternativas descartadas.**
- *Inferencia en el teléfono.* La base local solo guarda paros pendientes y caché de lectura (D-10, RF-13); no hay datos ni modelo allí.
- *Inferencia por petición del usuario.* Rompe RNF-08 (el cálculo entraría al p95), la acopla a la conexión del teléfono y contradice los 15 min de RF-06.
- *Planificador dentro de C-05.* Añade una librería de planificación que las fuentes no mencionan [Supuesto], pierde el ciclo si el contenedor reinicia y se duplica con dos réplicas.
