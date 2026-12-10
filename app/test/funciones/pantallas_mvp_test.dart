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
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../ayudas.dart';

class RepoFalso extends RepositorioApi {
  RepoFalso() : super(_api());
  static ClienteApi _api() => ClienteApi(
        base: 'https://proxy:8443', tokens: AlmacenEnMemoria(), alVencerSesion: () {}, alCambiarConexion: (_) {},
        cliente: MockClient((_) async => h.Response('{}', 200)),
      );

  final parosCreados = <Map<String, Object>>[];
  final decisiones = <(int, bool)>[];
  final parosCerrados = <int>[];
  bool diagnosticoNulo = false;
  bool diagnosticoEnProceso = false;
  String etapaDiagnostico = '';
  double? puntajePanel;
  final decisionesDeManual = <(int, bool)>[];
  final ingestasCreadas = <(String, String, String)>[];

  @override
  Future<PlanDeMantenimientoItem> planDeMantenimiento(int maquinaId) async => PlanDeMantenimientoItem(
        maquinaId: maquinaId, maquina: 'Torno CNC 03', fechaCompra: '2026-01-01',
        nivelDeRiesgo: 'bajo', estadoGeneral: 'al_dia',
        tareas: [
          TareaDePlanItem(tarea: 'Cambiar aceite', cadaCuanto: '6 meses', estado: 'al_dia',
              fechaSugerida: '2026-07-01', fuente: 'Manual VF-2', pagina: 14, origen: 'manual'),
        ],
      );

  final feedbackEnviado = <(String, int, String)>[];
  final pagosCreados = <int>[];

  @override
  Future<PagoDePruebaItem> crearPagoDePrueba(int borradorId) async {
    pagosCreados.add(borradorId);
    return const PagoDePruebaItem(id: 1, checkoutUrl: 'https://checkout.stripe.test/c/pay/1',
        estado: 'pendiente', importeCentavos: 90000);
  }


  @override
  Future<void> enviarFeedback({required String tipo, required int referenciaId, required String valor,
      String nota = ''}) async {
    feedbackEnviado.add((tipo, referenciaId, valor));
  }

  @override
  Future<ConversacionCreada> crearConversacion({required String contextoTipo, required int contextoId,
      required String pregunta}) async {
    conversacionesCreadas.add((contextoTipo, contextoId, pregunta));
    return const ConversacionCreada(id: 42, mensajeId: 1, estado: 'en_proceso');
  }

  final conversacionesCreadas = <(String, int, String)>[];

  @override
  Future<ConversacionCreada> enviarMensaje(int conversacionId, {required String contextoTipo,
      required int contextoId, required String pregunta}) async =>
      ConversacionCreada(id: conversacionId, mensajeId: 2, estado: 'en_proceso');

  @override
  Future<List<MensajeDeConversacionItem>> conversacion(int conversacionId) async => [
        MensajeDeConversacionItem(id: 1, rol: 'persona', contenido: '¿cada cuánto?', estado: 'completo'),
        MensajeDeConversacionItem(id: 2, rol: 'asistente', contenido: 'Cambia el aceite cada 500 horas.',
            estado: 'completo', citas: [
          {'referencia': 'M-11#p14', 'fuente': 'Manual VF-2', 'pagina': 14}
        ]),
      ];

  @override
  Future<List<Notificacion>> notificaciones() async => [
        Notificacion(id: 9, tipo: 'mantenimiento', titulo: 'Mantenimiento sugerido',
            cuerpo: 'Cambiar aceite', leida: false, creado: DateTime.utc(2026, 12, 5),
            contexto: {'tipo': 'mantenimiento', 'maquina_id': 7, 'pagina': 14}),
      ];

  @override
  Future<List<IngestaItem>> ingestas() async => [
        const IngestaItem(id: 5, url: 'https://manuales.ejemplo.mx/haas/vf2', marca: 'Haas', modelo: 'VF-2',
            estado: 'pendiente_de_revision', fuente: 'Manual VF-2', markdown: '# Manual p.14\nCambiar aceite cada 500 h'),
      ];

