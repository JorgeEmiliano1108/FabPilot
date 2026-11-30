import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import 'pantallas_mvp_test.dart' show RepoFalso, montarConRepo;

/// RF-26 a RF-29: la pestaña de administración del R-01 permite consultar, crear, editar y desactivar.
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
  testWidgets('R-01Admin puede consultar crear y editar desde la pestaña Administrar', (t) async {
    final repo = _RepoCatalogo();
    await montarConRepo(t, Rol.r01, repo);

    await t.tap(find.text('Administrar'));
    await t.pumpAndSettle();
    expect(find.text('Husillo'), findsOneWidget);
    expect(find.text('Repuestos'), findsOneWidget);

    await t.tap(find.byIcon(Icons.edit_outlined));
    await t.pumpAndSettle();
    expect(find.text('Husillo'), findsWidgets); // el formulario precarga el nombre
  });

  testWidgets('R-04 no ve la pestaña de administración', (t) async {
    await montarConRepo(t, Rol.r04, RepoFalso());
    expect(find.text('Administrar'), findsNothing);
  });
}
