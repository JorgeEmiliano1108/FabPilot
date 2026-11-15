// ADR 0022, regla 4: un solo modelo de estado para toda pantalla (DESIGN.md §7). Las plantillas lo pintan; aquí se prueba que el
// `switch` sobre él es exhaustivo y que cada caso lleva lo que la plantilla necesita.
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/estado_de_pantalla.dart';

String describir(EstadoDePantalla<List<int>> e) => switch (e) {
      Cargando() => 'cargando',
      Vacio() => 'vacío',
      ErrorDePantalla(:final mensaje, :final reintentable) => 'error: $mensaje (${reintentable ? 'reintentar' : 'sin reintento'})',
      ConDatos(:final datos) => 'datos: ${datos.length}',
      SinConexion(:final guardados) => 'sin conexión: ${guardados?.length ?? 'nada guardado'}',
    };

void main() {
  test('cada caso se distingue y lleva su información', () {
    expect(describir(const Cargando()), 'cargando');
    expect(describir(const Vacio()), 'vacío');
    expect(describir(const ErrorDePantalla('No se pudo cargar. Revisa tu conexión.')), 'error: No se pudo cargar. Revisa tu conexión. (reintentar)');
    expect(describir(const ErrorDePantalla('Tu rol no puede ver esto.', reintentable: false)), 'error: Tu rol no puede ver esto. (sin reintento)');
    expect(describir(const ConDatos([1, 2])), 'datos: 2');
    expect(describir(const SinConexion([1])), 'sin conexión: 1');
    expect(describir(const SinConexion(null)), 'sin conexión: nada guardado');
  });

  test('desde una lista: vacía es Vacio y con elementos es ConDatos', () {
    expect(EstadoDePantalla.desdeLista(<int>[]), isA<Vacio<List<int>>>());
    expect(EstadoDePantalla.desdeLista([3]), isA<ConDatos<List<int>>>());
  });

  test('un mensaje de error nunca puede ser un código ni estar vacío (DESIGN.md §7)', () {
    expect(() => ErrorDePantalla(''), throwsA(isA<AssertionError>()));
    expect(() => ErrorDePantalla('403'), throwsA(isA<AssertionError>()));
  });
}
