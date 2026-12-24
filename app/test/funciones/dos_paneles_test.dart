// ADR 0066, etapa 7: en pantallas anchas, lista y detalle a la vez; en teléfono, como antes.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/alerta/presentacion/detalle_de_alerta.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../ayudas.dart';

const _tableta = Size(1280, 800);

AlertaItem _alerta(int id, String causa) => AlertaItem(
      id: id, maquinaId: 7, maquinaNombre: 'Torno CNC 03', puntaje: 0.82, umbral: 0.7,
      creadaEn: DateTime.utc(2026, 12, 23, 9),
      diagnostico: DiagnosticoItem(id: id, estado: 'completo', causaProbable: causa, idsCitados: const ['L-20481']),
    );

ItemDeHoy _itemDeAlerta(int id, String causa) => ItemDeHoy(
      tipo: 'alerta', id: id, maquinaId: 7, maquinaNombre: 'Torno CNC 03', titulo: 'Torno CNC 03',
      detalle: causa, estado: 'completo', creado: '2026-12-23T09:00:00Z',
    );

class _Repo extends RepositorioVacio {
  final decisiones = <(int, bool)>[];

  @override
  Future<AlertaItem> alerta(int id) async => _alerta(id, id == 11 ? 'Desgaste del husillo' : 'Banda floja');

  @override
  Future<ColaDeHoy> hoy() async => ColaDeHoy(
        decision: GrupoDeHoy(items: [_itemDeAlerta(11, 'Desgaste del husillo'), _itemDeAlerta(12, 'Banda floja')]),
        operacion: const GrupoDeHoy(items: []),
        analisis: const GrupoDeHoy(items: []),
      );

  @override
  Future<List<BorradorItem>> borradores() async => const [
        BorradorItem(id: 3, descripcion: 'Rodamiento 6205', cantidad: 2, monto: 2500, estado: 'pendiente'),
        BorradorItem(id: 4, descripcion: 'Banda A-42', cantidad: 1, monto: 300, estado: 'pendiente'),
      ];

  @override
  Future<void> decidirBorrador(int id, {required bool aprobar}) async => decisiones.add((id, aprobar));
}

String _ruta(WidgetTester t) => GoRouterAyuda.de(t).routerDelegate.currentConfiguration.uri.path;

void main() {
  for (final (tam, alLado) in [(_tableta, true), (const Size(412, 915), false)]) {
    testWidgets('Alerta a ${tam.width.toInt()} dp: la evidencia va ${alLado ? 'al lado' : 'debajo'} de la causa', (t) async {
      await montar(t, Rol.r04, repositorio: _Repo(), tam: tam, ruta: '/alertas/11');
      final causa = t.getTopLeft(find.byType(TarjetaDeAlerta));
      final evidencia = t.getTopLeft(find.byType(FilaDeEvidencia));
      final opinion = t.getTopLeft(find.byType(BotoneraDeFeedback));
      if (alLado) {
        expect(evidencia.dx, greaterThan(t.getTopRight(find.byType(TarjetaDeAlerta)).dx));
      } else {
        expect(evidencia.dy, greaterThan(causa.dy));
        expect(opinion.dy, greaterThan(evidencia.dy), reason: 'causa → evidencia → lo demás (DESIGN §1.1)');
      }
    });
  }

  testWidgets('Hoy en tableta: la alerta se ve al lado y elegir otra no cambia de pantalla', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), tam: _tableta);
    final panel = find.byType(DetalleDeAlerta);
    expect(find.descendant(of: panel, matching: find.text('Desgaste del husillo')), findsOneWidget);
    await t.tap(find.widgetWithText(FilaDeCola, 'Banda floja'));
    await t.pumpAndSettle();
    expect(find.descendant(of: panel, matching: find.text('Banda floja')), findsOneWidget);
    expect(_ruta(t), '/hoy');
  });

  testWidgets('Hoy en tableta: sin botones muertos y con la fila abierta marcada desde el primer dibujo', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), tam: _tableta);
    expect(find.text('Revisar alerta'), findsNothing, reason: 'ya está abierta al lado');
    await t.tap(find.widgetWithText(FilaDeCola, 'Banda floja'));
    await t.pumpAndSettle();
    expect(t.widget<FilaDeCola>(find.widgetWithText(FilaDeCola, 'Banda floja')).elegida, isTrue);
    await t.tap(find.text('Revisar alerta'));
    await t.pumpAndSettle();
    expect(find.descendant(of: find.byType(DetalleDeAlerta), matching: find.text('Desgaste del husillo')), findsOneWidget);
  });

  testWidgets('Borradores en tableta: lista y detalle; decidir deja a la vista el resultado', (t) async {
    final repo = _Repo();
    await montar(t, Rol.r04, repositorio: repo, tam: _tableta, ruta: '/borradores');
    expect(find.byType(TarjetaDePropuesta), findsOneWidget, reason: 'solo el elegido se decide');
    expect(find.byType(FilaDeCola), findsNWidgets(2));
    await t.tap(find.widgetWithText(FilaDeCola, 'Banda A-42'));
    await t.pumpAndSettle();
    await t.tap(find.text('Aprobar'));
    await t.pumpAndSettle();
    await t.tap(find.descendant(of: find.byType(Dialog), matching: find.text('Aprobar orden')));
    await t.pumpAndSettle();
    expect(repo.decisiones, [(4, true)]);
    expect(find.descendant(of: find.byType(TarjetaDePropuesta), matching: find.text('Banda A-42')), findsOneWidget);
  });

  testWidgets('Borradores en teléfono: cada tarjeta se decide donde está', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/borradores');
    expect(find.byType(TarjetaDePropuesta), findsNWidgets(2));
    expect(find.byType(FilaDeCola), findsNothing);
  });
}
