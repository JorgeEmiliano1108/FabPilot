// ADR 0066: nadie aprueba una compra sin ver por qué se propone.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../../ayudas.dart';

AlertaItem _alerta(int id) => AlertaItem(
      id: id, maquinaId: 7, maquinaNombre: 'Torno CNC 03', puntaje: 0.82, umbral: 0.7,
      creadaEn: DateTime.utc(2026, 12, 23, 9),
      diagnostico: DiagnosticoItem(id: 1, estado: 'completo', causaProbable: 'Desgaste del husillo', idsCitados: const ['L-20481']),
    );

class _Repo extends RepositorioVacio {
  @override
  Future<AlertaItem> alerta(int id) async => _alerta(id);

  @override
  Future<List<BorradorItem>> borradores() async => [
        BorradorItem.fromJson(const {
          'id': 3, 'maquina': 7, 'alerta': 11, 'descripcion': 'Rodamiento 6205',
          'cantidad': 2, 'monto': '2500.00', 'estado': 'pendiente',
        }),
      ];
}

double _y(WidgetTester t, Finder f) => t.getTopLeft(f).dy;

void main() {
  testWidgets('teléfono: la causa va antes de Aprobar y lleva a la alerta', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/borradores');
    expect(_y(t, find.text('Desgaste del husillo')), lessThan(_y(t, find.text('Aprobar'))));
    expect(find.byType(FilaDeEvidencia), findsNothing, reason: 'en teléfono, la evidencia queda a un toque');
    await t.tap(find.text('Ver alerta'));
    await t.pumpAndSettle();
    expect(find.byType(TarjetaDeAlerta), findsOneWidget);
  });

  testWidgets('tableta: causa y evidencia a la vista junto a la decisión', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), tam: const Size(1280, 800), ruta: '/borradores');
    expect(_y(t, find.byType(FilaDeEvidencia)), lessThan(_y(t, find.text('Aprobar'))));
  });

  testWidgets('la tarjeta de alerta no dice «Completo» ni habla de umbrales', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/alertas/11');
    expect(find.text('Completo'), findsNothing);
    expect(find.text('Riesgo 0.82 · avisa desde 0.70'), findsOneWidget);
  });
}
