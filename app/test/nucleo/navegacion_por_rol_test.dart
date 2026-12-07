import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

import '../ayudas.dart';

List<String> etiquetasDeBarra(WidgetTester t) =>
    t.widgetList<NavigationDestination>(find.byType(NavigationDestination)).map((d) => d.label).toList();

void main() {
  group('DESIGN §3.2: barra inferior, campana y pantalla inicial por rol', () {
    testWidgets('R-04: inicia en Paros y ve solo tres destinos principales, sin campana', (t) async {
      await montar(t, Rol.r04);
      expect(etiquetasDeBarra(t), ['Paros', 'Historial', 'Informe']);
      expect(find.byIcon(Icons.notifications_outlined), findsNothing);
      expect(find.text('Paros'), findsWidgets);
    });

    testWidgets('R-02: cinco destinos del Administrador y campana', (t) async {
      await montar(t, Rol.r02);
      expect(etiquetasDeBarra(t), ['Máquinas', 'Paros', 'Borradores', 'Administrar', 'Bitácora']);
      expect(find.byIcon(Icons.notifications_outlined), findsOneWidget);
    });

    testWidgets('R-01 (Administrador, D-33): cinco destinos y campana', (t) async {
      await montar(t, Rol.r01);
      expect(etiquetasDeBarra(t), ['Máquinas', 'Paros', 'Borradores', 'Administrar', 'Bitácora']);
      expect(find.byIcon(Icons.notifications_outlined), findsOneWidget);
    });

    testWidgets('el nombre de la PYME está siempre visible en la barra superior (RF-02)', (t) async {
      await montar(t, Rol.r02);
      expect(find.text(pyme), findsOneWidget);
    });
  });

  group('Guardas de ruta: lo que el rol no puede hacer no se muestra (RNF-03)', () {
    testWidgets('sin sesión se queda en el inicio de sesión', (t) async {
      t.view.physicalSize = const Size(412, 915);
      t.view.devicePixelRatio = 1;
      addTearDown(t.view.reset);
      await montar(t, Rol.r04);
      // cerrar sesión devuelve a P1
      final c = await montar(t, Rol.r04);
      c.read(sesionProvider.notifier).cerrar();
      await t.pumpAndSettle();
      expect(find.text('Inicio de sesión'), findsOneWidget);
    });

    testWidgets('R-04 no entra a Borradores, Componentes ni Notificaciones: lo regresan a Paros', (t) async {
      final c = await montar(t, Rol.r04);
      final router = GoRouterAyuda.de(t);
      for (final ruta in ['/borradores', '/componentes', '/notificaciones', '/tablero']) {
        router.go(ruta);
        await t.pumpAndSettle();
        expect(router.state.uri.path, '/paros', reason: ruta);
      }
      expect(c.read(sesionProvider).rol, Rol.r04);
    });

    testWidgets('R-05 no entra al tablero: lo regresan a su pantalla inicial', (t) async {
      final c = await montar(t, Rol.r05);
      final router = GoRouterAyuda.de(t);
      router.go('/tablero');
      await t.pumpAndSettle();
      expect(router.state.uri.path, '/panel', reason: 'tablero');
      expect(c.read(sesionProvider).rol, Rol.r05);
    });

    testWidgets('R-01 entra al tablero: la guarda no puede rebotar un destino que el cajón ofrece (RF-10)', (t) async {
      final c = await montar(t, Rol.r01);
      final router = GoRouterAyuda.de(t);
      router.go('/tablero');
      await t.pumpAndSettle();
      expect(router.state.uri.path, '/tablero', reason: 'tablero');
      expect(c.read(sesionProvider).rol, Rol.r01);
    });

    testWidgets('R-04 entra a Máquinas y al detalle de una Alerta', (t) async {
      await montar(t, Rol.r04);
      final router = GoRouterAyuda.de(t);
      for (final ruta in ['/maquinas', '/alerta/7']) {
        router.go(ruta);
        await t.pumpAndSettle();
        expect(router.state.uri.path, ruta, reason: ruta);
      }
    });

    testWidgets('R-01 (Administrador) entra a Máquinas, Paros, Borradores y una alerta; R-04 no entra a Borradores (D-33)', (t) async {
      await montar(t, Rol.r01);
      final router = GoRouterAyuda.de(t);
      for (final ruta in ['/maquinas', '/paros', '/borradores', '/componentes', '/bitacora', '/historial', '/informe']) {
        router.go(ruta);
        await t.pumpAndSettle();
        expect(router.state.uri.path, ruta);
      }
    });

    testWidgets('una ruta desconocida se deniega por defecto', (t) async {
      await montar(t, Rol.r02);
      final router = GoRouterAyuda.de(t);
      router.go('/admin');
      await t.pumpAndSettle();
      expect(router.state.uri.path, '/maquinas');
    });
  });

  group('DESIGN §3.4: adaptación al ancho', () {
    testWidgets('compacto (<600): barra inferior y cajón modal', (t) async {
      await montar(t, Rol.r02, tam: const Size(412, 915));
      expect(find.byType(NavigationBar), findsOneWidget);
      expect(find.byType(NavigationRail), findsNothing);
    });

    testWidgets('mediano (600–839): riel de navegación', (t) async {
      await montar(t, Rol.r02, tam: const Size(720, 900));
      expect(find.byType(NavigationBar), findsNothing);
      expect(find.byType(NavigationRail), findsOneWidget);
    });

    testWidgets('expandido (≥840): cajón permanente con destinos y sin hamburguesa', (t) async {
      await montar(t, Rol.r02, tam: const Size(1000, 800));
      expect(find.byType(NavigationBar), findsNothing);
      expect(find.byType(NavigationRail), findsNothing);
      expect(find.byIcon(Icons.menu), findsNothing);
      expect(find.text('Cerrar sesión'), findsOneWidget);
    });
  });

  group('Cajón (DESIGN §3.3)', () {
    testWidgets('la hamburguesa mide ≥48 dp, tiene etiqueta y abre el cajón con PYME, usuario y rol', (t) async {
      await montar(t, Rol.r02);
      final tam = t.getSize(find.byIcon(Icons.menu));
      final boton = t.getSize(find.byTooltip('Abrir menú'));
      expect(boton.width >= 48 && boton.height >= 48, isTrue, reason: '$boton');
      expect(tam.width, lessThanOrEqualTo(48));
      await t.tap(find.byTooltip('Abrir menú'));
      await t.pumpAndSettle();
      expect(find.text('Usuario de prueba'), findsOneWidget);
      expect(find.text('Jefe de mantenimiento'), findsOneWidget);
      expect(find.text('Cerrar sesión'), findsOneWidget);
    });

    testWidgets('el cajón del Técnico ofrece los destinos secundarios y no invita a RF-13', (t) async {
      await montar(t, Rol.r04);
      await t.tap(find.byTooltip('Abrir menú'));
      await t.pumpAndSettle();
      expect(find.text('Máquinas'), findsWidgets);
      expect(find.text('Bitácora técnica'), findsWidgets);
      expect(find.textContaining('Pendientes de enviar'), findsNothing);
    });

    testWidgets('el cajón del Administrador ofrece Historial e Informe sin repetir los principales', (t) async {
      await montar(t, Rol.r01);
      await t.tap(find.byTooltip('Abrir menú'));
      await t.pumpAndSettle();
      expect(find.text('Historial de la máquina'), findsOneWidget);
      expect(find.text('Informe técnico'), findsOneWidget);
      // Los destinos principales están en la barra, no se repiten dentro del cajón.
      expect(find.descendant(of: find.byType(Drawer), matching: find.text('Borradores')), findsNothing);
    });

    testWidgets('el cajón del Administrador ofrece Tablero como destino secundario (RF-10, P6)', (t) async {
      await montar(t, Rol.r01);
      await t.tap(find.byTooltip('Abrir menú'));
      await t.pumpAndSettle();
      expect(find.text('Tablero'), findsOneWidget);
    });

    testWidgets('elegir un destino secundario cierra el cajón (DESIGN §3.1)', (t) async {
      await montar(t, Rol.r01);
      await t.tap(find.byTooltip('Abrir menú'));
      await t.pumpAndSettle();
      await t.tap(find.text('Historial de la máquina'));
      await t.pumpAndSettle();
      expect(GoRouterAyuda.de(t).state.uri.path, '/historial');
      expect(find.byType(Drawer), findsNothing);
    });

    testWidgets('cerrar sesión regresa al inicio de sesión', (t) async {
      await montar(t, Rol.r02);
      await t.tap(find.byTooltip('Abrir menú'));
      await t.pumpAndSettle();
      await t.tap(find.text('Cerrar sesión'));
      await t.pumpAndSettle();
      expect(find.text('Inicio de sesión'), findsOneWidget);
    });
  });
}
