// Auditoría de la app en dispositivo real: funcionalidad, distribución UX y seguridad.
// Los datos vienen de un repositorio falso: la prueba no escribe en Render ni en la PYME.
library;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';
import 'package:mantenimiento_predictivo/ui/organismos/panel_de_chat.dart';

import '../test/ayudas.dart';

const _pyme = 'Metalmecánica del Bajío S.A. de C.V.';

class _RepoAuditoria extends RepositorioVacio {
  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
        MaquinaPanel(id: 9, nombre: 'Prensa 200T', marca: '', modelo: '', umbral: 0.75, nivelDeRiesgo: 'sin_dato'),
      ];

  @override
  Future<List<AlertaItem>> alertas({required int maquinaId}) async => [
        AlertaItem(
          id: 42,
          maquinaId: 7,
          maquinaNombre: 'Torno CNC 03',
          puntaje: 0.85,
          umbral: 0.70,
          creadaEn: DateTime.utc(2026, 11, 25, 10),
          diagnostico: const DiagnosticoItem(
            id: 1, estado: 'completo', causaProbable: 'Desgaste del rodamiento del husillo',
            trazaId: 'traza-auditoria', idsCitados: ['L-20481', 'P-318', 'F-12'],
            evidenciaDetalle: [
              EvidenciaItem(referencia: 'L-20481', tipo: 'lectura', resumen: 'Temperatura 82 °C', fecha: '2026-11-30T10:00:00'),
              EvidenciaItem(referencia: 'P-318', tipo: 'paro', resumen: 'Ruido en husillo', fecha: '2026-11-29T09:00:00'),
              EvidenciaItem(referencia: 'F-12', tipo: 'ficha', resumen: 'Haas VF-2'),
            ],
          ),
          // Dato hostil: el modelo del app nunca debe mostrarlo (RNF-06 / ADR 0032).
          ficha: const FichaTecnicaItem(
            id: 12, nombre: 'VF-2', marca: 'Haas', modelo: 'VF-2', usoPrevisto: 'Mecanizado de acero',
            mantenimiento: [
              MantenimientoItem(tarea: 'Cambio de aceite', como: 'Drenar y cargar 2 L', cadaCuanto: '6 meses', proxima: '2026-11-10'),
              MantenimientoItem(tarea: 'Revisión de rodamiento', como: 'Medir vibración', cadaCuanto: '500 h de uso', proxima: 'No calculable sin horómetro'),
            ],
            markdown: '# Ficha\nSER-SECRETO',
          ),
        ),
      ];

  @override
  Future<AlertaItem> alerta(int id) async => (await alertas(maquinaId: 7)).firstWhere(
        (a) => a.id == id,
        orElse: () => throw ErrorDelServidor(404, 'No encontramos esa alerta.'),
      );

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async => PaginaDeParos.todo([
        ParoItem(id: 1, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 9), fin: DateTime.utc(2026, 11, 25, 10),
            tipo: 'no_planificado', causa: 'Ruido en husillo'),
        ParoItem(id: 2, maquinaId: 7, inicio: DateTime.utc(2026, 11, 25, 11), fin: null,
            tipo: 'no_planificado', causa: 'Atasco en husillo'),
      ]);

  @override
  Future<List<BorradorItem>> borradores() async => const [
        BorradorItem(id: 3, descripcion: 'Rodamiento 6205', cantidad: 2, monto: 2500, estado: 'pendiente'),
        BorradorItem(id: 4, descripcion: 'Rodamiento 6204', cantidad: 1, monto: 900, estado: 'aprobado'),
      ];

  final pagosPreparados = <int>[];

  @override
  Future<PagoDePruebaItem> crearPagoDePrueba(int borradorId) async {
    pagosPreparados.add(borradorId);
    return const PagoDePruebaItem(id: 1, checkoutUrl: 'https://checkout.stripe.test/c/pay/1',
        estado: 'pendiente', importeCentavos: 90000);
  }

  @override
  Future<List<IngestaItem>> ingestas() async => const [
        IngestaItem(id: 5, url: 'https://manuales.ejemplo.mx/haas/vf2', marca: 'Haas', modelo: 'VF-2',
            estado: 'pendiente_de_revision', fuente: 'Manual VF-2', markdown: '# Manual p.14'),
      ];

  @override
  Future<List<TareaExtraidaItem>> tareasDeIngesta(int id) async => const [
        TareaExtraidaItem(tarea: 'Cambiar aceite del husillo', cadaCuanto: '500 horas', pagina: 14),
      ];

  @override
  Future<void> guardarTareasIngesta(int id, List<TareaExtraidaItem> tareas) async {}

  @override
  Future<ConsultaBorrador> consultarBorrador(int id, String pregunta) async => const ConsultaBorrador(
        respuesta: 'Contenido no aprobado: Cambiar aceite cada 500 h',
        citas: ['I-5#s1'], estado: 'contenido_no_aprobado');

  final feedbackEnviado = <(String, int, String)>[];

  @override
  Future<void> enviarFeedback({required String tipo, required int referenciaId, required String valor,
      String nota = ''}) async {
    feedbackEnviado.add((tipo, referenciaId, valor));
  }

  @override
  Future<ConversacionCreada> crearConversacion({required String contextoTipo, required int contextoId,
      required String pregunta}) async => const ConversacionCreada(id: 42, mensajeId: 1, estado: 'en_proceso');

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
  Future<PlanDeMantenimientoItem> planDeMantenimiento(int maquinaId) async => PlanDeMantenimientoItem(
        maquinaId: maquinaId, maquina: 'Torno CNC 03', fechaCompra: '2026-01-01',
        nivelDeRiesgo: 'bajo', estadoGeneral: 'al_dia',
        tareas: [
          TareaDePlanItem(tarea: 'Cambiar aceite', cadaCuanto: '6 meses', estado: 'al_dia',
              fechaSugerida: '2026-07-01', fuente: 'Manual VF-2', pagina: 14, origen: 'manual'),
        ],
      );
}

