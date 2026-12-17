import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/red/ca_de_desarrollo.dart';

void main() {
  test('sin CA definida se usa el cliente normal', () {
    expect(contextoConCaLocal(b64: ''), isNull);
  });

  test('en release nunca se activa, aunque llegue la variable', () {
    expect(contextoConCaLocal(b64: base64.encode(utf8.encode('ca')), release: true), isNull);
  });

  test('una CA que no es base64 falla con un mensaje accionable', () {
    expect(() => contextoConCaLocal(b64: '%%%', release: false),
        throwsA(isA<StateError>().having((e) => e.message, 'mensaje', contains('CA_LOCAL_B64'))));
  });
}
