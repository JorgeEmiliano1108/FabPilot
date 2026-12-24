// ADR 0066, etapa 8: de un vistazo, cuál atender. Cuadrícula ordenada: detenidas y luego por riesgo.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../../ayudas.dart';

MaquinaPanel _m(int id, String nombre, String nivel, {String modo = 'predictivo'}) => MaquinaPanel(
      id: id, nombre: nombre, marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: nivel,
      puntaje: modo == 'predictivo' ? 0.5 : null, modo: modo,
    );

ItemDeHoy _item(String tipo, int maquina, String estado) => ItemDeHoy(
      tipo: tipo, id: maquina, maquinaId: maquina, maquinaNombre: '', titulo: 't', detalle: 'd',
      estado: estado, creado: '2026-12-23T09:00:00Z',
    );

class _Repo extends RepositorioVacio {
  @override
  Future<List<MaquinaPanel>> panel() async => [
        _m(1, 'Compresor', 'bajo'), _m(2, 'Torno', 'alto'), _m(3, 'Prensa', 'bajo'), _m(4, 'Taladro', 'bajo', modo: 'basico'),
      ];

  @override
  Future<ColaDeHoy> hoy() async => ColaDeHoy(
        decision: GrupoDeHoy(items: [_item('alerta', 2, 'completo')]),
        operacion: GrupoDeHoy(items: [_item('paro', 3, 'abierto')]),
        analisis: const GrupoDeHoy(items: []),
      );
}

Offset _en(WidgetTester t, String nombre) => t.getTopLeft(find.widgetWithText(TarjetaDeMaquina, nombre));

void main() {
  testWidgets('teléfono: dos columnas, detenida primero, después por riesgo, y dice qué pasa', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/maquinas');
    final orden = [for (final n in ['Prensa', 'Torno', 'Compresor', 'Taladro']) _en(t, n)];
    expect(orden[0].dy, orden[1].dy);
    expect(orden[0].dx, lessThan(orden[1].dx));
    expect(orden[2].dy, greaterThan(orden[0].dy));
    expect(orden[2].dx, lessThan(orden[3].dx));
    expect(find.descendant(of: find.widgetWithText(TarjetaDeMaquina, 'Prensa'), matching: find.text('Detenida')), findsOneWidget);
    expect(find.descendant(of: find.widgetWithText(TarjetaDeMaquina, 'Torno'), matching: find.text('Con alerta')), findsOneWidget);
    expect(find.descendant(of: find.widgetWithText(TarjetaDeMaquina, 'Prensa'), matching: find.byIcon(Icons.pause_circle)), findsOneWidget,
        reason: 'una máquina detenida no puede verse tranquila por tener riesgo bajo');
    expect(find.byType(BarraDeRiesgo), findsNothing, reason: 'el detalle numérico vive en el Hub');
  });

  testWidgets('tableta: caben más columnas', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), tam: const Size(1280, 800), ruta: '/maquinas');
    expect({for (final n in ['Prensa', 'Torno', 'Compresor', 'Taladro']) _en(t, n).dy}.length, 1);
  });
}
