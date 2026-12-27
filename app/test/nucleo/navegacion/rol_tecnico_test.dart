import 'package:mantenimiento_predictivo/nucleo/navegacion/destinos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:flutter_test/flutter_test.dart';

/// ADR 0065: se retiró el Administrador de la PYME; el Técnico hace todo lo que hacía.
void main() {
  test('solo existen el Técnico y el Administrador de la aplicación', () {
    expect([for (final r in Rol.values) r.codigo], ['R-04', 'R-05']);
  });

  test('el Técnico llega a las pantallas que eran del Administrador', () {
    for (final ruta in ['/hoy', '/mantenimiento', '/componentes', '/tablero', '/notificaciones']) {
      expect(rutaPermitida(Rol.r04, ruta), isTrue, reason: ruta);
    }
    expect(tieneCampana(Rol.r04), isTrue);
  });
}
