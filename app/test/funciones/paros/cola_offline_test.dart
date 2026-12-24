// RF-13: cola offline visible del Técnico. Base Drift en memoria, servidor y
// enviador falsos: guardar sin red, sincronizar, error de envío, doble paro y cierre local.
import 'package:drift/native.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/datos/local/esquema_drift.dart';
import 'package:mantenimiento_predictivo/datos/local/repositorio_drift.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/cola_offline_providers.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/paro_local.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/puertos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/reloj.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../../ayudas.dart';

class RepoServidor extends RepositorioVacio {
  bool sinRed = true;
  final creados = <String>[];
  String? uuidVisto;

  @override
  Future<List<MaquinaPanel>> panel() async => [
        MaquinaPanel(
          id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2',
          umbral: 0.7, nivelDeRiesgo: 'medio', puntaje: 0.5,
        ),
      ];

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async =>
      const PaginaDeParos(items: [], total: 0);

  @override
  Future<void> crearParo({
    required int maquina,
    required DateTime inicio,
    DateTime? fin,
    required String tipo,
    required String causa,
    String? uuidCliente,
  }) async {
    uuidVisto = uuidCliente;
    if (sinRed) throw const SinConexion();
    creados.add(causa);
  }
}

class EnviadorFalso implements EnviadorDeParos {
  final enviados = <String>[];
  bool revision = false;

  @override
  Future<Map<String, ResultadoDelServidor>> enviar(List<ParoLocal> lote) async {
    enviados.addAll(lote.map((p) => p.uuid));
    return {
      for (final p in lote) p.uuid: revision ? ResultadoDelServidor.aRevision : ResultadoDelServidor.creado,
    };
  }
}

Future<ProviderContainer> montarOffline(
  WidgetTester t, {
  required RepositorioDriftDeParos local,
  required RepoServidor servidor,
  required EnviadorFalso enviador,
  DateTime Function()? reloj,
}) async {
  t.view.physicalSize = const Size(412, 915);
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(retry: (_, _) => null, overrides: [
    repositorioLocalProvider.overrideWith((ref) async => local),
    enviadorDeParosProvider.overrideWithValue(enviador),
    repositorioApiProvider.overrideWithValue(servidor),
    servicioDeAutenticacionProvider.overrideWithValue(ServicioFalso()),
    if (reloj != null) relojProvider.overrideWithValue(reloj),
  ]);
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'Marco Díaz', nombrePyme: pyme);
  await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
  await t.pumpAndSettle();
  GoRouterAyuda.de(t).go('/paros');
  await t.pumpAndSettle();
  return c;
}

/// Captura un paro con la red caída: debe quedar en la cola del teléfono.
Future<void> capturarSinRed(WidgetTester t) async {
  await t.tap(find.text('Registrar paro de línea'));
  await t.pumpAndSettle();
  await t.tap(find.byType(SelectorDeMaquina));
  await t.pumpAndSettle();
  await t.tap(find.text('Torno CNC 03').last);
  await t.pumpAndSettle();
  await t.enterText(find.byType(TextField).last, 'Atasco en husillo');
  await t.tap(find.text('Registrar paro de línea'));
  await t.pumpAndSettle();
}

