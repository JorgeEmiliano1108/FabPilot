// RF-09 · DESIGN §P5: sin conexión no se decide ni se paga un Borrador; la pantalla
// lo dice con palabras y las acciones se deshabilitan. Al reconectar se habilitan.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class RepoBorradores extends RepositorioVacio {
  final decisiones = <(int, bool)>[];
  final pagos = <int>[];

  @override
  Future<List<BorradorItem>> borradores() async => const [
        BorradorItem(id: 3, descripcion: 'Rodamiento 6205', cantidad: 2, monto: 2500, estado: 'pendiente'),
        BorradorItem(id: 4, descripcion: 'Rodamiento 6204', cantidad: 1, monto: 900, estado: 'aprobado'),
      ];

  @override
  Future<void> decidirBorrador(int id, {required bool aprobar}) async => decisiones.add((id, aprobar));

  @override
  Future<PagoDePruebaItem> crearPagoDePrueba(int borradorId) async {
    pagos.add(borradorId);
    return const PagoDePruebaItem(id: 1, checkoutUrl: 'https://checkout.test/1', estado: 'pendiente', importeCentavos: 90000);
  }
}

Finder _boton(String clave) => find.byKey(Key(clave));

bool _habilitado(WidgetTester t, String clave) => t.widget<FilledButton>(_boton(clave)).onPressed != null;

void main() {
  testWidgets('sin conexión: aprobar y rechazar se deshabilitan y se explica por qué', (t) async {
    final c = await montar(t, Rol.r01, repositorio: RepoBorradores());
    c.read(conexionProvider.notifier).fijar(false);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();

    expect(find.text('Necesitas conexión para aprobar o rechazar'), findsOneWidget);
    expect(_habilitado(t, 'aprobar'), isFalse);
    expect(_habilitado(t, 'rechazar'), isFalse);

    c.read(conexionProvider.notifier).fijar(true);
    await t.pumpAndSettle();
    expect(find.text('Necesitas conexión para aprobar o rechazar'), findsNothing);
    expect(_habilitado(t, 'aprobar'), isTrue);
    expect(_habilitado(t, 'rechazar'), isTrue);
  });

  testWidgets('sin conexión: pagar un Borrador aprobado también se deshabilita', (t) async {
    final repo = RepoBorradores();
    final c = await montar(t, Rol.r01, repositorio: repo);
    c.read(conexionProvider.notifier).fijar(false);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();

    final pagar = find.widgetWithText(OutlinedButton, 'Pagar en modo de prueba');
    expect(pagar, findsOneWidget);
    expect(t.widget<OutlinedButton>(pagar).onPressed, isNull);

    c.read(conexionProvider.notifier).fijar(true);
    await t.pumpAndSettle();
    expect(t.widget<OutlinedButton>(pagar).onPressed, isNotNull);
    expect(repo.pagos, isEmpty);
  });
}
