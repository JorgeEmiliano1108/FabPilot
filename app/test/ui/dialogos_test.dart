// Auditoría UX 2026-12-09: los diálogos no pueden medir en píxeles absolutos.
// En la pantalla más pequeña (320 dp) con el texto al 200 % y con el teclado abierto,
// cada diálogo real se abre sin desbordar y deja su acción principal a la vista.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../ayudas.dart';

class RepoDialogos extends RepositorioVacio {
  @override
  Future<List<MaquinaPanel>> panel() async => [
        const MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'medio'),
      ];

  @override
  Future<List<IngestaItem>> ingestas() async => [
        const IngestaItem(id: 5, url: 'https://manuales.ejemplo.mx/haas/vf2', marca: 'Haas', modelo: 'VF-2',
            estado: 'pendiente_de_revision', fuente: 'Manual VF-2', markdown: '# Manual p.14'),
      ];

  @override
  Future<IngestaItem> vistaPreviaIngesta(int id) async => (await ingestas()).first;

  @override
  Future<List<TareaExtraidaItem>> tareasDeIngesta(int id) async => [
        for (var i = 1; i <= 30; i++)
          TareaExtraidaItem(tarea: 'Tarea $i del manual', cadaCuanto: '500 horas', pagina: 14),
      ];

  @override
  Future<ConsultaBorrador> consultarBorrador(int id, String pregunta) async => const ConsultaBorrador(
        respuesta: 'Contenido no aprobado: cambiar el aceite cada 500 h',
        citas: ['I-5#s1'],
        estado: 'contenido_no_aprobado',
      );

  @override
  Future<List<ManualItem>> manuales() async => const [
        ManualItem(id: 1, fuente: 'Manual VF-2', marca: 'Haas', modelo: 'VF-2', url: 'https://manuales.ejemplo.mx/vf2',
            aprobado: false, markdown: '# Manual VF-2\n\nCambiar el aceite cada 500 horas.'),
      ];

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async => PaginaDeParos.todo([
        ParoItem(id: 1, maquinaId: 7, inicio: DateTime.utc(2026, 12, 9, 8), tipo: 'no_planificado', causa: 'Atasco en husillo'),
      ]);
}

Future<void> _ir(WidgetTester t, String ruta) async {
  GoRouterAyuda.de(t).go(ruta);
  await t.pumpAndSettle();
}

Future<void> _abrir(WidgetTester t, Finder disparador) async {
  await t.ensureVisible(disparador);
  await t.pumpAndSettle();
  await t.tap(disparador);
  await t.pumpAndSettle();
}

void main() {
  testWidgets('diálogo de tareas: 320 dp y texto al 200 % no desborda y se puede guardar', (t) async {
    await montar(t, Rol.r01, repositorio: RepoDialogos(), tam: const Size(320, 568), escala: 2);
    await _ir(t, '/componentes');
    await _abrir(t, find.byTooltip('Ver tareas detectadas'));

    expect(t.takeException(), isNull);
    expect(find.text('Guardar revisión'), findsOneWidget);
    expect(find.text('Tarea 1 del manual'), findsOneWidget);
  });

  testWidgets('diálogo de tareas: aprovecha el alto disponible en pantalla grande', (t) async {
    await montar(t, Rol.r01, repositorio: RepoDialogos(), tam: const Size(700, 1000));
    await _ir(t, '/componentes');
    await _abrir(t, find.byTooltip('Ver tareas detectadas'));

    final alto = t.getSize(find.byType(AlertDialog)).height;
    expect(alto, greaterThan(320), reason: 'con 30 tareas y sitio de sobra no se limita a 320 dp');
  });

  testWidgets('diálogo de consulta: con el teclado abierto a 360x640 no desborda', (t) async {
    await montar(t, Rol.r01, repositorio: RepoDialogos(), tam: const Size(360, 640));
    t.view.viewInsets = const FakeViewPadding(bottom: 300);
    addTearDown(t.view.reset);
    await t.pumpAndSettle();
    await _ir(t, '/componentes');
    await _abrir(t, find.byTooltip('Consultar borrador'));

    expect(t.takeException(), isNull);
    expect(find.text('Consultar'), findsOneWidget);
  });

  testWidgets('diálogo de manual: 320 dp y texto al 200 % no desborda', (t) async {
    await montar(t, Rol.r01, repositorio: RepoDialogos(), tam: const Size(320, 568), escala: 2);
    await _ir(t, '/componentes');
    await t.scrollUntilVisible(find.byTooltip('Ver manual'), 200, scrollable: find.byType(Scrollable).first);
    await _abrir(t, find.byTooltip('Ver manual'));

    expect(t.takeException(), isNull);
    expect(find.textContaining('Cambiar el aceite'), findsOneWidget);
  });

  testWidgets('confirmación de cierre de paro: 320 dp y texto al 200 % no desborda', (t) async {
    await montar(t, Rol.r04, repositorio: RepoDialogos(), tam: const Size(320, 568), escala: 2);
    await _ir(t, '/paros');
    await _abrir(t, find.text('Cerrar paro').first);

    expect(t.takeException(), isNull);
    expect(find.text('Cancelar'), findsOneWidget);
  });
}
