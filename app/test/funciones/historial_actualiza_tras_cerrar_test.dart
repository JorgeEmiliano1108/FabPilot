import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../ayudas.dart';
import 'pantallas_mvp_test.dart' show RepoFalso, montarConRepo;

/// RF-05 / RF-21: cerrar un Paro desde P3 debe verse reflejado en el Historial sin recargar.
class _RepoQueCambia extends RepoFalso {
  final List<ParoItem> _paros = [
    ParoItem(id: 2, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 11), fin: null,
        tipo: 'no_planificado', causa: 'Atasco en husillo'),
  ];
  int lecturas = 0;

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async {
    lecturas++;
    return PaginaDeParos.todo(List.unmodifiable(_paros));
  }

  @override
  Future<ParoItem> cerrarParo(int id, DateTime fin) async {
    final cerrado = ParoItem(id: id, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 11), fin: fin,
        tipo: 'no_planificado', causa: 'Atasco en husillo');
    _paros[0] = cerrado;
    parosCerrados.add(id);
    return cerrado;
  }
}

void main() {
  testWidgets('el Historial muestra el Paro cerrado sin recargar manualmente', (t) async {
    final repo = _RepoQueCambia();
    await montarConRepo(t, Rol.r04, repo);
    GoRouterAyuda.de(t).go('/paros');
    await t.pumpAndSettle();

    await t.tap(find.text('Cerrar paro'));
    await t.pumpAndSettle();
    await t.tap(find.text('Cerrar paro').last);
    await t.pumpAndSettle();
    GoRouterAyuda.de(t).go('/historial');
    await t.pumpAndSettle();

    expect(repo.parosCerrados, [2]);
    expect(repo.lecturas, greaterThanOrEqualTo(2), reason: 'el Historial debe releer tras el cierre');
    expect(find.text('Abierto'), findsNothing);
    expect(find.text('Cerrado'), findsWidgets);
    expect(find.text('Torno CNC 03'), findsOneWidget, reason: 'cada paro del historial dice de qué Máquina es');
  });

  testWidgets('P3 quita el Paro cerrado sin salir de la pantalla', (t) async {
    final repo = _RepoQueCambia();
    await montarConRepo(t, Rol.r04, repo);
    GoRouterAyuda.de(t).go('/paros');
    await t.pumpAndSettle();

    await t.tap(find.text('Cerrar paro'));
    await t.pumpAndSettle();
    await t.tap(find.text('Cerrar paro').last);
    await t.pumpAndSettle();

    expect(find.text('Cerrar paro'), findsNothing);
    expect(find.textContaining('No pudimos'), findsNothing);
  });
}
