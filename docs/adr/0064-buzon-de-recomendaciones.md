# El Buzón de recomendaciones lo lee el administrador de la aplicación

Estado: aceptada (2026-12-22). Amplía el ADR 0042.

**Contexto.** Quien usa FabPilot no tenía cómo decir qué mejoraría. El `Feedback` del ADR 0047 valora un diagnóstico o un repuesto
concreto, se queda dentro de la PYME y no sirve para opinar sobre la app. El ADR 0042 dice que R-05 no ve datos de negocio; un texto
libre escrito por una persona de una PYME podría contenerlos.

**Decisión.**
1. El Administrador (R-01) y el Técnico (R-04) escriben en el **Buzón de recomendaciones**; solo R-05 lee, en una pestaña de su panel.
2. R-05 ve el texto, la PYME, el rol y la fecha. **No ve el nombre ni el correo** de quien escribe.
3. Antes de guardar se enmascaran correos, teléfonos y secretos. No se enmascaran nombres propios: la regla del feedback toma dos
   palabras con mayúscula por una persona y dañaría frases como «Modo Básico».
4. El formulario dice quién lo leerá y pide no escribir datos personales ni de clientes.
5. Tope de 1000 caracteres y 10 envíos por hora y persona [Supuesto]; cada consulta del Buzón queda en la bitácora de plataforma.

**Riesgo aceptado.** Alguien puede escribir un nombre propio o un dato de negocio en el texto pese al aviso, y R-05 lo leerá. Es un
mensaje que la persona dirige a R-05 a sabiendas.

**Alternativas descartadas.** Que lo lea R-01 (las recomendaciones no llegarían a quien mantiene la app, y el Técnico escribiría sabiendo
que lo lee su jefe); reutilizar `Feedback` (exige un objeto al que referirse y es de la PYME); enviar un correo (saca el texto del sistema).

**Fuera de alcance.** Responder, marcar como leída, borrar y notificar a R-05. El límite de ritmo usa la caché de cada proceso de
gunicorn, así que el tope efectivo puede llegar al doble.
