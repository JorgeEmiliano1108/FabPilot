// ADR 0069: qué revisar primero, cuánto cuesta el paro y qué dato falta.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../ayudas.dart';

class _Repo extends RepositorioVacio {
  final ediciones = <(int, String?, double?)>[];

  @override
  Future<List<EstimacionItem>> mantenimiento() async => const [
        EstimacionItem(id: 9, nombre: 'Prensa', fecha: '2026-05-02', base: 'fallas', estado: 'vencido',
            fechaCompra: '2025-01-10', costoHoraParo: 500, horasEstimadas: 3, costoEstimado: 1500),
        EstimacionItem(id: 7, nombre: 'Torno', base: 'intervalo_por_defecto', estado: 'sin_fecha_de_compra',
            faltan: ['fecha_compra', 'costo_hora', 'paros']),
      ];

  @override
  Future<void> corregirMaquina(int id, {String? fechaCompra, double? costoHoraParo}) async =>
      ediciones.add((id, fechaCompra, costoHoraParo));

  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno', marca: '', modelo: '', umbral: 0.7, nivelDeRiesgo: 'sin_dato'),
        MaquinaPanel(id: 9, nombre: 'Prensa', marca: '', modelo: '', umbral: 0.7, nivelDeRiesgo: 'sin_dato'),
      ];
}

void main() {
  testWidgets('la barra del Técnico lleva a Mantenimiento y ya no a Borradores', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo());
    expect(find.text('Borradores'), findsNothing);
    await t.tap(find.text('Revisiones'));
    await t.pumpAndSettle();
    expect(find.text('Prensa'), findsOneWidget);
    expect(find.textContaining('\$1500.00 MXN'), findsOneWidget);
    expect(find.textContaining('entre sus fallas'), findsOneWidget);
    expect(find.textContaining('Anota la fecha de compra'), findsOneWidget);
  });

  testWidgets('anotar la fecha de compra y el costo por hora los envía al servidor', (t) async {
    final repo = _Repo();
    await montar(t, Rol.r04, repositorio: repo, ruta: '/mantenimiento');
    await t.tap(find.text('Anotar datos').last);
    await t.pumpAndSettle();
    await t.enterText(find.byType(TextField).at(0), '2026-01-15');
    await t.enterText(find.byType(TextField).at(1), '350,5');
    await t.tap(find.text('Guardar'));
    await t.pumpAndSettle();
    expect(repo.ediciones, [(7, '2026-01-15', 350.5)]);
  });

  testWidgets('un costo que no es un número no se envía', (t) async {
    final repo = _Repo();
    await montar(t, Rol.r04, repositorio: repo, ruta: '/mantenimiento');
    await t.tap(find.text('Anotar datos').first);
    await t.pumpAndSettle();
    await t.enterText(find.byType(TextField).at(1), '-4');
    await t.tap(find.text('Guardar'));
    await t.pumpAndSettle();
    expect(find.textContaining('sin signos'), findsOneWidget);
    expect(repo.ediciones, isEmpty);
  });

  testWidgets('registrar la revisión abre un paro planificado de esa máquina', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/mantenimiento');
    await t.tap(find.text('Registrar revisión').first);
    await t.pumpAndSettle();
    expect(find.text('Prensa'), findsOneWidget);
    expect(find.text('Elige una máquina'), findsNothing);
    expect(t.widget<SegmentedButton<String>>(find.byType(SegmentedButton<String>)).selected, {'planificado'});
  });
}
