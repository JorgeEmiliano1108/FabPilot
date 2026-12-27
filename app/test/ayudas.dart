import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/reloj.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

const pyme = 'Metalmecánica del Bajío S.A. de C.V.';

/// Repositorio neutro para pruebas que no ejercitan datos: evita que el cascarón (campana)
/// o cualquier pantalla abra la red o el almacén seguro al montar la app.
class RepositorioVacio extends RepositorioApi {
  RepositorioVacio() : super(ClienteApi(
        base: 'https://proxy:8443', tokens: AlmacenEnMemoria(), alVencerSesion: () {}, alCambiarConexion: (_) {},
        cliente: MockClient((_) async => h.Response('{}', 200)),
      ));

  @override Future<List<MaquinaPanel>> panel() async => const [];
  @override Future<List<AlertaItem>> alertas({required int maquinaId}) async => const [];
  @override Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async =>
      const PaginaDeParos(items: [], total: 0);
  @override Future<List<ComponenteItem>> componentes() async => const [];
  @override Future<List<EntradaBitacoraItem>> bitacora({int? maquinaId, String? tipo}) async => const [];
  @override Future<List<Notificacion>> notificaciones() async => const [];
  @override Future<List<ComponenteSalud>> componentesDeLaPlataforma() async => [
        const ComponenteSalud(nombre: 'Núcleo Django', estado: 'operativo', detalle: 'HTTP 200'),
      ];
  @override Future<List<EntradaPlataforma>> bitacoraDeLaPlataforma() async => const [];
  @override Future<List<PymeItem>> pymes() async => const [PymeItem(id: 7, nombre: 'Taller Norte')];
  @override Future<Map<String, dynamic>> trazasDelAsistente() async => {'trazas': const [], 'resumen': {}};
  @override Future<List<EventoDeComponente>> eventosDeLaPlataforma({String? componente}) async => const [];
  @override Future<List<LogDeSistema>> logsDelSistema({String? nivel, String? componente, String? solicitud,
      String? texto, int limite = 50, int offset = 0}) async => const [];
  @override Future<EventoDeComponente> comprobarComponente(String componente) async => EventoDeComponente(
        componente: componente, nivel: 'info', mensaje: 'Sin datos recientes', estado: 'sin_datos');
  @override Future<int> crearPyme({required String nombre}) async => 1;
  @override Future<int> notificacionesSinLeer() async => 0;
  @override Future<ColaDeHoy> hoy() async => ColaDeHoy.vacia;
  @override Future<AlertaItem> alerta(int id) async => throw ErrorDelServidor(404, 'No encontramos esa alerta.');
  @override Future<String> informe(int maquinaId) async => '';
}

/// Servicio de autenticación de prueba: no toca la red. Solo la contraseña indicada reautentica (DT-50) y registra los cierres de sesión.
class ServicioFalso implements ServicioDeAutenticacion {
  ServicioFalso({this.contrasenaCorrecta = 'contrasena'});
  final String contrasenaCorrecta;
  int cierres = 0;
  /// Acceso (P1): lo que se intentó, el error que debe lanzar y, si se fija, una espera que deja la petición «en curso».
  final intentos = <(String, String)>[];
  Object? errorAlIniciar;
  Completer<void>? esperaAlIniciar;
  void Function(String correo)? alIniciar;
  /// Lo fija `montar`: cierra la sesión en el contenedor, como hace el servicio real tras llamar al servidor.
  void Function()? alCerrar;
  @override
  Future<void> iniciar(String correo, String contrasena) async {
    intentos.add((correo, contrasena));
    await esperaAlIniciar?.future;
    final e = errorAlIniciar;
    if (e != null) throw e;
    alIniciar?.call(correo);
  }
  @override
  Future<bool> reautenticar(String contrasena) async => contrasena == contrasenaCorrecta;
  final cambios = <(String, String)>[];
  Object? errorAlCambiar;
  /// Lo fija `montar`, como [alCerrar].
  void Function()? alCambiar;
  @override
  Future<void> cambiarContrasena(String actual, String nueva) async {
    final e = errorAlCambiar;
    if (e != null) throw e;
    cambios.add((actual, nueva));
    alCambiar?.call();
  }
  @override
  Future<void> cerrar() async {
    cierres++;
    alCerrar?.call();
  }
}

/// Monta la app con una sesión ya iniciada del rol dado, un tamaño de pantalla (dp) y una escala de texto.
Future<ProviderContainer> montar(WidgetTester t, Rol rol,
    {Size tam = const Size(412, 915), double escala = 1, ServicioDeAutenticacion? servicio, RepositorioApi? repositorio, String? ruta, bool debeCambiarClave = false}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final falso = servicio ?? ServicioFalso();
  // La base local se abre solo cuando una pantalla la usa (RF-13); en pruebas no hay almacén seguro.
  final c = ProviderContainer(retry: (_, _) => null, overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    repositorioApiProvider.overrideWithValue(repositorio ?? RepositorioVacio()),
    servicioDeAutenticacionProvider.overrideWithValue(falso),
  ]);
  if (falso is ServicioFalso) falso.alCerrar = () => c.read(sesionProvider.notifier).cerrar();
  addTearDown(c.dispose);
  if (falso is ServicioFalso) falso.alCambiar = () => c.read(sesionProvider.notifier).claveCambiada();
  c.read(sesionProvider.notifier)
      .iniciar(rol: rol, nombre: 'Usuario de prueba', nombrePyme: pyme, debeCambiarClave: debeCambiarClave);
  await t.pumpWidget(UncontrolledProviderScope(
    container: c,
    child: MediaQuery.withClampedTextScaling(minScaleFactor: escala, maxScaleFactor: escala, child: const AplicacionMantenimiento()),
  ));
  await t.pumpAndSettle();
  if (ruta != null) {
    GoRouterAyuda.de(t).go(ruta);
    await t.pumpAndSettle();
  }
  return c;
}

/// Acceso al GoRouter montado, para dirigir rutas en las pruebas.
class GoRouterAyuda {
  static GoRouter de(WidgetTester t) => GoRouter.of(t.element(find.byType(Scaffold).first));
}

/// Monta la app SIN sesión, en P1. Al acceder con éxito, el servicio falso abre la sesión con `rolAlEntrar` (como el real tras `/auth/yo/`).
Future<ProviderContainer> montarSinSesion(WidgetTester t,
    {required ServicioFalso servicio, Rol rolAlEntrar = Rol.r04, DateTime? ahora, Size tam = const Size(412, 915), double escala = 1, List<Override> overrides = const []}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    repositorioApiProvider.overrideWithValue(RepositorioVacio()),
    servicioDeAutenticacionProvider.overrideWithValue(servicio),
    if (ahora != null) relojProvider.overrideWithValue(() => ahora),
    ...overrides,
  ]);
  addTearDown(c.dispose);
  servicio.alIniciar = (correo) => c.read(sesionProvider.notifier).iniciar(rol: rolAlEntrar, nombre: 'Laura Ríos', nombrePyme: pyme, correo: correo);
  await t.pumpWidget(UncontrolledProviderScope(
    container: c,
    child: MediaQuery.withClampedTextScaling(minScaleFactor: escala, maxScaleFactor: escala, child: const AplicacionMantenimiento()),
  ));
  await t.pumpAndSettle();
  return c;
}
