/// Rutas de C-03 que usa la app (RF-01, DT-50, DT-51). Se declaran una vez para que el cliente y la prueba de contrato
/// (`test/contratos/nucleo_contrato_test.dart`) lean lo mismo y el contrato publicado `docs/contratos/nucleo.openapi.yaml`
/// siga siendo la fuente: si una ruta o un campo cambian allí, la prueba de la app falla antes que el usuario.
abstract final class RutasDeAuth {
  static const token = '/api/v1/auth/token/';

  /// El refresh rota: el que se envía deja de servir (por eso `ClienteApi` serializa el refresco; S8a).
  static const refresco = '/api/v1/auth/refresh/';
  static const cierre = '/api/v1/auth/logout/';
  static const perfil = '/api/v1/auth/yo/';
  static const clave = '/api/v1/auth/clave/';

  /// Un 401 aquí no significa «sesión vencida»: son credenciales malas o un refresh ya usado.
  static const deSesion = {token, cierre};
}
