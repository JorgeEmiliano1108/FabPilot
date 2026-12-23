// Cola «Hoy» (Dirección A): cola de trabajo del Técnico (R-04), priorización del servidor y carga
// parcial por grupo. Un grupo con error no tumba a los demás.
import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/hoy/datos/hoy_providers.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class RepoHoy extends RepositorioVacio {
  RepoHoy({this.cola = ColaDeHoy.vacia});
  ColaDeHoy cola;
  bool falla = false;

  @override
  Future<ColaDeHoy> hoy() async {
    if (falla) throw SinConexion();
    return cola;
  }
}

const _borrador = ItemDeHoy(
  tipo: 'borrador', id: 3, maquinaId: 7, maquinaNombre: 'Torno CNC 03',
  titulo: 'Rodamiento 6205', detalle: '2 · \$2,500.00 MXN', estado: 'pendiente',
  creado: '2026-12-08T09:00:00Z', monto: 2500, cantidad: 2,
);
const _alerta = ItemDeHoy(
  tipo: 'alerta', id: 11, maquinaId: 7, maquinaNombre: 'Torno CNC 03',
  titulo: 'Torno CNC 03', detalle: 'Desgaste del husillo', estado: 'completo',
  creado: '2026-12-08T08:50:00Z', puntaje: 0.82, umbral: 0.7,
);
const _paro = ItemDeHoy(
  tipo: 'paro', id: 2, maquinaId: 8, maquinaNombre: 'Prensa 02',
  titulo: 'Prensa 02', detalle: 'Atasco en husillo', estado: 'abierto',
  creado: '2026-12-08T07:00:00Z',
);
const _mantenimiento = ItemDeHoy(
  tipo: 'mantenimiento', id: 5, maquinaId: 9, maquinaNombre: '',
  titulo: 'Mantenimiento sugerido para Taladro 01',
  detalle: 'Fecha sugerida: 2026-12-15. Mantenimiento por fecha de compra.',
  estado: 'pendiente', creado: '2026-12-08T04:23:00Z',
);
const _conDatos = ColaDeHoy(
  decision: GrupoDeHoy(items: [_borrador, _alerta]),
  operacion: GrupoDeHoy(items: [_paro]),
  analisis: GrupoDeHoy(items: []),
);

/// La app arranca en Paros; la cola se abre desde la barra.
Future<ProviderContainer> montarEnHoy(WidgetTester t, RepositorioVacio repo, {Size tam = const Size(412, 915)}) async {
  final c = await montar(t, Rol.r04, repositorio: repo, tam: tam);
  GoRouterAyuda.de(t).go('/hoy');
  await t.pumpAndSettle();
  return c;
}

void main() {
  testWidgets('el Técnico abre la Cola «Hoy»', (t) async {
    await montarEnHoy(t, RepoHoy());
    expect(GoRouterAyuda.de(t).state.uri.path, '/hoy');
    expect(find.text('Hoy'), findsWidgets);
  });

  testWidgets('sin pendientes muestra «Todo en orden»', (t) async {
    await montarEnHoy(t, RepoHoy());
    expect(find.text('Todo en orden. Sin alertas ni paros abiertos.'), findsOneWidget);
  });

  testWidgets('pinta los tres grupos que priorizó el servidor', (t) async {
    await montarEnHoy(t, RepoHoy(cola: _conDatos));
    expect(find.text('Requiere tu decisión'), findsOneWidget);
    expect(find.text('En operación'), findsOneWidget);
    expect(find.text('Rodamiento 6205'), findsOneWidget);
    expect(find.text('Desgaste del husillo'), findsOneWidget);
    expect(find.text('Atasco en husillo'), findsOneWidget);
  });

  testWidgets('el mantenimiento por fecha de compra abre el Plan de la máquina', (t) async {
    const cola = ColaDeHoy(
      decision: GrupoDeHoy(items: []),
      operacion: GrupoDeHoy(items: []),
      analisis: GrupoDeHoy(items: []),
      mantenimiento: GrupoDeHoy(items: [_mantenimiento]),
    );
    await montarEnHoy(t, RepoHoy(cola: cola));

    expect(find.text('Mantenimiento por fecha de compra'), findsOneWidget);
    expect(find.text('Mantenimiento sugerido para Taladro 01'), findsOneWidget);

    await t.tap(find.text('Mantenimiento sugerido para Taladro 01'));
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/plan-mantenimiento/9');
  });

  testWidgets('carga parcial: un grupo con error no oculta los otros', (t) async {    const cola = ColaDeHoy(
      decision: GrupoDeHoy(items: [], error: 'No pudimos cargar esta sección.'),
      operacion: GrupoDeHoy(items: [_paro]),
      analisis: GrupoDeHoy(items: []),
    );
    await montarEnHoy(t, RepoHoy(cola: cola));

    expect(find.text('Algunas secciones no se actualizaron.'), findsOneWidget);
    expect(find.text('No pudimos cargar esta sección.'), findsOneWidget);
    expect(find.text('Atasco en husillo'), findsOneWidget);
  });

  testWidgets('un borrador abre Borradores y una alerta abre su Alerta', (t) async {
    await montarEnHoy(t, RepoHoy(cola: _conDatos));

    // El origen se dice con verdad: la alerta la genera una regla por umbral, no el asistente.
    expect(find.text('Generado por el sistema'), findsOneWidget);
    expect(find.text('Sugerencia del asistente · No ejecutada'), findsOneWidget);

    await t.tap(find.text('Rodamiento 6205'));
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/borradores');

    GoRouterAyuda.de(t).go('/hoy');
    await t.pumpAndSettle();
    await t.tap(find.text('Desgaste del husillo'));
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/alertas/11');
  });

  testWidgets('sin conexión tras una lectura: conserva la cola cacheada y dice su antigüedad', (t) async {
    final repo = RepoHoy(cola: _conDatos);
    final c = await montarEnHoy(t, repo);
    expect(find.text('Rodamiento 6205'), findsOneWidget);

    repo.falla = true;
    c.invalidate(hoyProvider);
    await t.pumpAndSettle();

    expect(find.text('Rodamiento 6205'), findsOneWidget);
    expect(find.textContaining('Mostrando datos de hace'), findsOneWidget);
  });
}
