// Configuración de todas las pruebas: carga Roboto y Material Icons reales del SDK de Flutter para que los goldens muestren el texto y
// la FORMA de los iconos (DT-53: el riesgo se distingue por forma). Sin esto Flutter dibuja bloques y cuadrados. Las fuentes no se copian
// al repositorio: salen de `FLUTTER_ROOT`, que el propio `flutter test` define. Los goldens dependen del motor de dibujo: se generan y
// comparan en un mismo entorno (ADR 0022).
import 'dart:async';
import 'dart:io';

import 'package:flutter/services.dart';

Future<void> testExecutable(FutureOr<void> Function() pruebas) async {
  final raiz = Platform.environment['FLUTTER_ROOT'];
  if (raiz != null) {
    final dir = '$raiz/bin/cache/artifacts/material_fonts';
    Future<void> cargar(String familia, List<String> archivos) async {
      final cargador = FontLoader(familia);
      for (final a in archivos) {
        final f = File('$dir/$a');
        if (f.existsSync()) cargador.addFont(Future.value(ByteData.sublistView(f.readAsBytesSync())));
      }
      await cargador.load();
    }
    await cargar('Roboto', ['Roboto-Regular.ttf', 'Roboto-Medium.ttf']);
    await cargar('MaterialIcons', ['MaterialIcons-Regular.otf']);
  }
  await pruebas();
}
