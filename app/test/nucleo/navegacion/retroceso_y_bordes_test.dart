// ADR 0066, etapa 4: botón atrás del sistema y contenido fuera de las barras del sistema (edge-to-edge).
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

String _ruta(WidgetTester t) => GoRouterAyuda.de(t).routerDelegate.currentConfiguration.uri.path;

void main() {
  testWidgets('atrás desde otro destino principal vuelve a la pantalla inicial', (t) async {
    await montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/maquinas');
    await t.pumpAndSettle();
    await t.binding.handlePopRoute();
    await t.pumpAndSettle();
    expect(_ruta(t), '/paros');
  });

  testWidgets('atrás con el cajón abierto solo cierra el cajón', (t) async {
    await montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/maquinas');
    await t.pumpAndSettle();
    await t.tap(find.byTooltip('Abrir menú'));
    await t.pumpAndSettle();
    await t.binding.handlePopRoute();
    await t.pumpAndSettle();
    expect(find.byType(Drawer), findsNothing);
    expect(_ruta(t), '/maquinas');
  });

  testWidgets('atrás desde una pantalla de detalle vuelve a la anterior', (t) async {
    await montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/maquinas');
    await t.pumpAndSettle();
    GoRouterAyuda.de(t).push('/notificaciones');
    await t.pumpAndSettle();
    await t.binding.handlePopRoute();
    await t.pumpAndSettle();
    expect(find.byType(BackButton), findsNothing);
    expect(find.byType(NavigationBar), findsOneWidget);
  });

  for (final ruta in ['/maquinas/1', '/alertas/1', '/plan-mantenimiento/1', '/notificaciones', '/paros/nuevo']) {
    testWidgets('$ruta deja libre la barra de gestos del sistema', (t) async {
      t.view.padding = const FakeViewPadding(top: 24, bottom: 48);
      t.view.viewPadding = const FakeViewPadding(top: 24, bottom: 48);
      await montar(t, Rol.r04);
      GoRouterAyuda.de(t).push(ruta);
      await t.pumpAndSettle();
      final cuerpo = find.byType(Scaffold).last;
      final seguro = find.descendant(of: cuerpo, matching: find.byWidgetPredicate((w) => w is SafeArea && w.bottom));
      expect(seguro, findsWidgets);
    });
  }
}
