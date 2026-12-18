// DT-109: el pie de lista paginada cumple WCAG 2.2 1.4.3 con sus colores reales, en claro y oscuro. La pauta por píxeles daba un falso
// positivo a ciertos anchos (texto centrado en una fracción subpíxel); esta prueba mide lo que exige la norma.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/pie_de_lista_paginada.dart';

import '../banco.dart';

void main() {
  for (final brillo in Brightness.values) {
    testWidgets('el recuento y el error tienen contraste de al menos 4,5 en tema ${brillo.name}', (t) async {
      await montarComponente(t, PieDeListaPaginada(mostrados: 0, total: 0, error: 'Sin conexión', alCargarMas: () {}), brillo: brillo);
      expect(contrasteReal(t, find.text('Mostrando 0 de 0')), greaterThanOrEqualTo(4.5));
      expect(contrasteReal(t, find.text('Sin conexión')), greaterThanOrEqualTo(4.5));
    });
  }

  testWidgets('control negativo: un gris claro sobre el mismo fondo no llega a 4,5', (t) async {
    await montarComponente(t, const Text('gris', style: TextStyle(color: Color(0xFFAAAAAA))));
    expect(contrasteReal(t, find.text('gris')), lessThan(4.5));
  });
}
