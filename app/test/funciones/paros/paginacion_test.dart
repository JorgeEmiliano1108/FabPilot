// Paros pagina en el servidor (100 por página, DT-64): la pantalla no puede mostrar
// la primera página como si fuera todo el historial. Esta prueba fija el comportamiento
// que se ve: cuántos hay, cargar más sin duplicar y un error que no borra lo ya leído.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

/// Servidor falso que pagina de verdad: [total] paros repartidos de 100 en 100.
class RepoPaginado extends RepositorioVacio {
  RepoPaginado({this.total = 250});
  final int total;

  /// Offset que falla (nulo: ninguno). Sirve para probar que un error no borra lo cargado.
  int? fallaEnOffset;
  final pedidos = <int>[];

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async {
    pedidos.add(offset);
    if (offset == fallaEnOffset) throw ErrorDelServidor(500, 'No pudimos cargar la información.');
    final desde = offset.clamp(0, total);
    final hasta = (offset + limite).clamp(0, total);
    return PaginaDeParos(
      items: [
        for (var i = desde; i < hasta; i++)
          ParoItem(
            id: i + 1,
            maquinaId: 7,
            inicio: DateTime.utc(2026, 12, 9).subtract(Duration(minutes: i)),
            fin: DateTime.utc(2026, 12, 9),
            tipo: 'no_planificado',
            causa: 'Causa ${i + 1}',
          ),
      ],
      total: total,
      offset: offset,
      limite: limite,
    );
  }
}

Future<void> _hastaElPie(WidgetTester t) =>
    t.scrollUntilVisible(find.textContaining('Mostrando'), 300, scrollable: find.byType(Scrollable).first);

void main() {
  testWidgets('la primera página dice cuántos se ven del total y ofrece cargar más', (t) async {
    final repo = RepoPaginado();
    await montar(t, Rol.r04, ruta: '/paros', repositorio: repo);

    expect(repo.pedidos, [0], reason: 'pide una página, no la tabla entera');
    expect(find.text('Causa 1'), findsOneWidget);
    await _hastaElPie(t);
    expect(find.text('Mostrando 100 de 250'), findsOneWidget);
    expect(find.text('Cargar más'), findsOneWidget);
    // La página 2 no se pinta hasta pedirla.
    await t.scrollUntilVisible(find.text('Causa 1'), -300, scrollable: find.byType(Scrollable).first);
    expect(find.text('Causa 101'), findsNothing);
  });

  testWidgets('cargar más acumula sin duplicar hasta el total y entonces desaparece', (t) async {
    final repo = RepoPaginado();
    await montar(t, Rol.r04, ruta: '/paros', repositorio: repo);

    await _hastaElPie(t);
    await t.tap(find.text('Cargar más'));
    await t.pumpAndSettle();
    await _hastaElPie(t);
    expect(find.text('Mostrando 200 de 250'), findsOneWidget);

    await t.tap(find.text('Cargar más'));
    await t.pumpAndSettle();
    await _hastaElPie(t);
    expect(find.text('Mostrando 250 de 250'), findsOneWidget);
    expect(find.text('Cargar más'), findsNothing);
    expect(repo.pedidos, [0, 100, 200]);
  });

  testWidgets('si falla la página 2 se conserva la 1 y se puede reintentar', (t) async {
    final repo = RepoPaginado()..fallaEnOffset = 100;
    await montar(t, Rol.r04, ruta: '/paros', repositorio: repo);

    await _hastaElPie(t);
    await t.tap(find.text('Cargar más'));
    await t.pumpAndSettle();
    expect(find.text('No pudimos cargar la información.'), findsOneWidget);
    await t.scrollUntilVisible(find.text('Causa 1'), -300, scrollable: find.byType(Scrollable).first);
    expect(find.text('Causa 1'), findsOneWidget, reason: 'un error al ampliar no borra la página 1');
    await _hastaElPie(t);
    expect(find.text('Mostrando 100 de 250'), findsOneWidget);

    repo.fallaEnOffset = null;
    await t.tap(find.text('Reintentar'));
    await t.pumpAndSettle();
    await _hastaElPie(t);
    expect(find.text('Mostrando 200 de 250'), findsOneWidget);
    expect(repo.pedidos, [0, 100, 100]);
  });
}
