# Modelo local Qwen3-4B Q4_K_M, traza durable y criterio de Cita inventada

Status: accepted

El asistente de IA usa **Qwen3-4B en cuantización Q4_K_M** servido por un proceso de inferencia en el servidor propio, detrás del puerto `ModeloDeLenguaje`; la dirección se fija por configuración y se valida contra la lista de hosts permitidos, y la versión del modelo queda explícita. Esto sustituye al proveedor externo previsto en D-05 sin tocar el dominio (ADR 0011) y evita que las lecturas de planta salgan a terceros; ADR 0019 sigue en propuesta para el destino de trazas. La disponibilidad de GPU (D-32) no es parte de esta decisión: el adaptador funciona contra cualquier servidor compatible.

RNF-06 se interpreta como **traza durable**: cada ejecución escribe primero la traza enmascarada en el registro estructurado local y después intenta el destino externo. Si el externo falla, se registra el fallo y se conserva la traza local; así el 100 % de ejecuciones queda trazado sin depender de un servicio remoto. Finalmente, una **Cita inventada** termina como **Incompleto**, no como **Sin evidencia suficiente**: esta última es un resultado válido cuando los datos no alcanzan, mientras que aquella es una salida no confiable sobre datos que sí existían.
