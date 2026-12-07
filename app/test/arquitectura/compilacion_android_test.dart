// F-02, RNF-01/RNF-09 (WP-01b/S3): el APK release habla por HTTPS, no acepta tráfico en claro,
// no expone copias de seguridad y nunca se firma con la clave de depuración.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

String leer(String ruta) => File(ruta).readAsStringSync();

void main() {
  final manifiesto = leer('android/app/src/main/AndroidManifest.xml');
  final gradle = leer('android/app/build.gradle.kts');

  test('el manifiesto declara INTERNET en todas las variantes', () {
    expect(manifiesto, contains('android.permission.INTERNET'));
  });

  test('el manifiesto desactiva copias de seguridad y tráfico en claro', () {
    expect(manifiesto, contains('android:allowBackup="false"'));
    expect(manifiesto, contains('android:usesCleartextTraffic="false"'));
  });

  test('release se firma con key.properties, nunca con la clave de depuración', () {
    expect(gradle, contains('key.properties'));
    expect(gradle, isNot(contains('signingConfigs.getByName("debug")')));
  });
}