Future<ProviderContainer> _montar(WidgetTester t, Rol rol) async {
  final servicio = ServicioFalso();
  final c = ProviderContainer(overrides: [
    repositorioLocalProvider.overrideWith((ref) => throw StateError('RF-13 fuera del MVP')),
    repositorioApiProvider.overrideWithValue(_RepoAuditoria()),
    servicioDeAutenticacionProvider.overrideWithValue(servicio),
  ]);
  servicio.alCerrar = () => c.read(sesionProvider.notifier).cerrar();
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier)
      .iniciar(rol: rol, nombre: 'Laura Ríos', nombrePyme: _pyme, asistenteHabilitado: true);
  await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
  await t.pumpAndSettle();
  return c;
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('AUD-01 · R-04: alerta con ficha, evidencia y sin dato sensible', (t) async {
    await _montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();

    expect(find.text('Torno CNC 03'), findsOneWidget, reason: 'UX-02: nombre, no identificador');
    expect(find.text('Ficha del modelo'), findsOneWidget);
    expect(find.text('Mecanizado de acero'), findsOneWidget);
    expect(find.text('2026-11-10'), findsOneWidget);
    expect(find.text('No calculable sin horómetro'), findsOneWidget);
    expect(find.text('Temperatura 82 °C'), findsOneWidget, reason: 'S11: resumen legible');
    expect(find.text('Ruido en husillo'), findsOneWidget);
    expect(find.text('Haas VF-2'), findsOneWidget);
    await t.ensureVisible(find.text('Temperatura 82 °C'));
    await t.tap(find.text('Temperatura 82 °C'));
    await t.pumpAndSettle();
    expect(find.text('L-20481 · 2026-11-30T10:00:00'), findsOneWidget, reason: 'el ID sigue disponible para trazabilidad');
    expect(find.textContaining(RegExp(r'SER-SECRETO|numero_serie|Bearer|token')), findsNothing,
        reason: 'RNF-06: ningún dato sensible en pantalla');
  });

  testWidgets('AUD-02 · R-04: distribución de navegación y acceso a borradores', (t) async {
    await _montar(t, Rol.r04);
    expect(find.text('Máquinas'), findsWidgets);
    expect(find.text('Borradores'), findsWidgets);
    expect(find.text('Paros'), findsWidgets);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();
    expect(find.text('Rodamiento 6205'), findsOneWidget);
  });

  testWidgets('AUD-03 · R-04: privilegio mínimo: no alcanza el panel del operador (ADR 0065)', (t) async {
    await _montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/panel');
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/hoy', reason: 'vuelve a su pantalla inicial');
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();
    expect(find.text('Ficha del modelo'), findsOneWidget);
    expect(find.text('Aprobar'), findsNothing, reason: 'desde la alerta no se decide');
  });

  testWidgets('AUD-04 · lenguaje y accesibilidad: sin jerga de agente', (t) async {
    await _montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();
    expect(find.textContaining(RegExp(r'\bagente\b|\bbot\b|\bLLM\b|\bmodelo de lenguaje\b')), findsNothing,
        reason: 'CONTEXT.md: en pantalla se dice Asistente de IA');
    expect(find.text('Revisado por un Técnico · Fuente citada'), findsOneWidget);
  });

  testWidgets('AUD-11 · R-04 revisa tareas y consulta un manual sin aprobarlo', (t) async {
    await _montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/componentes');
    await t.pumpAndSettle();
    expect(find.text('Fuentes solicitadas'), findsOneWidget);

    await t.ensureVisible(find.byTooltip('Ver tareas detectadas'));
    await t.tap(find.byTooltip('Ver tareas detectadas'));
    await t.pumpAndSettle();
    expect(find.text('Cambiar aceite del husillo'), findsOneWidget);
    expect(find.text('Guardar revisión'), findsOneWidget);
    await t.tap(find.text('Cancelar'));
    await t.pumpAndSettle();

    await t.tap(find.byTooltip('Consultar borrador'));
    await t.pumpAndSettle();
    expect(find.textContaining('Contenido no aprobado'), findsWidgets);
  });

  testWidgets('AUD-12 · Plan de mantenimiento con fuente y sin acciones de pago', (t) async {
    await _montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/plan-mantenimiento/7');
    await t.pumpAndSettle();
    expect(find.text('Cambiar aceite'), findsOneWidget);
    expect(find.textContaining('2026-07-01'), findsOneWidget);
    expect(find.textContaining('Manual VF-2 · p.14'), findsOneWidget);
    expect(find.text('Aprobar'), findsNothing);
    expect(find.textContaining('Pagar'), findsNothing);
  });

  testWidgets('AUD-13 · Chat desde la Alerta: cita visible y sin acciones', (t) async {
    await _montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();
    await t.tap(find.byTooltip('Preguntar al Asistente'));
    await t.pumpAndSettle();
    expect(find.text('Conversación con el Asistente'), findsOneWidget);

    await t.enterText(find.byType(TextField).last, '¿cada cuánto cambiar el aceite?');
    // enterText actualiza el controlador pero no repinta: el botón de enviar se habilita en el frame siguiente.
    await t.pumpAndSettle();
    await t.tap(find.text('Enviar pregunta'));
    await t.pumpAndSettle();
    // El chat sondea la respuesta del asistente cada 500 ms; pumpAndSettle no espera un temporizador.
    await Future<void>.delayed(const Duration(seconds: 1));
    await t.pumpAndSettle();
    // Los mensajes viven en una lista perezosa: se desplaza hasta la respuesta como una persona.
    // Se ancla en el propio panel y no en un globo concreto («Tú»): en pantallas pequeñas la
    // lista no llega a construir ese globo y el finder queda vacío (fallaba en los AVD de 480 dp).
    final conversacion = find.descendant(of: find.byType(PanelDeChat), matching: find.byType(Scrollable)).first;
    await t.scrollUntilVisible(find.textContaining('M-11#p14'), 200, scrollable: conversacion);
    expect(find.text('Cambia el aceite cada 500 horas.'), findsOneWidget);
    expect(find.textContaining('M-11#p14'), findsOneWidget);
    expect(find.text('Aprobar'), findsNothing);
    expect(find.textContaining('Pagar'), findsNothing);
  });

  testWidgets('AUD-14 · Feedback de utilidad sin dato personal', (t) async {
    await _montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/alertas/42');
    await t.pumpAndSettle();
    expect(find.text('¿Te sirvió el diagnóstico?'), findsOneWidget);
    await t.ensureVisible(find.text('Sí'));
    await t.tap(find.text('Sí'));
    await t.pumpAndSettle();
    expect(find.text('Gracias. Tu opinión quedó registrada.'), findsOneWidget);
  });

  testWidgets('AUD-15 · Pago de prueba: confirmacion visible y sin campos de tarjeta', (t) async {
    await _montar(t, Rol.r04);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();
    expect(find.text('Pagar en modo de prueba'), findsOneWidget);
    await t.tap(find.text('Pagar en modo de prueba'));
    await t.pumpAndSettle();
    expect(find.text('Confirmar pago de prueba'), findsOneWidget);
    expect(find.textContaining('no se hará ningún cargo'), findsWidgets);
    expect(find.text('Número de tarjeta'), findsNothing);
    await t.tap(find.text('Cancelar'));
    await t.pumpAndSettle();
    expect(find.text('Confirmar pago de prueba'), findsNothing);
  });
}
