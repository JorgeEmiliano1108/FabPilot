// Observaciones de la QA en teléfono del 2026-12-25 (docs/calidad/qa-telefono-2026-12-25.md).
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/componentes/datos/componentes_providers.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:package_info_plus/package_info_plus.dart';

import '../ayudas.dart';

const _utc = '2026-12-25T22:43:10+00:00';

String _hora(String iso) {
  final d = DateTime.parse(iso).toLocal();
  return '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';
}

class _Repo extends RepositorioVacio {
  int pedidosDeManuales = 0;

  @override
  Future<List<ManualItem>> manuales() async {
    pedidosDeManuales++;
    throw Exception('servicio caído');
  }

  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
      ];

  @override
  Future<String> informe(int maquinaId) async =>
      '# Informe técnico — Torno CNC 03\n\n## Paros\n\n- $_utc → abierto · no_planificado · banda\n';

  @override
  Future<List<EventoDeComponente>> eventosDeLaPlataforma({String? componente}) async =>
      const [EventoDeComponente(componente: 'agentes', nivel: 'info', mensaje: 'sin respuesta', creado: _utc)];

  @override
  Future<int> notificacionesSinLeer() async => 2;
}

void main() {
  testWidgets('«Acerca de» dice la versión instalada', (t) async {
    PackageInfo.setMockInitialValues(
        appName: 'FabPilot', packageName: 'mx.fabpilot', version: '9.8.7', buildNumber: '6', buildSignature: '');
    await montar(t, Rol.r04);
    await t.tap(find.byTooltip('Abrir menú'));
    await t.pumpAndSettle();
    await t.tap(find.text('Acerca de'));
    await t.pumpAndSettle();

    expect(find.textContaining('Versión 9.8.7 (6)'), findsOneWidget);
  });

  testWidgets('el informe se lee con títulos y viñetas, en hora del teléfono', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/maquinas/7/informe');

    expect(find.textContaining('Informe técnico — Torno CNC 03'), findsOneWidget);
    expect(find.textContaining('#'), findsNothing);
    expect(find.textContaining('+00:00'), findsNothing);
    expect(find.textContaining(_hora(_utc)), findsOneWidget);
  });

  testWidgets('los eventos del panel muestran la hora del teléfono', (t) async {
    await montar(t, Rol.r05, repositorio: _Repo());
    await t.ensureVisible(find.text('Eventos'));
    await t.tap(find.text('Eventos'));
    await t.pumpAndSettle();

    expect(find.textContaining('+00:00'), findsNothing);
    expect(find.textContaining(_hora(_utc)), findsOneWidget);
  });

  testWidgets('a 200 % el contador de avisos no tapa la campana', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), tam: const Size(387, 860), escala: 2);

    final contador = t.getRect(find.descendant(of: find.byType(Badge), matching: find.text('2')));
    final campana = t.getRect(find.byIcon(Icons.notifications_outlined));
    expect(contador.contains(campana.center), isFalse);
    expect(contador.height, lessThan(24));
  });

  testWidgets('un fallo al pedir manuales no se reintenta solo', (t) async {
    final repo = _Repo();
    final c = ProviderContainer(overrides: [repositorioApiProvider.overrideWithValue(repo)]);
    c.listen(manualesProvider, (_, _) {});
    await t.pump(const Duration(seconds: 30));
    c.dispose();

    expect(repo.pedidosDeManuales, 1);
  });
}