  @override
  Future<IngestaItem> crearIngesta({required String url, required String marca, required String modelo}) async {
    ingestasCreadas.add((url, marca, modelo));
    return (await ingestas()).first;
  }

  @override
  Future<IngestaItem> vistaPreviaIngesta(int id) async => (await ingestas()).first;

  final tareasGuardadas = <TareaExtraidaItem>[];

  @override
  Future<List<TareaExtraidaItem>> tareasDeIngesta(int id) async => const [
        TareaExtraidaItem(tarea: 'Cambiar aceite del husillo', cadaCuanto: '500 horas', pagina: 14),
        TareaExtraidaItem(tarea: 'Revisar el filtro', cadaCuanto: '6 meses', pagina: 14),
      ];

  @override
  Future<void> guardarTareasIngesta(int id, List<TareaExtraidaItem> tareas) async {
    tareasGuardadas
      ..clear()
      ..addAll(tareas);
  }

  @override
  Future<ConsultaBorrador> consultarBorrador(int id, String pregunta) async => const ConsultaBorrador(
        respuesta: 'Contenido no aprobado: Cambiar aceite cada 500 h',
        citas: ['I-5#s1'], estado: 'contenido_no_aprobado');

  @override
  Future<List<ManualItem>> manuales() async => [
        const ManualItem(id: 11, fuente: 'Manual Haas VF-2', marca: 'Haas', modelo: 'VF-2',
            url: 'https://manuales.ejemplo.mx/haas/vf2', aprobado: false, markdown: '# Manual p.14\nCambiar aceite cada 500 h'),
      ];

  @override
  Future<void> decidirManual(int id, {required bool aprobar}) async {
    decisionesDeManual.add((id, aprobar));
  }

