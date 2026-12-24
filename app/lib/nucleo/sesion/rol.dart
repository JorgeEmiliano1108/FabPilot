/// Roles humanos (Matriz §6.1, ADR 0065 y 0068): Técnico en una PYME y Administrador de la aplicación. La app solo MUESTRA según el rol; Django decide los permisos en cada petición (MASVS-AUTH).
enum Rol {
  r04('R-04'), r05('R-05');

  const Rol(this.codigo);
  final String codigo;

  static Rol? desdeCodigo(String? c) {
    for (final r in Rol.values) {
      if (r.codigo == c) return r;
    }
    return null;
  }
}