void main() {
  late BaseLocal bd;
  late RepositorioDriftDeParos local;
  late RepoServidor servidor;
  late EnviadorFalso enviador;

  setUp(() {
    bd = BaseLocal(NativeDatabase.memory());
    local = RepositorioDriftDeParos(bd);
    servidor = RepoServidor();
    enviador = EnviadorFalso();
  });
  tearDown(() => bd.close());

  testWidgets('sin red: guarda en el teléfono, avisa y muestra «Pendiente de envío»', (t) async {
    await montarOffline(t, local: local, servidor: servidor, enviador: enviador);
    await capturarSinRed(t);

    expect(find.text('Sin conexión. Tu paro se guardó en este teléfono y se enviará al reconectar.'), findsOneWidget);
    expect(find.text('Pendientes de envío'), findsOneWidget);
    expect(find.text('Atasco en husillo'), findsOneWidget);
    expect(find.text('Pendiente de envío'), findsOneWidget);
    final guardado = (await local.porEnviar()).single;
    expect(guardado.uuid, isNotEmpty);
    expect(servidor.uuidVisto, guardado.uuid, reason: 'el UUID viaja al servidor y a la cola local: reintentar no duplica');
  });

  testWidgets('si la red falla, el paro local conserva la hora de captura', (t) async {
    // El fallo de red no puede mover el inicio del paro: cuenta el tiempo desde que
    // la persona lo capturó, no desde que el teléfono pudo guardarlo.
    final momento = DateTime(2026, 12, 10, 9, 30);
    await montarOffline(t, local: local, servidor: servidor, enviador: enviador, reloj: () => momento);
    await capturarSinRed(t);

    final guardado = (await local.porEnviar()).single;
    expect(guardado.inicio, momento);
    expect(guardado.capturedAt, momento);
  });

  testWidgets('Enviar ahora sincroniza y retira la cola', (t) async {
    await montarOffline(t, local: local, servidor: servidor, enviador: enviador);
    await capturarSinRed(t);

    await t.tap(find.text('Enviar ahora'));
    await t.pumpAndSettle();

    expect(enviador.enviados, hasLength(1));
    expect(find.text('Pendientes de envío'), findsNothing);
    expect(find.text('Paro enviado.'), findsOneWidget);
    expect(await local.porEnviar(), isEmpty);
  });

  testWidgets('al reconectar, la cola se envía sola', (t) async {
    final c = await montarOffline(t, local: local, servidor: servidor, enviador: enviador);
    await capturarSinRed(t);

    c.read(conexionProvider.notifier).fijar(false);
    await t.pump();
    c.read(conexionProvider.notifier).fijar(true);
    await t.pumpAndSettle();

    expect(enviador.enviados, hasLength(1));
    expect(find.text('Pendientes de envío'), findsNothing);
  });

  testWidgets('al reconectar, la cola se envía aunque se esté en otra pantalla', (t) async {
    final c = await montarOffline(t, local: local, servidor: servidor, enviador: enviador);
    await capturarSinRed(t);
    GoRouterAyuda.de(t).go('/maquinas');
    await t.pumpAndSettle();

    c.read(conexionProvider.notifier).fijar(false);
    await t.pump();
    c.read(conexionProvider.notifier).fijar(true);
    await t.pumpAndSettle();

    expect(enviador.enviados, hasLength(1));
    expect(find.text('Paro enviado.'), findsOneWidget);
    expect(await local.porEnviar(), isEmpty);
  });

  testWidgets('Hoy avisa de los paros que siguen en el teléfono y lleva a Paros', (t) async {
    await montarOffline(t, local: local, servidor: servidor, enviador: enviador);
    await capturarSinRed(t);
    GoRouterAyuda.de(t).go('/hoy');
    await t.pumpAndSettle();

    expect(find.text('Paros por enviar: 1'), findsOneWidget);
    await t.tap(find.text('Ver paros'));
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/paros');
  });

  testWidgets('si el servidor pide revisión: «Error de envío» y el motivo, sin perder el paro', (t) async {
    enviador.revision = true;
    await montarOffline(t, local: local, servidor: servidor, enviador: enviador);
    await capturarSinRed(t);

    await t.tap(find.text('Enviar ahora'));
    await t.pumpAndSettle();

    expect(find.text('Error de envío'), findsOneWidget);
    expect(find.textContaining('El servidor pidió revisión'), findsOneWidget);
    expect(await local.porEnviar(), hasLength(1));
  });

  testWidgets('un paro local abierto bloquea otro paro en la misma máquina', (t) async {
    await montarOffline(t, local: local, servidor: servidor, enviador: enviador);
    await capturarSinRed(t);

    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();
    await t.tap(find.byType(SelectorDeMaquina));
    await t.pumpAndSettle();
    await t.tap(find.text('Torno CNC 03').last);
    await t.pumpAndSettle();

    expect(find.textContaining('Ya hay un paro abierto en Torno CNC 03'), findsWidgets);
  });

  testWidgets('un paro local abierto se puede cerrar desde el teléfono', (t) async {
    await montarOffline(t, local: local, servidor: servidor, enviador: enviador);
    await capturarSinRed(t);

    await t.tap(find.widgetWithText(TextButton, 'Cerrar paro'));
    await t.pumpAndSettle();
    await t.tap(find.widgetWithText(BotonPrincipal, 'Cerrar paro'));
    await t.pumpAndSettle();

    expect(find.widgetWithText(TextButton, 'Cerrar paro'), findsNothing);
    final pendiente = (await local.porEnviar()).single;
    expect(pendiente.abierto, isFalse);
  });
}
