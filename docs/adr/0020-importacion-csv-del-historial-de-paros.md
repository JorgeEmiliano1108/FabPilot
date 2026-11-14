# Importación del historial de paros desde un archivo CSV (RF-18)

Estado: propuesta (por aprobar; decisión D-31 [propuesto]). RF-18 es [propuesto] (Matriz §3).

**Contexto.** El pretotipo reportado por el responsable indica que las plantas con experiencia registran paros en Excel o papel; la línea base C0 del Protocolo v0.2 (aún no está en el repositorio: **no verificado**) necesita ese historial. El sistema solo crea paros desde la app (RF-05, RF-13). Un archivo de la planta es entrada no confiable (A05:2025, LLM01: la columna `causa` llega al modelo como texto).

**Decisión propuesta.**
1. **Solo CSV** en UTF-8 (D-31); sin Excel ni macros ni analizadores de hojas de cálculo. Quien tenga un `.xlsx` lo exporta a CSV.
2. **Quién y a quién.** Solo el Administrador (hoy R-01; D-33). La PYME sale del token, nunca del archivo: una columna `pyme` o cualquier columna no listada se rechaza.
3. **Columnas (esquema cerrado, las de `Paro`):** `maquina` (nombre exacto de una máquina de esa PYME), `tipo` (`planificado` o `no_planificado`), `causa` (texto de hasta 200 caracteres), `inicio` y `fin` (fecha y hora con zona; `fin` vacío = paro abierto). El archivo no trae lecturas.
4. **Límites.** Tope de tamaño y de filas por carga, probado en su borde. Valores provisionales de PL-31 [meta propuesta]: 1 MiB (1 048 576 bytes) y 5 000 filas de datos; el responsable los confirma o cambia. Cualquier fila inválida no entra y se informa con su número y su motivo.
5. **Dos pasos.** Vista previa (sin escribir nada) y confirmación. La confirmación escribe todo o nada en una transacción y deja **una** entrada de bitácora con la referencia de la carga.
6. **Idempotencia.** Una clave determinista por fila (máquina, inicio, tipo) evita duplicados al reimportar el mismo archivo; los paros importados no pisan los registrados por la app.
7. **Contra la inyección de fórmulas.** Una celda que empieza con `=`, `+`, `-` o `@` se guarda como texto y se exporta con prefijo `'`; la `causa` nunca se interpreta.
8. **Datos personales.** La `causa` puede contener nombres; se informa a quien exporte y se trata como dato no confiable (`privacidad.md` §5).

**Pruebas (todas [propuesto]):** P-U11 (validación pura, mutaciones por regla), P-I06 (vista previa y confirmación contra la API), P-S18 (fórmulas, tamaño, codificación, `pyme` o columnas ajenas en el archivo, duplicados, otra PYME).

**Consecuencias.** Un contrato nuevo (`docs/contratos/`), una pantalla (P8 [propuesto], DESIGN.md) y una condición de la puerta de datos reales (la 6). No se importa nada real antes de que la puerta esté abierta.

**Alternativas descartadas.** Aceptar `.xlsx` (macros y analizadores, más superficie); importar lecturas (volumen y formato sin definir, fuera de v0.2); crear paros uno a uno por la API sin archivo (no escala a un historial).

**Implementación de la validación (PL-31, 2026-11-14).** `nucleo/aplicaciones/paros/importacion.py` es una función pura (`validar(bytes, nombres_de_máquinas)`); acepta las columnas en cualquier orden, con BOM y saltos de línea de Windows, ignora líneas en blanco, exige fecha con zona horaria y no admite inicio ni fin en el futuro. La identidad de un paro es máquina, tipo e inicio en UTC; `uuid_de(pyme_id)` da un UUID estable por PYME para `Paro.uuid_cliente`. La causa se conserva como texto y `neutralizar_formula` se usa al exportar. Un archivo con cabecera inválida, demasiado grande o que no es UTF-8 se rechaza entero; una fila inválida no entra y se informa con su número y su motivo. Si la confirmación acepta solo las filas válidas o exige un archivo limpio lo decide PL-32.

**Implementación del endpoint (PL-32, 2026-11-14).** `POST /api/v1/paros/importar/`, multipart con `archivo` y, para confirmar, `huella` (SHA-256 del archivo previsualizado). Sin `huella` solo cuenta y no escribe; con una `huella` que no es la del archivo recibido responde 409; con una `huella` mal formada, 400; un archivo rechazado entero (cabecera, tamaño, codificación), 422 con la lista de errores. La confirmación importa las filas válidas, omite las inválidas y las lista (hasta 100, con el total), no duplica lo que ya existe (mismo UUID o misma máquina, tipo e inicio, aunque el paro viniera de la app) y escribe los paros y **una** entrada de bitácora (`importacion:<16 primeros caracteres de la huella>`) en una transacción; una confirmación simultánea del mismo archivo recibe 409 por la restricción única de `uuid_cliente`. `captured_at` de un paro importado es su inicio (no hay otro dato) y `registrado_por` es quien importa. El proxy admite 2 MB solo en esa ruta exacta (el CSV llega a 1 MiB más el envoltorio multipart); el resto de la API conserva 1 MB. Las pruebas de seguridad dirigidas (P-S18, PL-33) siguen pendientes.
