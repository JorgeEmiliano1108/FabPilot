# Interfaz de administración de Django para HU-02

Estado: aceptada (2026-12-11)

**Contexto.** El Plan configura máquinas, umbrales y catálogo en el admin de Django, pero el proxy solo publica `/api` e `/ingesta` (RNF-01). DESIGN.md excluye esa configuración de la app.

**Decisión.** El admin se monta en `/api/admin/`, desactivado por defecto (`ADMIN_HABILITADO=false`) y con permisos solo para R-01 (D-33: R-02 se consolidó en R-01); el filtro por PYME aplica también ahí. Se habilita en desarrollo.

**Consecuencias.** Publica una superficie de ataque mayor si se activa en producción (A02:2025). Se registra como riesgo.

**Alternativas descartadas.** No publicarlo y administrar con `manage.py`: inviable para R-01.
