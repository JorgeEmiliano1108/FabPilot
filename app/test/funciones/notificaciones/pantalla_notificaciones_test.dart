// RF-12: la campana muestra la cantidad real y P7 lista, explica estados y marca como leída.
// Todas las respuestas vienen de un repositorio falso: nunca se abre red.
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/navegacion/cascaron.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

import '../../ayudas.dart';

class RepoNotificacionesFalso extends RepositorioApi {
  RepoNotificacionesFalso({List<Notificacion> notificaciones = const [], this.cantidad = 0, this.errorListado})
      : _notificaciones = List<Notificacion>.from(notificaciones),
        super(_api());

  static ClienteApi _api() => ClienteApi(
        base: 'https://proxy:8443', tokens: AlmacenEnMemoria(), alVencerSesion: () {}, alCambiarConexion: (_) {},
        cliente: MockClient((_) async => h.Response('{}', 200)),
      );

  List<Notificacion> _notificaciones;
  int cantidad;
  Object? errorListado;
  final leidas = <int>[];
  int todasMarcadas = 0;

  @override
  Future<List<Notificacion>> notificaciones() async {
    final e = errorListado;
    if (e != null) throw e;
    return List.unmodifiable(_notificaciones);
  }

  @override
  Future<int> notificacionesSinLeer() async => cantidad;

  @override
  Future<AlertaItem> alerta(int id) async => AlertaItem(
        id: id,
        maquinaId: 7,
        puntaje: 0.82,
        umbral: 0.7,
        creadaEn: DateTime.utc(2026, 11, 25, 10),
        diagnostico: const DiagnosticoItem(id: 1, estado: 'completo', causaProbable: 'Desgaste del husillo'),
      );

  @override
  Future<Notificacion> marcarNotificacionLeida(int id) async {
    leidas.add(id);
    _notificaciones = [
      for (final n in _notificaciones)
        n.id == id
            ? Notificacion(id: n.id, tipo: n.tipo, titulo: n.titulo, cuerpo: n.cuerpo, leida: true, creado: n.creado)
            : n,
    ];
    cantidad = _notificaciones.where((n) => !n.leida).length;
    return _notificaciones.firstWhere((n) => n.id == id);
  }

  @override
  Future<int> marcarTodasNotificacionesLeidas() async {
    todasMarcadas++;
    final pendientes = _notificaciones.where((n) => !n.leida).length;
    _notificaciones = [
      for (final n in _notificaciones)
        n.leida ? n : Notificacion(id: n.id, tipo: n.tipo, titulo: n.titulo, cuerpo: n.cuerpo,
            leida: true, creado: n.creado, contexto: n.contexto),
    ];
    cantidad = 0;
    return pendientes;
  }
}

Notificacion notificacion({int id = 1, bool leida = false, Map<String, dynamic> contexto = const {}}) => Notificacion(
      id: id,
      tipo: 'alerta',
      titulo: 'Riesgo alto detectado',
      cuerpo: 'Revisa el husillo del Torno CNC 03.',
      leida: leida,
      creado: DateTime.utc(2026, 11, 25, 10),
      contexto: contexto,
    );

Future<ProviderContainer> montarConNotificaciones(WidgetTester t, RepoNotificacionesFalso repo,
    {bool asistente = false}) async {
  t.view.physicalSize = const Size(412, 915);
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(retry: (_, _) => null, overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    repositorioApiProvider.overrideWithValue(repo),
    servicioDeAutenticacionProvider.overrideWithValue(ServicioFalso()),
  ]);
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier)
      .iniciar(rol: Rol.r04, nombre: 'Prueba', nombrePyme: pyme, asistenteHabilitado: asistente);
  await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
  await t.pumpAndSettle();
  return c;
}

Future<void> irANotificaciones(WidgetTester t) async {
  GoRouterAyuda.de(t).go('/notificaciones');
  await t.pumpAndSettle();
}

