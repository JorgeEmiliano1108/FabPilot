// Responsividad medida, no solo «no desborda» (auditoría UX del 2026-12-09): el Hub decide su
// maestro-detalle con el ancho real que tiene, la barra inferior crece con el texto del sistema y
// las hojas se acotan al espacio que queda por encima del teclado. La matriz de pantallas cubre lo demás.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/alerta/presentacion/hoja_de_evidencia.dart';
import 'package:mantenimiento_predictivo/l10n/textos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tema.dart';

import '../ayudas.dart';

void main() {
  testWidgets('el Hub no abre el maestro-detalle por debajo de 840 dp', (t) async {
    await montar(t, Rol.r04, tam: const Size(700, 1000));
    GoRouterAyuda.de(t).go('/maquinas/1');
    await t.pumpAndSettle();
    expect(find.text('Buscar máquina'), findsNothing);
  });

  testWidgets('el Hub abre el maestro-detalle a 840 dp o más, con detalle suficiente', (t) async {
    await montar(t, Rol.r01, tam: const Size(840, 900));
    GoRouterAyuda.de(t).go('/maquinas/1');
    await t.pumpAndSettle();
    expect(find.text('Buscar máquina'), findsOneWidget);
    // 840 - 320 de la lista maestra - 1 del divisor: el detalle no queda aplastado.
    expect(t.getSize(find.byKey(const Key('detalle-del-hub'))).width, greaterThanOrEqualTo(500));
  });

  testWidgets('la barra inferior crece con el texto del sistema en vez de recortar las etiquetas', (t) async {
    await montar(t, Rol.r01, tam: const Size(412, 915), escala: 2.0);
    GoRouterAyuda.de(t).go('/hoy');
    await t.pumpAndSettle();
    expect(t.getSize(find.byType(NavigationBar)).height, greaterThan(80));
  });

  Future<void> montarHoja(WidgetTester t, {double teclado = 0}) async {
    t.view.physicalSize = const Size(412, 915);
    t.view.devicePixelRatio = 1;
    t.view.viewInsets = FakeViewPadding(bottom: teclado);
    addTearDown(t.view.reset);
    await t.pumpWidget(MaterialApp(
      theme: construirTema(Brightness.light),
      locale: const Locale('es', 'MX'),
      localizationsDelegates: Textos.localizationsDelegates,
      supportedLocales: Textos.supportedLocales,
      home: Scaffold(
        body: Builder(
          builder: (c) => TextButton(
            onPressed: () => showModalBottomSheet<void>(
              context: c,
              isScrollControlled: true,
              builder: (_) => const MarcoDeHoja(
                titulo: 'Evidencia',
                child: Column(children: [
                  Text('Una cita larga de evidencia'),
                  SizedBox(height: 2000),
                ]),
              ),
            ),
            child: const Text('Abrir'),
          ),
        ),
      ),
    ));
    await t.tap(find.text('Abrir'));
    await t.pumpAndSettle();
  }

  testWidgets('sin teclado, la hoja usa el 80 % de la pantalla como máximo', (t) async {
    await montarHoja(t);
    expect(t.getSize(find.byKey(const Key('marco-de-hoja'))).height, lessThanOrEqualTo(915 * 0.8 + 1));
  });

  testWidgets('con el teclado abierto, la hoja se acota al espacio que queda y se desplaza por encima', (t) async {
    await montarHoja(t, teclado: 300);
    // 915 - 300 de teclado = 615 visibles; la hoja no puede medir el 80 % de la pantalla completa.
    expect(t.getSize(find.byKey(const Key('marco-de-hoja'))).height, lessThanOrEqualTo((915 - 300) * 0.8 + 1));
    expect(t.getBottomLeft(find.byKey(const Key('marco-de-hoja'))).dy, lessThanOrEqualTo(915 - 300));
  });
}
