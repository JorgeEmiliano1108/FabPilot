import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/l10n/textos.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tema.dart';

/// Monta un componente de `ui/` solo, con el tema y las traducciones reales (ADR 0022). `escala` simula el texto del sistema al 200 %.
Future<void> montarComponente(WidgetTester t, Widget componente,
    {Brightness brillo = Brightness.light, double escala = 1, Size tam = const Size(412, 300)}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  await t.pumpWidget(MaterialApp(
    theme: construirTema(brillo),
    locale: const Locale('es', 'MX'),
    localizationsDelegates: Textos.localizationsDelegates,
    supportedLocales: Textos.supportedLocales,
    home: MediaQuery.withClampedTextScaling(
      minScaleFactor: escala,
      maxScaleFactor: escala,
      child: Scaffold(body: Center(child: RepaintBoundary(key: const Key('componente'), child: Padding(padding: const EdgeInsets.all(8), child: componente)))),
    ),
  ));
  await t.pump();
}

/// Las tres pautas de accesibilidad de la definición de terminado (ADR 0022): objetivo táctil, etiqueta y contraste.
Future<void> cumpleAccesibilidad(WidgetTester t) async {
  final manejo = t.ensureSemantics();
  await expectLater(t, meetsGuideline(androidTapTargetGuideline));
  await expectLater(t, meetsGuideline(labeledTapTargetGuideline));
  await expectLater(t, meetsGuideline(textContrastGuideline));
  manejo.dispose();
}

/// Golden del componente: un archivo por nombre en `goldens/`.
Future<void> coincideConGolden(WidgetTester t, String nombre) =>
    expectLater(find.byKey(const Key('componente')), matchesGoldenFile('goldens/$nombre.png'));