  @override
  Future<List<MaquinaPanel>> panel() async => [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7,
            nivelDeRiesgo: 'alto', puntaje: puntajePanel),
      ];

  @override
  Future<List<AlertaItem>> alertas() async => [
        AlertaItem(
          id: 42, maquinaId: 7, maquinaNombre: 'Torno CNC 03', puntaje: 0.85, umbral: 0.7, creadaEn: DateTime.utc(2026, 11, 25, 10),
          diagnostico: diagnosticoNulo
              ? null
              : diagnosticoEnProceso
              ? DiagnosticoItem(id: 1, estado: 'en_proceso', causaProbable: '', etapa: etapaDiagnostico)
              : const DiagnosticoItem(
                  id: 1, estado: 'completo', causaProbable: 'Desgaste en husillo', idsCitados: ['L-20481', 'P-318'],
                  evidenciaDetalle: [
                    EvidenciaItem(referencia: 'L-20481', tipo: 'lectura', resumen: 'Temperatura 82 °C', fecha: '2026-11-30T10:00:00'),
                    EvidenciaItem(referencia: 'P-318', tipo: 'paro', resumen: 'Ruido en husillo', fecha: '2026-11-29T09:00:00'),
                    EvidenciaItem(referencia: 'M-11#p14', tipo: 'manual', resumen: 'Cambiar aceite cada 500 h',
                        fecha: '2026-11-02', fuente: 'Manual Haas', pagina: 14),
                  ],
                ),
          ficha: const FichaTecnicaItem(
            id: 12, nombre: 'VF-2', marca: 'Haas', modelo: 'VF-2', usoPrevisto: 'Mecanizado de acero',
            mantenimiento: [
              MantenimientoItem(tarea: 'Cambio de aceite', como: 'Drenar y cargar', cadaCuanto: '6 meses', proxima: '2026-11-10'),
            ],
            markdown: '# Ficha',
          ),
        ),
      ];

  @override
  Future<AlertaItem> alerta(int id) async =>
      (await alertas()).firstWhere((a) => a.id == id, orElse: () => throw ErrorDelServidor(404, 'No encontramos esa alerta.'));

  bool borradorAprobado = false;

  @override
  Future<List<BorradorItem>> borradores() async => [
        const BorradorItem(id: 3, descripcion: 'Rodamiento 6205', cantidad: 2, monto: 2500, estado: 'pendiente'),
        if (borradorAprobado)
          const BorradorItem(id: 4, descripcion: 'Rodamiento 6204', cantidad: 1, monto: 900, estado: 'aprobado'),
      ];

  @override
  Future<void> decidirBorrador(int id, {required bool aprobar}) async => decisiones.add((id, aprobar));

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async => PaginaDeParos.todo([
        ParoItem(id: 1, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 9), fin: DateTime.utc(2026, 11, 25, 10),
            tipo: 'no_planificado', causa: 'Ruido en husillo'),
        ParoItem(id: 2, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 11), fin: null,
            tipo: 'no_planificado', causa: 'Atasco en husillo'),
      ]);

  @override
  Future<ParoItem> cerrarParo(int id, DateTime fin) async {
    parosCerrados.add(id);
    return ParoItem(id: id, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 11), fin: fin,
        tipo: 'no_planificado', causa: 'Atasco en husillo');
  }

  @override
  Future<void> crearParo({required int maquina, required DateTime inicio, DateTime? fin, required String tipo, required String causa, String? uuidCliente}) async =>
      parosCreados.add({'maquina': maquina, 'causa': causa, 'tipo': tipo});

  @override
  Future<List<ComponenteItem>> componentes() async => [
        const ComponenteItem(id: 5, nombre: 'Husillo', tipo: 'mecanico', activo: true, aprobado: true, fuente: 'Catálogo semilla'),
      ];

  @override
  Future<List<EntradaBitacoraItem>> bitacora({int? maquinaId, String? tipo}) async => [
        EntradaBitacoraItem(id: 1, maquinaId: 7, accion: 'Revisión de husillo', creado: DateTime.utc(2026, 11, 25, 11)),
      ];

  @override
  Future<String> informe(int maquinaId) async => '# Informe técnico\n\nDatos sintéticos.';

  @override
  Future<ManualItem> manual(int id) async => ManualItem(
        id: id, fuente: 'Manual Haas', marca: 'Haas', modelo: 'VF-2', url: 'https://manuales.ejemplo.mx/vf2',
        aprobado: true, markdown: '# Manual Haas\n\nCambiar aceite cada 500 h', fechaVerificacion: '2026-11-02',
      );

  @override
  Future<ParoItem> paro(int id) async => ParoItem(
        id: id, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 9), fin: DateTime.utc(2026, 11, 25, 10),
        tipo: 'no_planificado', causa: 'Ruido en husillo',
      );
}

Future<ProviderContainer> montarConRepo(WidgetTester t, Rol rol, RepoFalso repo) async {
  t.view.physicalSize = const Size(412, 915);
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    repositorioApiProvider.overrideWithValue(repo),
    servicioDeAutenticacionProvider.overrideWithValue(ServicioFalso()),
  ]);
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier).iniciar(rol: rol, nombre: 'Prueba', nombrePyme: pyme);
  await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
  await t.pumpAndSettle();
  return c;
}

