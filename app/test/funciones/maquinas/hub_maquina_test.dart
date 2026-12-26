// Hub de la Máquina (Dirección B): sin callejones sin salida, secciones navegables
// y adaptación compacta/expandida. Con el repositorio falso de `ayudas.dart`.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class RepoHub extends RepositorioVacio {
  RepoHub({this.paroAbierto = true, this.conParos = true});
  final bool paroAbierto, conParos;

  @override
  Future<List<MaquinaPanel>> panel() async => [
    MaquinaPanel(
      id: 7,
      nombre: 'Torno CNC 03',
      marca: 'Haas',
      modelo: 'VF-2',
      umbral: 0.7,
      nivelDeRiesgo: 'alto',
      puntaje: 0.82,
    ),
    MaquinaPanel(
      id: 8,
      nombre: 'Prensa 02',
      marca: 'Schuler',
      modelo: 'P-200',
      umbral: 0.6,
      nivelDeRiesgo: 'medio',
    ),
  ];

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async => PaginaDeParos.todo(conParos
      ? [
          ParoItem(
            id: 2,
            maquinaId: 7,
            inicio: DateTime.utc(2026, 11, 25, 11),
            fin: paroAbierto ? null : DateTime.utc(2026, 11, 25, 12),
            tipo: 'no_planificado',
            causa: 'Atasco en husillo',
          ),
        ]
      : const []);

  @override
  Future<PlanDeMantenimientoItem> planDeMantenimiento(int maquinaId) async =>
      PlanDeMantenimientoItem(
        maquinaId: maquinaId,
        maquina: 'Torno CNC 03',
        fechaCompra: '2026-01-01',
        nivelDeRiesgo: 'alto',
        estadoGeneral: 'proximo',
        tareas: const [
          TareaDePlanItem(
            tarea: 'Cambiar aceite',
            cadaCuanto: '6 meses',
            estado: 'proximo',
            fechaSugerida: '2026-12-20',
            fuente: 'Manual VF-2',
            pagina: 14,
          ),
        ],
      );

  @override
  Future<List<EntradaBitacoraItem>> bitacora({
    int? maquinaId,
    String? tipo,
  }) async => [
    EntradaBitacoraItem(
      id: 1,
      maquinaId: 7,
      maquinaNombre: 'Torno CNC 03',
      tipo: 'nota_tecnica',
      accion: 'Revisión de husillo',
      actorNombre: 'Marco Díaz',
      creado: DateTime.utc(2026, 11, 25, 11),
    ),
  ];
}

void main() {
  testWidgets(
    'sin alertas ni paro abierto: «Todo en orden», no una pantalla vacía',
    (t) async {
      await montar(t, Rol.r04, repositorio: RepoHub(conParos: false));
      GoRouterAyuda.de(t).go('/maquinas/7');
      await t.pumpAndSettle();

      expect(GoRouterAyuda.de(t).state.uri.path, '/maquinas/7');
      expect(find.text('Torno CNC 03'), findsWidgets);
      expect(find.text('Alto'), findsOneWidget);
      expect(find.text('Todo en orden'), findsOneWidget);
      expect(find.text('Sin alertas ni paros abiertos.'), findsOneWidget);
      // Las secciones siguen accesibles desde el resumen compacto.
      expect(find.text('Alertas'), findsOneWidget);
      expect(find.text('Historial de la máquina'), findsOneWidget);
    },
  );

  testWidgets('una alerta existente sí se muestra, con su diagnóstico', (
    t,
  ) async {
    await montar(t, Rol.r04, repositorio: _RepoConAlerta());
    GoRouterAyuda.de(t).go('/maquinas/7');
    await t.pumpAndSettle();

    expect(find.text('Desgaste del rodamiento del husillo'), findsOneWidget);
    expect(find.text('Todo en orden'), findsNothing);
  });

  testWidgets('la ficha pide al servidor solo las alertas de su máquina', (t) async {
    final repo = _RepoConAlerta();
    await montar(t, Rol.r04, repositorio: repo);
    GoRouterAyuda.de(t).go('/maquinas/7');
    await t.pumpAndSettle();

    expect(repo.maquinasPedidas, {7});
  });

  testWidgets('sección Paros por ruta: paro abierto y tipo legible', (t) async {
    await montar(t, Rol.r04, repositorio: RepoHub());
    GoRouterAyuda.de(t).go('/maquinas/7/paros');
    await t.pumpAndSettle();

    expect(find.text('Atasco en husillo'), findsOneWidget);
    expect(find.textContaining('No planificado'), findsOneWidget);
    expect(find.text('Cerrar paro'), findsOneWidget);
  });

  testWidgets('sección Informe por ruta profunda', (t) async {
    await montar(t, Rol.r04, repositorio: _RepoConAlerta());
    GoRouterAyuda.de(t).go('/maquinas/7/informe');
    await t.pumpAndSettle();
    expect(find.text('Informe técnico'), findsWidgets);
    expect(find.textContaining('#'), findsNothing);
  });

  testWidgets('una máquina que no existe no deja al usuario atrapado', (
    t,
  ) async {
    await montar(t, Rol.r04, repositorio: RepoHub());
    GoRouterAyuda.de(t).go('/maquinas/999');
    await t.pumpAndSettle();

    expect(find.text('Esta máquina ya no está en tu PYME.'), findsOneWidget);
    expect(find.text('Volver'), findsOneWidget);
  });

  testWidgets(
    'ancho expandido: las seis secciones están visibles como selector',
    (t) async {
      await montar(
        t,
        Rol.r04,
        repositorio: RepoHub(),
        tam: const Size(900, 800),
      );
      GoRouterAyuda.de(t).go('/maquinas/7');
      await t.pumpAndSettle();

      for (final s in [
        'Resumen',
        'Alertas',
        'Paros',
        'Plan de mantenimiento',
        'Historial de la máquina',
        'Informe técnico',
      ]) {
        expect(find.widgetWithText(ChoiceChip, s), findsOneWidget);
      }
      // Maestro-detalle: la lista de máquinas vive a la izquierda del detalle.
      expect(find.byType(ListTile), findsWidgets);
      await t.tap(find.text('Prensa 02'));
      await t.pumpAndSettle();
      expect(GoRouterAyuda.de(t).state.uri.path, '/maquinas/8');
      await t.tap(find.widgetWithText(ChoiceChip, 'Paros'));
      await t.pumpAndSettle();
      expect(GoRouterAyuda.de(t).state.uri.path, '/maquinas/8/paros');
    },
  );
}

class _RepoConAlerta extends RepoHub {
  final maquinasPedidas = <int>{};

  @override
  Future<List<AlertaItem>> alertas({required int maquinaId}) async {
    maquinasPedidas.add(maquinaId);
    return [
      AlertaItem(
        id: 11,
        maquinaId: 7,
        maquinaNombre: 'Torno CNC 03',
        puntaje: 0.82,
        umbral: 0.7,
        creadaEn: DateTime.utc(2026, 11, 25, 13, 50),
        diagnostico: const DiagnosticoItem(
          id: 1,
          estado: 'completo',
          causaProbable: 'Desgaste del rodamiento del husillo',
        ),
      ),
    ];
  }

  @override
  Future<String> informe(int maquinaId) async => '# Informe técnico';
}
