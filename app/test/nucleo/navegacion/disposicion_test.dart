// ADR 0066 / DESIGN §3.4: un solo lugar decide la navegación según la ventana.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/navegacion/disposicion.dart';

void main() {
  test('las clases de ventana de DESIGN §3.4', () {
    expect(Disposicion.de(const Size(412, 915)), Disposicion.compacta);
    expect(Disposicion.de(const Size(599, 900)), Disposicion.compacta);
    expect(Disposicion.de(const Size(600, 900)), Disposicion.mediana);
    expect(Disposicion.de(const Size(839, 900)), Disposicion.mediana);
    expect(Disposicion.de(const Size(840, 900)), Disposicion.expandida);
    expect(Disposicion.de(const Size(1600, 900)), Disposicion.expandida);
  });

  test('un teléfono en horizontal sigue siendo compacto: la altura también decide', () {
    expect(Disposicion.de(const Size(915, 412)), Disposicion.compacta);
  });
}
