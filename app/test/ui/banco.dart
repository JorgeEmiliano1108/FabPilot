import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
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

/// Contraste WCAG (1.4.3) entre el color resuelto de un texto y el fondo que tiene debajo, calculado con los colores especificados.
/// `textContrastGuideline` mide píxeles rasterizados: con texto centrado en una posición subpíxel concreta el antialiasing aclara los
/// glifos y da falsos positivos (DT-109: 2,96 medido contra 15,70 real). Esta medida no depende de la rasterización.
double contrasteReal(WidgetTester t, Finder texto) {
  final parrafo = t.renderObject<RenderParagraph>(find.descendant(of: texto, matching: find.byType(RichText)).first);
  final frente = parrafo.text.style?.color ?? DefaultTextStyle.of(t.element(texto)).style.color!;
  Color? fondo;
  t.element(texto).visitAncestorElements((a) {
    final w = a.widget;
    if (w is Material && w.type != MaterialType.transparency && w.color != null) fondo = w.color;
    if (w is ColoredBox) fondo = w.color;
    if (w is DecoratedBox && w.decoration is BoxDecoration && (w.decoration as BoxDecoration).color != null) {
      fondo = (w.decoration as BoxDecoration).color;
    }
    return fondo == null;
  });
  return contrasteEntre(frente, fondo ?? Theme.of(t.element(texto)).scaffoldBackgroundColor);
}

double contrasteEntre(Color a, Color b) {
  final la = a.computeLuminance(), lb = b.computeLuminance();
  return ((la > lb ? la : lb) + 0.05) / ((la > lb ? lb : la) + 0.05);
}
