import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

import '../ayudas.dart';

const _maquinas = [
  MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
  MaquinaPanel(id: 9, nombre: 'Prensa 200T', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'bajo'),
];

/// Repositorio de prueba con respuestas configurables: las pruebas verifican lo que la
/// persona ve y hace, no los detalles internos del repositorio (skills-main/tdd).
class RepoUsabilidad extends RepositorioApi {
  RepoUsabilidad({
    List<MaquinaPanel> maquinas = _maquinas,
    List<ComponenteItem> componentes = const [
      ComponenteItem(id: 5, nombre: 'Husillo', tipo: 'mecanico', activo: true, aprobado: true, fuente: 'Catálogo semilla'),
    ],
    List<AlertaItem> alertas = const [],
    List<ParoItem> paros = const [],
    List<EntradaBitacoraItem> entradas = const [],
    String informeTexto = '# Informe técnico\n\nDatos sintéticos.',
    this.fallaPanel = false,
    this.fallaDesactivar = false,
  })  : _maquinasRespuesta = maquinas,
        _componentesRespuesta = componentes,
        _alertasRespuesta = alertas,
        _parosRespuesta = paros,
        _entradasRespuesta = entradas,
        _informeRespuesta = informeTexto,
        super(_api());

  static ClienteApi _api() => ClienteApi(
        base: 'https://proxy:8443', tokens: AlmacenEnMemoria(), alVencerSesion: () {}, alCambiarConexion: (_) {},
        cliente: MockClient((_) async => h.Response('{}', 200)),
      );

  final List<MaquinaPanel> _maquinasRespuesta;
  final List<ComponenteItem> _componentesRespuesta;
  final List<AlertaItem> _alertasRespuesta;
  final List<ParoItem> _parosRespuesta;
  final List<EntradaBitacoraItem> _entradasRespuesta;
  final String _informeRespuesta;
  final bool fallaPanel;
  final bool fallaDesactivar;

  final creados = <(String, String, String)>[];
  final desactivados = <int>[];
  final escrituras = <(int, String)>[];
  final lecturas = <(int?, String?)>[];
  final maquinasPedidas = <int?>[];

  @override
  Future<List<MaquinaPanel>> panel() async {
    if (fallaPanel) throw ErrorDelServidor(500, 'No pudimos cargar la información.');
    return _maquinasRespuesta;
  }

  @override
  Future<List<AlertaItem>> alertas() async => _alertasRespuesta;

  @override
  Future<AlertaItem> alerta(int id) async =>
      _alertasRespuesta.firstWhere((a) => a.id == id, orElse: () => throw ErrorDelServidor(404, 'No encontramos esa alerta.'));

  @override
  Future<List<ComponenteItem>> componentes() async => _componentesRespuesta;

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async {
    maquinasPedidas.add(maquinaId);
    return PaginaDeParos.todo(_parosRespuesta.where((p) => maquinaId == null || p.maquinaId == maquinaId).toList());
  }

  @override
  Future<List<EntradaBitacoraItem>> bitacora({int? maquinaId, String? tipo}) async {
    lecturas.add((maquinaId, tipo));
    return _entradasRespuesta
        .where((e) => maquinaId == null || e.maquinaId == maquinaId)
        .where((e) => tipo == null || e.tipo == tipo)
        .toList();
  }

  @override
  Future<String> informe(int maquinaId) async => _informeRespuesta;

  @override
  Future<void> crearComponente({required String nombre, required String tipo, String fuente = '', String url = '', String? fecha}) async =>
      creados.add((nombre, tipo, fuente));

  @override
  Future<void> desactivarComponente(int id) async {
    if (fallaDesactivar) throw ErrorDelServidor(500, 'No pudimos desactivar el componente.');
    desactivados.add(id);
  }

  @override
  Future<void> escribirBitacora({required int maquina, required String accion}) async => escrituras.add((maquina, accion));
}

