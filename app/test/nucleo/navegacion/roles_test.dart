// Navegación por rol desde la interfaz (S2 del plan de pruebas por rol).
// La barra y el cajón muestran solo lo permitido y la guarda de rutas devuelve a
// cada rol a su pantalla inicial: ocultar no basta si una ruta se puede forzar.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/hoy/presentacion/pantalla_hoy.dart';
import 'package:mantenimiento_predictivo/funciones/panel/presentacion/pantalla_panel.dart';
import 'package:mantenimiento_predictivo/funciones/paros/presentacion/pantalla_paros.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

void main() {
  Finder enBarra(String texto) => find.descendant(of: find.byType(NavigationBar), matching: find.text(texto));
  Finder enCajon(String texto) => find.descendant(of: find.byType(Drawer), matching: find.text(texto));

  testWidgets('R-04: barra de cuatro destinos, secundarios en el cajón y campana', (t) async {
    await montar(t, Rol.r04);

    for (final etiqueta in ['Hoy', 'Máquinas', 'Paros', 'Borradores']) {
      expect(enBarra(etiqueta), findsOneWidget, reason: 'falta $etiqueta en la barra');
    }
    expect(find.byIcon(Icons.notifications_outlined), findsOneWidget);

    await t.tap(find.byTooltip('Abrir menú'));
    await t.pumpAndSettle();
    for (final etiqueta in ['Bitácora técnica', 'Componentes', 'Historial de la máquina', 'Informe técnico', 'Tablero']) {
      expect(enCajon(etiqueta), findsOneWidget, reason: 'falta $etiqueta en el cajón');
    }
  });

  testWidgets('el Técnico no puede montar el panel del operador forzando la ruta', (t) async {
    await montar(t, Rol.r04);

    GoRouterAyuda.de(t).go('/panel');
    await t.pumpAndSettle();

    expect(find.byType(PantallaPanel), findsNothing);
    expect(find.byType(PantallaHoy), findsOneWidget, reason: 'vuelve a su pantalla inicial');
  });

  testWidgets('R-05: solo el panel; forzar otra ruta lo devuelve al panel', (t) async {
    await montar(t, Rol.r05);

    expect(find.byType(NavigationBar), findsNothing, reason: 'un solo destino no necesita barra');
    expect(find.byIcon(Icons.notifications_outlined), findsNothing);
    expect(find.byType(PantallaPanel), findsOneWidget);

    GoRouterAyuda.de(t).go('/paros');
    await t.pumpAndSettle();

    expect(find.byType(PantallaParos), findsNothing);
    expect(find.byType(PantallaPanel), findsOneWidget);
  });
}
