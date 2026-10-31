/// Roles humanos R-01 a R-05 (Matriz §3). La app solo MUESTRA según el rol; Django decide los permisos en cada petición (MASVS-AUTH).
enum Rol {
  r01('R-01'), r02('R-02'), r03('R-03'), r04('R-04'), r05('R-05');

  const Rol(this.codigo);
  final String codigo;

  static Rol? desdeCodigo(String? c) {
    for (final r in Rol.values) {
      if (r.codigo == c) return r;
    }
    return null;
  }
}
