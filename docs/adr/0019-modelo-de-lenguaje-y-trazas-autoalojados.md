# El modelo de lenguaje y las trazas corren en el servidor propio

Estado: sustituida por el ADR 0028 (2026-11-23). Quedó como propuesta (D-28) y no llegó a aprobarse.

**Contexto.** La Matriz (§2, E-01 y E-02, SA-02 «salir solo a E-01 y E-02», D-05) prevé un proveedor externo de modelo de lenguaje y LangSmith en la nube. Hoy el modelo desplegado es `ModeloNoConfigurado` (D-05 abierta) y las trazas no se verificaron (RNF-06). El producto atiende a PYMES con datos de planta; que el modelo y las trazas salgan del servidor propio amplía el riesgo de LLM02 (datos sensibles) y de cadena de suministro. Los puertos `ModeloDeLenguaje` y `Trazador` ya existen en C-04 (ADR 0011), así que solo cambian los adaptadores.

**Decisión propuesta.**
1. El modelo de lenguaje corre en un contenedor de inferencia propio, con acceso a la GPU del servidor desde Podman sin root, en la red interna y sin puertos publicados al host.
2. Las trazas van a Langfuse autoalojado, también en la red interna. LangSmith deja de ser un destino. Las dependencias de Langfuse y la licencia del modelo elegido no están verificadas: se comprueban en PL-39 y PL-36 antes de adoptarlos.
3. SA-02 (`ms-agentes`) solo sale a esos dos servicios internos; ninguna otra salida, ni a internet. La lista de hosts permitidos (DT-47) se prueba (P-S19 [propuesto]).
4. Se mantiene el enmascarado de datos personales antes de la traza y del modelo (RNF-06) aunque ambos sean internos.

**Consecuencias.**
- Hay que verificar en este servidor que la GPU es accesible desde Podman sin root y medir si un servidor atiende a varias plantas (PL-35, PL-41). Ninguna cifra de desempeño se afirma antes de medir.
- Si no hay GPU (D-32), la alternativa es otro tamaño de modelo en CPU o reabrir D-05 con un proveedor externo y enmascarado.
- Ajustan ADR 0005 (unidades Quadlet nuevas) y ADR 0009 (salida de `ms-agentes`); la Matriz §2, §6.2 y `docs/arquitectura/c4.md` cambian E-01 y E-02 de externos a internos.

**Alternativas.** Proveedor externo con enmascarado (la opción de la Matriz actual); LangSmith en la nube con solo identificadores.

**Evidencia pendiente.** Comando y salida del spike de GPU, licencia del modelo citada de su fuente, dependencias de Langfuse y medición de carga: todo `Supuesto` hasta que PL-35, PL-36, PL-39 y PL-41 lo registren.

**Evidencia parcial del spike (2026-11-14, solo lectura, sin instalar nada).** En la estación de trabajo del responsable: GPU NVIDIA GeForce RTX 4050 Laptop con 6141 MiB de memoria, controlador 620.70.06 cargado, dispositivos `/dev/nvidia*` presentes, Podman 5.8.9, SELinux en modo Enforcing, 15 GiB de RAM. **No** está instalado `nvidia-container-toolkit` y no hay especificaciones CDI en `/etc/cdi` ni en `/var/run/cdi`, así que un contenedor sin root todavía no ve la GPU. Instalarlo y generar la especificación CDI requiere privilegios de administrador del equipo: queda a decisión del responsable (D-32). Que esta estación sea el servidor del piloto, y que 6 GiB basten para un modelo útil, son **Supuesto** hasta PL-35 y PL-36.
