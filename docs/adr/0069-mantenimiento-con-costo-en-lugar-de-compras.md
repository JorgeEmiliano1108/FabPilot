# FabPilot predice el mantenimiento y su costo; deja de proponer compras

Estado: aceptada (2026-12-26). Sustituye a los ADR 0029, 0046 y 0053; amplía el ADR 0062.

**Contexto.** El producto proponía comprar un repuesto, pedía aprobarlo y abría un pago de prueba. A una PYME sin sensores eso no le resuelve nada: no sabe cuándo revisar la máquina ni cuánto le cuesta no hacerlo. Además no existía ningún dato de costo.

**Decisión.**
1. **Fuera las compras:** borradores, aprobaciones, pagos, límite de monto, repuestos y las herramientas de compra del Asistente (T-04, T-05). No se borran datos: las tablas quedan sin uso y la Bitácora intacta.
2. **Predicción de mantenimiento en el núcleo**, determinista y sin modelo de lenguaje. Fecha: la de la Ficha aprobada o el intervalo por defecto (ADR 0062); con tres o más fallas (paros no planificados) también cuenta la mediana del tiempo entre ellas desde la última falla o revisión, y gana la más próxima. Nunca es anterior a la compra.
3. **Costo aproximado del paro:** costo por hora de la Máquina (lo escribe el Técnico, MXN, opcional) × mediana de la duración de sus paros no planificados cerrados. Si falta un dato se dice cuál; no se inventa una cifra.
4. **Fecha de compra obligatoria** al registrar una Máquina; las ya registradas sin ella siguen válidas y la app la pide.

**Consecuencias.** Es una estimación de calendario, no una predicción de falla: la app declara en qué se basa. Mejora con los paros registrados. Las versiones de la app anteriores a la 0.1.5 ven la lista de Borradores vacía (`GET /api/v1/borradores/` queda, solo de lectura, hasta que no haya ninguna instalada); su catálogo de repuestos deja de cargar y su alta de máquina, sin fecha de compra, se rechaza.

**Alternativas descartadas.** Que el Asistente calcule la fecha o el costo: no sería comprobable y podría inventar. Un costo por hora único por empresa: oculta que unas máquinas paran la línea y otras no.

El servicio de agentes queda apagado en la demo de Render; se enciende con `AGENTES_EN_RENDER=true`. En la instalación local sigue encendido.

En la app, «Mantenimiento» ocupa el lugar de «Borradores» en la barra. Historial e Informe salen del menú y se abren desde cada Máquina, con ella ya elegida. «Hoy» y el Tablero usan el mismo cálculo.
