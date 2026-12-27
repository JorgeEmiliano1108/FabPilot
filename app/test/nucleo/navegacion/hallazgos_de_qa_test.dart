// Fallos vistos en el teléfono el 26-dic-2026 (DT-150 a DT-152).
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class _BitacoraQueCrece extends RepositorioVacio {
  int consultas = 0;
  @override
  Future<List<EntradaBitacoraItem>> bitacora({int? maquinaId, String? tipo}) async {
    consultas++;
    return const [];
  }
}

void main() {
  testWidgets('volver a la Bitácora la pide de nuevo: lo escrito desde entonces aparece', (t) async {
    final repositorio = _BitacoraQueCrece();
    await montar(t, Rol.r04, repositorio: repositorio, ruta: '/bitacora');
    GoRouterAyuda.de(t).go('/paros');
    await t.pumpAndSettle();
    GoRouterAyuda.de(t).go('/bitacora');
    await t.pumpAndSettle();
    expect(repositorio.consultas, 2);
  });

  testWidgets('en la pantalla inicial, con el cajón abierto, Android entrega el atrás a la app', (t) async {
    // Con `false`, el sistema cierra la app sin preguntar a Flutter; `handlePopRoute` no lo detecta.
    bool? laAppAtiendeAtras;
    t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (llamada) async {
      if (llamada.method == 'SystemNavigator.setFrameworkHandlesBack') laAppAtiendeAtras = llamada.arguments as bool;
      return null;
    });
    addTearDown(() => t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, null));
    t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await montar(t, Rol.r04);

    await t.tap(find.byTooltip('Abrir menú'));
    await t.pumpAndSettle();
    expect(laAppAtiendeAtras, isTrue);

    await t.binding.handlePopRoute();
    await t.pumpAndSettle();
    expect(find.byType(Drawer), findsNothing);
    expect(laAppAtiendeAtras, isFalse, reason: 'sin cajón, atrás en la pantalla inicial vuelve a cerrar la app (ADR 0066)');
  });

  testWidgets('el aviso sin conexión no promete datos guardados que no hay', (t) async {
    final c = await montar(t, Rol.r04, ruta: '/paros');
    c.read(conexionProvider.notifier).fijar(false);
    await t.pumpAndSettle();
    expect(find.textContaining('Sin conexión'), findsOneWidget);
    expect(find.textContaining('Ves los datos guardados'), findsNothing);
  });
}
