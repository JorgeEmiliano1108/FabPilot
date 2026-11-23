# Ficha técnica de la Máquina y Longevidad determinista

Status: accepted

La ampliación del PRD `multiagente-qwen3` (S9) incorpora una **Ficha técnica** verificable en C-03: tipo, fabricante, modelo, fecha de puesta en marcha, horas de operación y cero o más **Componentes** con horas al instalar, vida útil e intervalo de mantenimiento. Requiere migración de esquema; el alcance original S1–S8 no la necesitaba y por eso el PRD decía «sin cambios de esquema» (D-36).

La **Longevidad** (horas, edad, desgaste, vida restante, MTBF y MTTR) la calcula un módulo puro del dominio de C-04 antes de construir la petición al modelo. El Asistente de IA recibe el resultado, nunca las reglas: cuando falta el contador de horas, la fecha o las horas de instalación de un Componente, el campo correspondiente es desconocido (`None`) y no se imputa una cifra. Así se mantiene la exactitud exigida por RF-07/LLM09 sin depender de que el modelo acierte una operación aritmética.

Un único constructor arma el contexto del modelo (`contexto_de_diagnostico.py`), con las mismas reglas para AG-03 y AG-04: solo IDs y datos técnicos, causa recortada y enmascarada, y sin número de serie. T-06 lee la ficha de la Máquina de la alerta con el token de SA-02 y su PYME; sin adaptador o sin ficha devuelve `None` y la ejecución sigue con el contexto anterior.
