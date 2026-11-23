# El modelo de lenguaje y las trazas corren en el servidor propio

Estado: propuesta para las trazas (D-28). La parte de modelo quedó resuelta por **D-05/ADR 0026**: Qwen3-4B Q4_K_M servido localmente; este ADR sigue en propuesta para Langfuse y para la medición de carga.

**Contexto.** La Matriz (§2, E-01 y E-02, SA-02 «salir solo a E-01 y E-02», D-05) prevé un proveedor externo de modelo de lenguaje y LangSmith en la nube. Hoy el modelo desplegado es `ModeloQwen3` (ADR 0026) y las trazas tienen destino durable local con mejor esfuerzo al destino externo (ADR 0026). El producto atiende a PYMES con datos de planta; que el modelo y las trazas salgan del servidor propio amplía el riesgo de LLM02 (datos sensibles) y de cadena de suministro. Los puertos `ModeloDeLenguaje` y `Trazador` ya existen en C-04 (ADR 0011), así que solo cambian los adaptadores.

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

**Evidencia del spike (2026-11-22; solo lectura, sin instalar ni descargar modelos).**

| Comando | Salida | Conclusión |
|---|---|---|
| `nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader` | `NVIDIA GeForce RTX 4050 Laptop GPU, 6141 MiB, 620.70.06` | GPU real, confirmada en este entorno |
| `nvidia-smi --query-gpu=memory.free --format=csv,noheader` | `5300 MiB` | Memoria libre insuficiente para un 7B en BF16 |
| `podman version`; `podman info --format '{{.Host.Security.Rootless}}'` | `podman version 6.2.0`; `true` | Podman rootless disponible |
| `command -v nvidia-container-toolkit nvidia-ctk`; `ls /etc/cdi` | no instalados; sin directorio | Un contenedor sin root **todavía no ve la GPU**: PL-35 sigue bloqueado |

**PL-36 — licencias leídas de la fuente (2026-11-22):**
- `Qwen/Qwen2.5-7B-Instruct` → `apache-2.0` (https://huggingface.co/Qwen/Qwen2.5-7B-Instruct); 7.61 B parámetros, BF16.
- `mistralai/Mistral-7B-Instruct-v0.3` → `apache-2.0` (https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3); 7 B, BF16.
- Ambos en BF16 ocupan ~14–16 GiB > 6141 MiB: hace falta cuantización. Tamaño y calidad del modelo cuantizado, **no verificados**.

**PL-39 — Langfuse (LICENSE leído el 2026-11-22, https://raw.githubusercontent.com/langfuse/langfuse/main/LICENSE):** MIT Expat fuera de `ee/`, `web/src/ee/`, `worker/src/ee/` y `packages/shared/src/server/ee/`; esos directorios tienen licencia propia (`ee/LICENSE`, **no leída**). Dependencias y arranque del Quadlet siguen sin verificar.

Esta evidencia permite decidir D-05/D-32; **no decide por el responsable**.
