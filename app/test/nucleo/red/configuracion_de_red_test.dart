import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// Zero trust de red (ADR 0040): la APK pública fija solo las roots del endpoint
/// de Render. Nunca el almacén del sistema, nunca cleartext, nunca la IP hotspot.
void main() {
  const xml = 'android/app/src/main/res/xml/network_security_config.xml';
  const raw = 'android/app/src/main/res/raw';

  test('HTTPS obligatorio y trust anchors públicos fijados', () {
    final contenido = File(xml).readAsStringSync();

    expect(contenido, contains('cleartextTrafficPermitted="false"'));
    expect(contenido, contains('@raw/isrg_root_x1'));
    expect(contenido, contains('@raw/gts_root_r4'));
    expect(contenido, isNot(contains('@raw/fabpilot_ca')));
    expect(contenido, isNot(contains('src="system"')));
    expect(contenido, isNot(contains('src="user"')));
  });

  test('los archivos de roots son certificados PEM reales', () {
    for (final nombre in ['isrg_root_x1.crt', 'gts_root_r4.crt']) {
      final ruta = '$raw/$nombre';
      expect(File(ruta).existsSync(), isTrue, reason: 'falta $ruta');
      final pem = File(ruta).readAsStringSync();
      expect(pem, contains('-----BEGIN CERTIFICATE-----'));
      expect(pem, contains('-----END CERTIFICATE-----'));
    }
  });

  test('el cliente no lleva la IP privada del hotspot', () {
    final codigo = File('lib/nucleo/red/cliente_api.dart').readAsStringSync();
    expect(codigo, isNot(contains('10.42.0.1')));
  });
}
