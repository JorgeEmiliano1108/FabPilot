/// ADR 0022, regla 4: el único modelo de estado de una pantalla (DESIGN.md §7). Las plantillas de `ui/plantillas/` pintan los cinco
/// casos de la misma forma; las páginas solo deciden en qué caso están. Es sellado: un `switch` que olvide un caso no compila.
sealed class EstadoDePantalla<T> {
  const EstadoDePantalla();

  /// Una lista vacía es «vacío» (con su mensaje y acción), no una lista sin filas.
  static EstadoDePantalla<List<E>> desdeLista<E>(List<E> elementos) => elementos.isEmpty ? Vacio<List<E>>() : ConDatos(elementos);
}

/// Primera carga: la plantilla muestra el esqueleto con la forma del contenido, no un spinner prolongado (RNF-08).
final class Cargando<T> extends EstadoDePantalla<T> {
  const Cargando();
}

/// No hay nada que mostrar: la plantilla muestra icono, por qué y la acción posible.
final class Vacio<T> extends EstadoDePantalla<T> {
  const Vacio();
}

/// Algo falló. El mensaje es lenguaje humano que dice cómo seguir; nunca un código como 403 o 500 (DESIGN.md §7).
final class ErrorDePantalla<T> extends EstadoDePantalla<T> {
  const ErrorDePantalla(this.mensaje, {this.reintentable = true})
      : assert(mensaje != ''),
        assert(mensaje != '400' && mensaje != '401' && mensaje != '403' && mensaje != '404' && mensaje != '409' && mensaje != '500');
  final String mensaje;
  final bool reintentable;
}

final class ConDatos<T> extends EstadoDePantalla<T> {
  const ConDatos(this.datos);
  final T datos;
}

/// Sin red: se muestran los datos guardados (si los hay) con el aviso de que pueden estar desactualizados.
final class SinConexion<T> extends EstadoDePantalla<T> {
  const SinConexion(this.guardados, {this.actualizadoEn});
  final T? guardados;
  final DateTime? actualizadoEn;
}
