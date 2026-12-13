// DT-86: la edad de la última Lectura se calcula con reloj inyectable y se muestra en palabras.
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/antiguedad_de_lectura.dart';

import '../banco.dart';

void main() {
  final ahora = DateTime(2026, 12, 11, 12, 0);
  test('minutos, horas y días con el mismo reloj', () {
    expect(antiguedadDe(ahora.subtract(const Duration(minutes: 5)), ahora),
        (cantidad: 5, unidad: UnidadDeAntiguedad.minutos));
    expect(antiguedadDe(ahora.subtract(const Duration(hours: 3)), ahora),
        (cantidad: 3, unidad: UnidadDeAntiguedad.horas));
    expect(antiguedadDe(ahora.subtract(const Duration(days: 2)), ahora),
        (cantidad: 2, unidad: UnidadDeAntiguedad.dias));
  });

  testWidgets('se lee «Última lectura: hace …» con la unidad correcta', (t) async {
    await montarComponente(t, AntiguedadDeLectura(marca: ahora.subtract(const Duration(hours: 2)), ahora: ahora));
    expect(find.text('Última lectura: hace 2 h'), findsOneWidget);
  });
}
