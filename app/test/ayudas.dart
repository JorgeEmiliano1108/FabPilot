import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

const pyme = 'Metalmecánica del Bajío S.A. de C.V.';

/// Servicio de autenticación de prueba: no toca la red. Solo la contraseña indicada reautentica (DT-50) y registra los cierres de sesión.
class ServicioFalso implements ServicioDeAutenticacion {
  ServicioFalso({this.contrasenaCorrecta = 'contrasena'});
  final String contrasenaCorrecta;
  int cierres = 0;
  /// Lo fija `montar`: cierra la sesión en el contenedor, como hace el servicio real tras llamar al servidor.
  void Function()? alCerrar;
  @override
  Future<void> iniciar(String correo, String contrasena) async {}
  @override
  Future<bool> reautenticar(String contrasena) async => contrasena == contrasenaCorrecta;
  @override
  Future<void> cerrar() async {
    cierres++;
    alCerrar?.call();
  }
}

/// Monta la app con una sesión ya iniciada del rol dado y un tamaño de pantalla (dp).
Future<ProviderContainer> montar(WidgetTester t, Rol rol, {Size tam = const Size(412, 915), ServicioDeAutenticacion? servicio}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final falso = servicio ?? ServicioFalso();
  // Las pruebas de widgets no abren la base cifrada (necesita el almacén seguro del sistema); eso lo cubre test/datos.
  final c = ProviderContainer(overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    servicioDeAutenticacionProvider.overrideWithValue(falso),
  ]);
  if (falso is ServicioFalso) falso.alCerrar = () => c.read(sesionProvider.notifier).cerrar();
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
