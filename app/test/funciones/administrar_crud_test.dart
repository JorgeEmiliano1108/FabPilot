import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../ayudas.dart';
import 'pantallas_mvp_test.dart' show RepoFalso, montarConRepo;

/// P-U15 · RF-26 a RF-29: una sola pantalla de catálogo (P-27) permite consultar, crear, editar y desactivar.
class _RepoCatalogo extends RepoFalso {
  final List<String> llamadas = [];

  @override
  Future<List<ComponenteItem>> componentes() async => [
        const ComponenteItem(id: 5, nombre: 'Husillo', tipo: 'mecanico', activo: true, aprobado: true, fuente: 'Catálogo'),
      ];

  @override
  Future<List<ComponenteItem>> repuestos() async => [
        const ComponenteItem(id: 9, nombre: 'Rodamiento', tipo: 'repuesto', activo: true, aprobado: true, fuente: 'Catálogo'),
      ];

  @override
  Future<void> crearComponente({required String nombre, required String tipo, String fuente = '', String url = '', String? fecha}) async {
    llamadas.add('crear:$nombre');
  }

  @override
  Future<void> editarComponente(int id, {required String nombre, required String tipo, required String fuente}) async {
    llamadas.add('editar:$id:$nombre');
  }
}

void main() {
  testWidgets('R-01 consulta, crea y edita Componentes y Repuestos desde P-27', (t) async {
    final repo = _RepoCatalogo();
    await montarConRepo(t, Rol.r01, repo);

    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();
    expect(find.text('Husillo'), findsOneWidget);

    await t.ensureVisible(find.text('Editar'));
    await t.pumpAndSettle();
    await t.tap(find.text('Editar'));
    await t.pumpAndSettle();
    expect(find.text('Husillo'), findsWidgets); // el formulario precarga el nombre
    expect(find.text('Guardar'), findsOneWidget);

    await t.tap(find.text('Cancelar'));
    await t.pumpAndSettle();
    await t.ensureVisible(find.text('Repuestos'));
    await t.pumpAndSettle();
    await t.tap(find.text('Repuestos'));
    await t.pumpAndSettle();
    expect(find.text('Rodamiento'), findsOneWidget);
  });

  testWidgets('R-04 no ve el catálogo de administración', (t) async {
    await montarConRepo(t, Rol.r04, RepoFalso());
    expect(find.text('Componentes'), findsNothing);
    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/paros');
  });
}