void main() {
  testWidgets('sin notificaciones: estado vacío con mensaje, sin acciones de lectura', (t) async {
    await montarConNotificaciones(t, RepoNotificacionesFalso());
    await irANotificaciones(t);
    expect(find.text('No tienes notificaciones.'), findsOneWidget);
    expect(find.text('Marcar como leída'), findsNothing);
  });

  testWidgets('con notificaciones: muestra tipo, título, cuerpo y fecha', (t) async {
    await montarConNotificaciones(t, RepoNotificacionesFalso(notificaciones: [notificacion()], cantidad: 1));
    await irANotificaciones(t);
    expect(find.text('Alerta'), findsOneWidget);
    expect(find.text('Riesgo alto detectado'), findsOneWidget);
    expect(find.text('Revisa el husillo del Torno CNC 03.'), findsOneWidget);
    expect(find.textContaining('25 nov 2026'), findsOneWidget);
    expect(find.text('Marcar como leída'), findsOneWidget);
  });

  testWidgets('si el servidor falla: mensaje humano y reintento', (t) async {
    await montarConNotificaciones(t, RepoNotificacionesFalso(errorListado: ErrorDelServidor(500, 'No pudimos cargar tus notificaciones.')));
    await irANotificaciones(t);
    expect(find.text('No pudimos cargar tus notificaciones.'), findsOneWidget);
    expect(find.text('Reintentar'), findsOneWidget);
  });

  testWidgets('la campana muestra la cantidad real que trae el servidor', (t) async {
    final c = await montarConNotificaciones(t, RepoNotificacionesFalso(cantidad: 2));
    expect(c.read(notificacionesSinLeerProvider), 2);
    expect(find.byTooltip('Notificaciones, 2 sin leer'), findsOneWidget);
    expect(find.text('2'), findsOneWidget);
  });

  testWidgets('marcar como leída actualiza la lista y el badge al volver', (t) async {
    final repo = RepoNotificacionesFalso(notificaciones: [notificacion(id: 1), notificacion(id: 2)], cantidad: 2);
    final c = await montarConNotificaciones(t, repo);
    await irANotificaciones(t);
    await t.tap(find.text('Marcar como leída').first);
    await t.pumpAndSettle();
    expect(repo.leidas, [1]);
    expect(c.read(notificacionesSinLeerProvider), 1);
    GoRouterAyuda.de(t).go('/maquinas');
    await t.pumpAndSettle();
    expect(find.byTooltip('Notificaciones, 1 sin leer'), findsOneWidget);
  });

  testWidgets('marcar todas actualiza la bandeja y el badge', (t) async {
    final repo = RepoNotificacionesFalso(notificaciones: [notificacion(id: 1), notificacion(id: 2)], cantidad: 2);
    final c = await montarConNotificaciones(t, repo);
    await irANotificaciones(t);

    await t.tap(find.text('Marcar todo como leído'));
    await t.pumpAndSettle();

    expect(repo.todasMarcadas, 1);
    expect(c.read(notificacionesSinLeerProvider), 0);
    expect(find.text('Marcar todo como leído'), findsNothing);
    expect(find.text('Marcar como leída'), findsNothing);
  });

  testWidgets('una notificación de alerta abre la Alerta de su máquina', (t) async {
    final repo = RepoNotificacionesFalso(notificaciones: [
      notificacion(contexto: const {'tipo': 'alerta', 'maquina_id': 7, 'alerta_id': 42}),
    ], cantidad: 1);
    await montarConNotificaciones(t, repo);
    await irANotificaciones(t);

    await t.tap(find.text('Ver alerta'));
    await t.pumpAndSettle();

    expect(GoRouterAyuda.de(t).state.uri.path, '/alertas/42');
  });

  testWidgets('al entrar a notificaciones se refresca la cantidad', (t) async {
    final repo = RepoNotificacionesFalso();
    final c = await montarConNotificaciones(t, repo);
    repo.cantidad = 3;
    await irANotificaciones(t);
    expect(c.read(notificacionesSinLeerProvider), 3);
  });

  for (final habilitado in [true, false]) {
    testWidgets('«Preguntar al Asistente» ${habilitado ? 'se ofrece' : 'no se ofrece'} según el perfil', (t) async {
      final repo = RepoNotificacionesFalso(notificaciones: [
        notificacion(contexto: const {'tipo': 'alerta', 'maquina_id': 7, 'alerta_id': 42}),
      ], cantidad: 1);
      await montarConNotificaciones(t, repo, asistente: habilitado);
      await irANotificaciones(t);

      expect(find.textContaining('Preguntar al'), habilitado ? findsOneWidget : findsNothing);
    });
  }
}