Future<ProviderContainer> montar(WidgetTester t, Rol rol, RepoUsabilidad repo, {Size tam = const Size(412, 915), double escala = 1}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(retry: (_, _) => null, overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    repositorioApiProvider.overrideWithValue(repo),
    servicioDeAutenticacionProvider.overrideWithValue(ServicioFalso()),
  ]);
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier).iniciar(rol: rol, nombre: 'Prueba', nombrePyme: pyme);
  await t.pumpWidget(UncontrolledProviderScope(
    container: c,
    child: MediaQuery.withClampedTextScaling(minScaleFactor: escala, maxScaleFactor: escala, child: const AplicacionMantenimiento()),
  ));
  await t.pumpAndSettle();
  return c;
}

Future<void> ir(WidgetTester t, String ruta) async {
  GoRouterAyuda.de(t).go(ruta);
  await t.pumpAndSettle();
}

Future<void> elegirMaquina(WidgetTester t, String nombre) async {
  await t.tap(find.text('Elige una máquina'));
  await t.pumpAndSettle();
  await t.tap(find.text(nombre).last);
  await t.pumpAndSettle();
}

void main() {
  group('Usabilidad básica · estados de pantalla', () {
    testWidgets('sin máquinas muestra un mensaje y una acción, no una lista vacía muda', (t) async {
      await montar(t, Rol.r01, RepoUsabilidad(maquinas: const []));
      await ir(t, '/maquinas');
      expect(find.text('No hay máquinas registradas en tu PYME.'), findsOneWidget);
      expect(find.text('Actualizar'), findsOneWidget);
    });

    testWidgets('P-23 busca por nombre y filtra por nivel de riesgo', (t) async {
      await montar(t, Rol.r01, RepoUsabilidad());
      await ir(t, '/maquinas');
      expect(find.text('Torno CNC 03'), findsOneWidget);
      expect(find.text('Prensa 200T'), findsOneWidget);

      final buscar = find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == 'Buscar máquina');
      await t.enterText(buscar, 'Torno');
      await t.pumpAndSettle();
      expect(find.text('Torno CNC 03'), findsOneWidget);
      expect(find.text('Prensa 200T'), findsNothing);

      await t.enterText(buscar, '');
      await t.tap(find.widgetWithText(ChoiceChip, 'Bajo'));
      await t.pumpAndSettle();
      expect(find.text('Torno CNC 03'), findsNothing);
      expect(find.text('Prensa 200T'), findsOneWidget);

      await t.tap(find.widgetWithText(ChoiceChip, 'Alto'));
      await t.enterText(buscar, 'Prensa');
      await t.pumpAndSettle();
      expect(find.text('Ninguna máquina coincide con la búsqueda.'), findsOneWidget);

      await t.tap(find.text('Limpiar filtros'));
      await t.pumpAndSettle();
      expect(find.text('Torno CNC 03'), findsOneWidget);
      expect(find.text('Prensa 200T'), findsOneWidget);
    });

    testWidgets('un error se explica con lenguaje humano y permite reintentar', (t) async {
      await montar(t, Rol.r01, RepoUsabilidad(fallaPanel: true));
      await ir(t, '/maquinas');
      expect(find.textContaining('No pudimos cargar la información.'), findsOneWidget);
      expect(find.text('Reintentar'), findsOneWidget);
    });

    testWidgets('una Alerta sin evidencia se muestra como resultado válido, no como fallo', (t) async {
      final repo = RepoUsabilidad(alertas: [
        AlertaItem(
          id: 42, maquinaId: 7, puntaje: 0.82, umbral: 0.7, creadaEn: DateTime.utc(2026, 11, 25, 10),
          diagnostico: const DiagnosticoItem(id: 1, estado: 'sin_evidencia_suficiente', causaProbable: '', idsCitados: []),
        ),
      ]);
      await montar(t, Rol.r01, repo);
      await ir(t, '/alertas/42');
      expect(find.text('Sin evidencia suficiente'), findsWidgets);
      expect(find.text('El Asistente de IA no encontró suficiente evidencia para explicar esta alerta.'), findsOneWidget);
    });

    testWidgets('una Alerta se abre por su ID y un ID inexistente se explica', (t) async {
      await montar(t, Rol.r01, RepoUsabilidad(alertas: [
        AlertaItem(
          id: 42, maquinaId: 9, puntaje: 0.85, umbral: 0.7, creadaEn: DateTime.utc(2026, 11, 25, 10),
          diagnostico: const DiagnosticoItem(id: 1, estado: 'completo', causaProbable: 'Desgaste',
              idsCitados: ['L-20481']),
        ),
      ]));
      await ir(t, '/alertas/999');
      expect(find.text('No encontramos esa alerta.'), findsOneWidget);
      await ir(t, '/alertas/42');
      expect(find.text('L-20481'), findsOneWidget);
      expect(find.text('Sin evidencia citada.'), findsNothing);
    });

    testWidgets('el Diagnóstico cita la ficha del agente de conocimiento (AG-05)', (t) async {
      await montar(t, Rol.r01, RepoUsabilidad(alertas: [
        AlertaItem(
          id: 42, maquinaId: 7, puntaje: 0.85, umbral: 0.7, creadaEn: DateTime.utc(2026, 11, 25, 10),
          diagnostico: const DiagnosticoItem(id: 1, estado: 'completo', causaProbable: 'Desgaste en husillo',
              idsCitados: ['L-20481', 'P-318', 'C-7']),
        ),
      ]));
      await ir(t, '/alertas/42');
      expect(find.text('C-7'), findsOneWidget);
    });
  });

  group('Usabilidad básica · componentes y bitácora', () {
    testWidgets('R-01 crea un Componente desde el formulario', (t) async {
      final repo = RepoUsabilidad();
      await montar(t, Rol.r01, repo);
      await ir(t, '/componentes');
      await t.tap(find.text('Nuevo componente').first);
      await t.pumpAndSettle();
      final campos = find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText != null);
      expect(campos, findsNWidgets(3));
      await t.enterText(campos.at(0), 'Rodamiento 6205');
      await t.enterText(campos.at(1), 'repuesto');
      await t.enterText(campos.at(2), 'Catálogo semilla');
      await t.tap(find.text('Nuevo componente').last);
      await t.pumpAndSettle();
      expect(repo.creados, [('Rodamiento 6205', 'repuesto', 'Catálogo semilla')]);
    });

    testWidgets('R-01 desactiva un Componente solo tras confirmar', (t) async {
      final repo = RepoUsabilidad();
      await montar(t, Rol.r01, repo);
      await ir(t, '/componentes');

      await t.tap(find.text('Desactivar'));
      await t.pumpAndSettle();
      expect(find.text('¿Desactivar Husillo?'), findsOneWidget);
      await t.tap(find.text('Cancelar'));
      await t.pumpAndSettle();
      expect(repo.desactivados, isEmpty);

      await t.tap(find.text('Desactivar'));
      await t.pumpAndSettle();
      await t.tap(find.widgetWithText(OutlinedButton, 'Desactivar').last);
      await t.pumpAndSettle();
      expect(repo.desactivados, [5]);
    });

    testWidgets('si falla la desactivación se explica y el componente sigue en la lista', (t) async {
      final repo = RepoUsabilidad(fallaDesactivar: true);
      await montar(t, Rol.r01, repo);
      await ir(t, '/componentes');
      await t.tap(find.text('Desactivar'));
      await t.pumpAndSettle();
      await t.tap(find.widgetWithText(OutlinedButton, 'Desactivar').last);
      await t.pumpAndSettle();
      expect(find.text('No pudimos desactivar el componente.'), findsOneWidget);
      expect(find.text('Husillo'), findsOneWidget);
    });

    testWidgets('R-04 escribe en la Bitácora técnica de una Máquina', (t) async {
      final repo = RepoUsabilidad();
      await montar(t, Rol.r04, repo);
      await ir(t, '/bitacora');
      await elegirMaquina(t, 'Torno CNC 03');
      final campo = find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == 'Acción');
      await t.enterText(campo, 'Revisión de husillo');
      await t.pump();
      expect(t.widget<FilledButton>(find.widgetWithText(FilledButton, 'Escribir en bitácora')).onPressed, isNotNull);
      await t.tap(find.text('Escribir en bitácora'));
      await t.pumpAndSettle();
      expect(repo.escrituras, [(7, 'Revisión de husillo')]);
    });

    testWidgets('R-04 lee la bitácora de la máquina elegida, no la de otra', (t) async {
      final repo = RepoUsabilidad(entradas: [
        EntradaBitacoraItem(id: 1, maquinaId: 7, maquinaNombre: 'Torno CNC 03', tipo: 'nota_tecnica',
            accion: 'Nota del torno', actorNombre: 'Marco Díaz', creado: DateTime.utc(2026, 11, 25, 11)),
        EntradaBitacoraItem(id: 2, maquinaId: 9, maquinaNombre: 'Prensa 200T', tipo: 'cierre_paro',
            accion: 'Cierre de la prensa', creado: DateTime.utc(2026, 11, 25, 12)),
      ]);
      await montar(t, Rol.r04, repo);
      await ir(t, '/bitacora');
      expect(find.text('Elige una máquina para ver y escribir su bitácora.'), findsOneWidget);

      await elegirMaquina(t, 'Torno CNC 03');

      expect(find.text('Nota del torno'), findsOneWidget);
      expect(find.text('Cierre de la prensa'), findsNothing);
      expect(repo.lecturas.last.$1, 7);
      expect(repo.lecturas.last.$2, isNull);
    });

    testWidgets('R-01 filtra la Bitácora por tipo', (t) async {
      final repo = RepoUsabilidad(entradas: [
        EntradaBitacoraItem(id: 1, maquinaId: 7, tipo: 'nota_tecnica', accion: 'Nota del torno',
            creado: DateTime.utc(2026, 11, 25, 11)),
        EntradaBitacoraItem(id: 2, maquinaId: 7, tipo: 'cierre_paro', accion: 'Cierre del torno',
            creado: DateTime.utc(2026, 11, 25, 12)),
      ]);
      await montar(t, Rol.r01, repo);
      await ir(t, '/bitacora');

      await t.tap(find.widgetWithText(ChoiceChip, 'Nota técnica'));
      await t.pumpAndSettle();

      expect(repo.lecturas.last.$2, 'nota_tecnica');
      expect(find.text('Nota del torno'), findsOneWidget);
      expect(find.text('Cierre del torno'), findsNothing);
    });
  });

  group('Usabilidad básica · historial e informe', () {
    testWidgets('el Historial pide al servidor el filtro por Máquina', (t) async {
      final repo = RepoUsabilidad(paros: [
        ParoItem(id: 1, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 9), fin: DateTime.utc(2026, 11, 25, 10),
            tipo: 'no_planificado', causa: 'Ruido en husillo'),
        ParoItem(id: 2, maquinaId: 9, inicio: DateTime.utc(2026, 11, 25, 8), fin: DateTime.utc(2026, 11, 25, 9),
            tipo: 'planificado', causa: 'Cambio programado'),
      ]);
      await montar(t, Rol.r04, repo);
      await ir(t, '/historial');
      expect(repo.maquinasPedidas.last, isNull);
      expect(find.text('Ruido en husillo'), findsOneWidget);
      expect(find.text('Cambio programado'), findsOneWidget);
      await elegirMaquina(t, 'Torno CNC 03');
      expect(repo.maquinasPedidas.last, 7, reason: 'el filtro lo decide el servidor, no el cliente');
      expect(find.text('Ruido en husillo'), findsOneWidget);
      expect(find.text('Cambio programado'), findsNothing);
    });

    testWidgets('el Informe técnico se descarga y se puede leer en pantalla', (t) async {
      await montar(t, Rol.r04, RepoUsabilidad());
      await ir(t, '/informe');
      await elegirMaquina(t, 'Torno CNC 03');
      await t.tap(find.text('Descargar informe'));
      await t.pumpAndSettle();
      expect(find.textContaining('Informe técnico'), findsWidgets);
      expect(find.textContaining('Datos sintéticos'), findsOneWidget);
    });
  });

  group('Usabilidad básica · accesibilidad y tamaño', () {
    testWidgets('pantalla pequeña con texto al 200 % mantiene la acción de registrar Paro visible y táctil', (t) async {
      await montar(t, Rol.r04, RepoUsabilidad(), tam: const Size(360, 640), escala: 2);
      await ir(t, '/paros');
      final texto = find.text('Registrar paro de línea').last;
      expect(texto, findsOneWidget);
      final boton = find.ancestor(of: texto, matching: find.byType(FilledButton)).first;
      final alto = t.getSize(boton).height;
      expect(alto >= 56, isTrue, reason: 'botón de planta debe medir al menos 56 dp, midió $alto');
    });
  });
}
