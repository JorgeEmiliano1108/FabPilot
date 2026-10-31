import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

const pyme = 'Metalmecánica del Bajío S.A. de C.V.';

/// Monta la app con una sesión ya iniciada del rol dado y un tamaño de pantalla (dp).
Future<ProviderContainer> montar(WidgetTester t, Rol rol, {Size tam = const Size(412, 915)}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  // Las pruebas de widgets no abren la base cifrada (necesita el almacén seguro del sistema); eso lo cubre test/datos.
  final c = ProviderContainer(overrides: [repositorioLocalProvider.overrideWith((ref) async => null)]);
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier).iniciar(rol: rol, nombre: 'Usuario de prueba', nombrePyme: pyme);
  await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
  await t.pumpAndSettle();
  return c;
}

/// Acceso al GoRouter montado, para dirigir rutas en las pruebas.
class GoRouterAyuda {
  static GoRouter de(WidgetTester t) => GoRouter.of(t.element(find.byType(Scaffold).first));
}