void main() {
  testWidgets('P2 muestra el nivel de riesgo y abre el Hub de la máquina', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/maquinas');
    await t.pumpAndSettle();
    expect(find.text('Torno CNC 03'), findsOneWidget);
    expect(find.descendant(of: find.byType(TarjetaDeMaquina), matching: find.text('Alto')), findsOneWidget);
    await t.tap(find.text('Torno CNC 03'));
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/maquinas/7');
  });

  testWidgets('P2 muestra el puntaje contra el umbral cuando el servidor lo envía', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso()..puntajePanel = 0.85);
    GoRouterAyuda.de(t).go('/maquinas');
    await t.pumpAndSettle();
    expect(find.byType(BarraDeRiesgo), findsOneWidget);
    expect(find.textContaining('0.85'), findsOneWidget);
  });

  testWidgets('P4 cita la causa probable del Diagnóstico', (t) async {
    final c = await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();
    expect(find.text('Desgaste en husillo'), findsOneWidget);
    expect(find.byType(TarjetaDeAlerta), findsOneWidget);
    expect(find.textContaining('0.85'), findsOneWidget); // puntaje contra umbral
    expect(c.read(sesionProvider).rol, Rol.r01);
  });

  testWidgets('P4/S11: la Evidencia se lee como resumen y el ID queda como detalle', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();

    expect(find.text('Temperatura 82 °C'), findsOneWidget);
    expect(find.text('Ruido en husillo'), findsOneWidget);
    await t.tap(find.text('Temperatura 82 °C'));
    await t.pumpAndSettle();
    expect(find.text('L-20481 · 2026-11-30T10:00:00'), findsOneWidget);
  });

  testWidgets('P4/S11: la cita de Manual abre el dato original', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();

    expect(find.text('Cambiar aceite cada 500 h'), findsOneWidget);
    await t.tap(find.text('Cambiar aceite cada 500 h'));
    await t.pumpAndSettle();
    expect(find.text('Manual M-11#p14'), findsOneWidget);
    expect(find.textContaining('Manual Haas'), findsWidgets);
    expect(find.textContaining('Cambiar aceite cada 500 h'), findsWidgets);
  });

  testWidgets('P4/S11: la cita de un Paro abre el registro original', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();

    await t.tap(find.text('Ruido en husillo'));
    await t.pumpAndSettle();
    expect(find.text('Paro P-318'), findsOneWidget);
    expect(find.text('Dato original de solo lectura.'), findsOneWidget);
  });

  testWidgets('P5/Alerta: muestra la ficha aprobada con uso previsto y próxima fecha', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();
    expect(find.text('Ficha del modelo'), findsOneWidget);
    expect(find.text('Mecanizado de acero'), findsOneWidget);
    expect(find.text('Cambio de aceite'), findsOneWidget);
    expect(find.text('2026-11-10'), findsOneWidget);
    expect(find.text('Revisado por el Administrador · Fuente citada'), findsOneWidget);
  });

  testWidgets('P5/Alerta: muestra el nombre de la Máquina, no su identificador (UX-02)', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();
    expect(find.text('Torno CNC 03'), findsOneWidget);
    expect(find.text('Máquina 7'), findsNothing);
  });

  testWidgets('P10: un diagnóstico ausente se muestra En proceso, nunca Completo', (t) async {
    final repo = RepoFalso()..diagnosticoNulo = true;
    final c = await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/alertas/42');
    // El progreso indeterminado anima sin fin: se avanzan fotogramas a mano en vez de pumpAndSettle.
    for (var i = 0; i < 5; i++) {
      await t.pump(const Duration(milliseconds: 100));
    }
    expect(find.text('El diagnóstico aún no está listo.'), findsOneWidget);
    expect(find.text('Completo'), findsNothing);
    expect(c.read(sesionProvider).rol, Rol.r01);
  });

  testWidgets('P10: la etapa real del diagnóstico se muestra mientras está En proceso', (t) async {
    final repo = RepoFalso()
      ..diagnosticoEnProceso = true
      ..etapaDiagnostico = 'redactando';
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/alertas/42');
    for (var i = 0; i < 5; i++) {
      await t.pump(const Duration(milliseconds: 100));
    }

    expect(find.text('En proceso'), findsWidgets);
    expect(find.text('Redactando la causa probable…'), findsOneWidget);
    expect(find.text('El diagnóstico aún no está listo.'), findsOneWidget);
  });

  testWidgets('P5: R-01 aprueba el Borrador y la decisión llega al repositorio', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();
    expect(find.text('Rodamiento 6205'), findsOneWidget);
    expect(find.text('Aprobar'), findsOneWidget);
    await t.tap(find.text('Aprobar'));
    await t.pumpAndSettle();
    expect(find.text('Confirmar aprobación'), findsOneWidget);
    expect(repo.decisiones, isEmpty);
    await t.tap(find.text('Aprobar orden'));
    await t.pumpAndSettle();
    expect(repo.decisiones, [(3, true)]);
  });

  testWidgets('P5: cancelar la confirmación no envía la decisión', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();
    await t.tap(find.text('Rechazar'));
    await t.pumpAndSettle();
    expect(find.text('Confirmar rechazo'), findsOneWidget);
    await t.tap(find.text('Cancelar'));
    await t.pumpAndSettle();
    expect(repo.decisiones, isEmpty);
  });

  testWidgets('P5: cerrar un paro abierto pide confirmación y llega al repositorio', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r04, repo);
    GoRouterAyuda.de(t).go('/paros');
    await t.pumpAndSettle();
    expect(find.text('Cerrar paro'), findsOneWidget);
    await t.tap(find.text('Cerrar paro'));
    await t.pumpAndSettle();
    expect(find.text('El paro quedará cerrado y la acción se registrará en la bitácora.'), findsOneWidget);
    await t.tap(find.text('Cerrar paro').last);
    await t.pumpAndSettle();
    expect(repo.parosCerrados, [2]);
  });

  testWidgets('P3 registra un Paro en línea por la API real del repositorio', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r04, repo);
    GoRouterAyuda.de(t).go('/paros');
    await t.pumpAndSettle();
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();
    expect(find.text('Causa'), findsOneWidget);
  });

  testWidgets('P27: R-01 revisa un Manual pendiente y lo aprueba', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();

    expect(find.text('Manuales para revisar'), findsOneWidget);
    expect(find.textContaining('Manual Haas VF-2'), findsOneWidget);
    await t.tap(find.text('Aprobar').last);
    await t.pumpAndSettle();
    expect(repo.decisionesDeManual, [(11, true)]);
  });

  testWidgets('P27: R-04 no ve la bandeja de Manuales', (t) async {
    await montarConRepo(t, Rol.r04, RepoFalso());
    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();
    expect(find.text('Manuales para revisar'), findsNothing);
  });

  testWidgets('S1: R-01 pide una fuente web y previsualiza el contenido antes de aprobar', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();

    expect(find.text('Buscar manual en la web'), findsOneWidget);
    final campos = find.byType(TextField);
    await t.enterText(campos.at(0), 'https://manuales.ejemplo.mx/haas/vf2');
    await t.enterText(campos.at(1), 'Haas');
    await t.enterText(campos.at(2), 'VF-2');
    await t.tap(find.text('Solicitar manual'));
    await t.pumpAndSettle();
    expect(repo.ingestasCreadas, [('https://manuales.ejemplo.mx/haas/vf2', 'Haas', 'VF-2')]);

    await t.tap(find.byTooltip('Ver contenido extraído'));
    await t.pumpAndSettle();
    expect(find.textContaining('Cambiar aceite cada 500 h'), findsOneWidget);
  });

  testWidgets('S1: R-04 no ve el formulario de ingesta', (t) async {
    await montarConRepo(t, Rol.r04, RepoFalso());
    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();
    expect(find.text('Buscar manual en la web'), findsNothing);
    expect(find.text('Fuentes solicitadas'), findsNothing);
  });

  testWidgets('S3: R-01 confirma una tarea detectada antes de aprobar', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();

    await t.tap(find.byTooltip('Ver tareas detectadas'));
    await t.pumpAndSettle();
    expect(find.text('Cambiar aceite del husillo'), findsOneWidget);
    await t.tap(find.byType(CheckboxListTile).first);
    await t.tap(find.text('Guardar revisión'));
    await t.pumpAndSettle();
    expect(repo.tareasGuardadas.first.confirmada, isTrue);
  });

  testWidgets('S3: la consulta al borrador muestra cita I y aviso de no aprobado', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();

    await t.tap(find.byTooltip('Consultar borrador'));
    await t.pumpAndSettle();
    expect(find.textContaining('Contenido no aprobado'), findsWidgets);
    await t.enterText(find.byType(TextField).last, 'aceite');
    await t.tap(find.text('Consultar'));
    await t.pumpAndSettle();
    expect(find.text('I-5#s1'), findsOneWidget);
  });

  testWidgets('S4: R-01 abre el Plan desde la Máquina y ve fecha y fuente', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/maquinas');
    await t.pumpAndSettle();

    await t.tap(find.byTooltip('Ver plan de mantenimiento'));
    await t.pumpAndSettle();
    expect(find.text('Plan de mantenimiento'), findsWidgets);
    expect(find.textContaining('2026-07-01'), findsOneWidget);
    expect(find.textContaining('Manual VF-2 · p.14'), findsOneWidget);
  });

  testWidgets('S4: una notificación de mantenimiento abre el Plan', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/notificaciones');
    await t.pumpAndSettle();

    expect(find.text('Ver plan de mantenimiento'), findsOneWidget);
    await t.tap(find.text('Ver plan de mantenimiento'));
    await t.pumpAndSettle();
    expect(find.textContaining('2026-07-01'), findsOneWidget);
  });

  testWidgets('S6: desde la Alerta se abre el chat y se ve la cita sin acciones', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();

    await t.tap(find.byTooltip('Preguntar al Asistente'));
    await t.pumpAndSettle();
    expect(find.text('Conversación con el Asistente'), findsOneWidget);
    expect(find.text('Pregunta por qué el Asistente llegó a este diagnóstico.'), findsOneWidget);
    expect(find.text('Evidencias: 3'), findsOneWidget);

    final campo = find.byType(TextField).last;
    expect(t.widget<TextField>(campo).maxLength, 500);
    await t.enterText(campo, '¿cada cuánto cambiar el aceite?');
    await t.pump();
    await t.tap(find.text('Enviar pregunta'));
    await t.pumpAndSettle();
    expect(repo.conversacionesCreadas, [('alerta', 42, '¿cada cuánto cambiar el aceite?')]);
    expect(find.text('Cambia el aceite cada 500 horas.'), findsOneWidget);
    expect(find.textContaining('M-11#p14'), findsOneWidget);
    expect(find.text('Aprobar'), findsNothing);
    expect(find.textContaining('Pagar'), findsNothing);
  });

  testWidgets('S6: desde una notificación de mantenimiento se abre el chat', (t) async {
    await montarConRepo(t, Rol.r01, RepoFalso());
    GoRouterAyuda.de(t).go('/notificaciones');
    await t.pumpAndSettle();

    expect(find.text('Preguntar al Asistente'), findsOneWidget);
    await t.tap(find.text('Preguntar al Asistente'));
    await t.pumpAndSettle();
    expect(find.text('Conversación con el Asistente'), findsOneWidget);
  });

  testWidgets('S7: R-01 opina sobre la utilidad del diagnóstico', (t) async {
    final repo = RepoFalso();
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();

    expect(find.text('¿Te sirvió el diagnóstico?'), findsOneWidget);
    await t.tap(find.text('Sí'));
    await t.pumpAndSettle();
    expect(repo.feedbackEnviado, [('utilidad', 42, 'util')]);
  });

  testWidgets('S7: R-01 opina del repuesto solo en un Borrador aprobado', (t) async {
    final repo = RepoFalso()..borradorAprobado = true;
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();

    expect(find.text('¿Era correcto el repuesto?'), findsOneWidget);
    await t.tap(find.text('No').last);
    await t.pumpAndSettle();
    expect(repo.feedbackEnviado, [('repuesto', 4, 'incorrecto')]);
  });

  testWidgets('S8/S9: R-01 prepara un pago de prueba tras aprobar', (t) async {
    final repo = RepoFalso()..borradorAprobado = true;
    await montarConRepo(t, Rol.r01, repo);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();

    expect(find.text('Pagar en modo de prueba'), findsOneWidget);
    await t.tap(find.text('Pagar en modo de prueba'));
    await t.pumpAndSettle();
    expect(find.text('Confirmar pago de prueba'), findsOneWidget);
    expect(find.textContaining('no se hará ningún cargo'), findsWidgets);

    await t.tap(find.text('Pagar en modo de prueba').last);
    await t.pumpAndSettle();
    expect(repo.pagosCreados, [4]);
  });

  testWidgets('S8/S9: R-04 no ve la acción de pago', (t) async {
    final repo = RepoFalso()..borradorAprobado = true;
    await montarConRepo(t, Rol.r04, repo);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();
    expect(find.text('Pagar en modo de prueba'), findsNothing);
    expect(find.text('¿Era correcto el repuesto?'), findsNothing);
  });
}
