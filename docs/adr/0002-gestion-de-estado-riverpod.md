# Gestión de estado en Flutter: Riverpod

Estado: aceptada (propuesta de arquitectura; la Matriz no la define)

**Contexto.** C-01 necesita inyectar repositorios, el rol de la sesión y el estado de conexión, y probarlos sin el árbol de widgets. DESIGN.md §11 pide un widget por estado global reutilizable.

**Decisión.** Riverpod (`flutter_riverpod`) con proveedores por funcionalidad. La capa de dominio de cada funcionalidad no importa Flutter.

**Consecuencias.** Los repositorios se reemplazan por falsos en `ProviderScope(overrides: ...)`, lo que habilita los `golden tests` y `integration_test` de DESIGN.md §11. Genera una dependencia más que fijar y escanear (MASVS-CODE).

**Alternativas descartadas.** Bloc: más código repetitivo para un equipo de una persona. Provider: sin verificación en compilación de dependencias entre proveedores.
