import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';

final componentesProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).componentes());
final repuestosProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).repuestos());
final manualesProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).manuales());
final ingestasProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).ingestas());

/// S1: R-01 pide una fuente web permitida. El worker extrae y deja el resultado pendiente.
class _FormularioDeIngesta extends ConsumerStatefulWidget {
  const _FormularioDeIngesta();

  @override
  ConsumerState<_FormularioDeIngesta> createState() => _EstadoFormularioDeIngesta();
}

class _EstadoFormularioDeIngesta extends ConsumerState<_FormularioDeIngesta> {
  final _url = TextEditingController();
  final _marca = TextEditingController();
  final _modelo = TextEditingController();
  bool _enviando = false;

  @override
  void dispose() {
    _url.dispose();
    _marca.dispose();
    _modelo.dispose();
    super.dispose();
  }

  Future<void> _enviar() async {
    final t = Textos.of(context);
    setState(() => _enviando = true);
    try {
      await ref.read(repositorioApiProvider).crearIngesta(
        url: _url.text.trim(), marca: _marca.text.trim(), modelo: _modelo.text.trim(),
      );
      if (!mounted) return;
      _url.clear();
      _marca.clear();
      _modelo.clear();
      ref.invalidate(ingestasProvider);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.ingestaSolicitada)));
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(Tokens.e3),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(t.ingestaTitulo, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: Tokens.e2),
          Text(t.ingestaAyuda, style: Theme.of(context).textTheme.bodyMedium),
          const SizedBox(height: Tokens.e3),
          CampoDeTexto(etiqueta: t.ingestaUrl, controlador: _url, habilitado: !_enviando),
          const SizedBox(height: Tokens.e2),
          Row(children: [
            Expanded(child: CampoDeTexto(etiqueta: t.ingestaMarca, controlador: _marca, habilitado: !_enviando)),
            const SizedBox(width: Tokens.e3),
            Expanded(child: CampoDeTexto(etiqueta: t.ingestaModelo, controlador: _modelo, habilitado: !_enviando)),
          ]),
          const SizedBox(height: Tokens.e2),
          BotonPrincipal(texto: t.ingestaBoton, alPulsar: _enviar, cargando: _enviando),
        ]),
      ),
    );
  }
}

/// S3: R-01 confirma qué tareas detectadas pueden pasar a la Ficha aprobada.
class _DialogoDeTareas extends ConsumerStatefulWidget {
  const _DialogoDeTareas({required this.ingestaId, required this.tareas});
  final int ingestaId;
  final List<TareaExtraidaItem> tareas;

  @override
  ConsumerState<_DialogoDeTareas> createState() => _EstadoDialogoDeTareas();
}

class _EstadoDialogoDeTareas extends ConsumerState<_DialogoDeTareas> {
  late List<TareaExtraidaItem> _tareas;
  bool _guardando = false;

  @override
  void initState() {
    super.initState();
    _tareas = List<TareaExtraidaItem>.of(widget.tareas);
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    setState(() => _guardando = true);
    try {
      await ref.read(repositorioApiProvider).guardarTareasIngesta(widget.ingestaId, _tareas);
      if (mounted) Navigator.of(context).pop();
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    // Tamaño relativo (auditoría 2026-12-09): nunca más ancho que la pantalla menos los
    // márgenes del AlertDialog, y alto proporcional para que quepa con el teclado abierto.
    final tam = MediaQuery.sizeOf(context);
    final ancho = (tam.width - 80).clamp(160.0, 360.0);
    final alto = (tam.height * 0.6).clamp(120.0, 480.0);
    return AlertDialog(
      title: Text(t.verTareas),
      content: SizedBox(
        width: ancho,
        height: alto,
        child: ListView.builder(
          itemCount: _tareas.length,
          itemBuilder: (_, i) {
            final tarea = _tareas[i];
            return CheckboxListTile(
              value: tarea.confirmada,
              title: Text(tarea.tarea),
              subtitle: Text('${tarea.cadaCuanto} · ${tarea.pagina ?? '-'}'),
              onChanged: (valor) => setState(() => _tareas[i] = TareaExtraidaItem(
                    tarea: tarea.tarea, como: tarea.como, cadaCuanto: tarea.cadaCuanto, unidad: tarea.unidad,
                    pagina: tarea.pagina, confianza: tarea.confianza, confirmada: valor ?? false, texto: tarea.texto,
                  )),
            );
          },
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(t.cancelar)),
        BotonPrincipal(texto: t.guardarTareas, alPulsar: _guardar, cargando: _guardando),
      ],
    );
  }
}

/// S3: consulta determinista al borrador, con citas `I-` y aviso de no aprobado.
class _DialogoDeConsulta extends ConsumerStatefulWidget {
  const _DialogoDeConsulta({required this.ingestaId});
  final int ingestaId;

  @override
  ConsumerState<_DialogoDeConsulta> createState() => _EstadoDialogoDeConsulta();
}

class _EstadoDialogoDeConsulta extends ConsumerState<_DialogoDeConsulta> {
  final _pregunta = TextEditingController();
  ConsultaBorrador? _respuesta;
  bool _buscando = false;

  @override
  void dispose() {
    _pregunta.dispose();
    super.dispose();
  }

  Future<void> _consultar() async {
    setState(() => _buscando = true);
    try {
      final respuesta = await ref.read(repositorioApiProvider).consultarBorrador(widget.ingestaId, _pregunta.text.trim());
      if (mounted) setState(() => _respuesta = respuesta);
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(Textos.of(context).errorGuardar)));
    } finally {
      if (mounted) setState(() => _buscando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final ancho = (MediaQuery.sizeOf(context).width - 80).clamp(160.0, 360.0);
    return AlertDialog(
      title: Text(t.consultarBorrador),
      content: SizedBox(
        width: ancho,
        child: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
          Text(t.respuestaNoAprobada, style: Theme.of(context).textTheme.bodyMedium),
          const SizedBox(height: Tokens.e3),
          CampoDeTexto(etiqueta: t.preguntaBorrador, controlador: _pregunta, habilitado: !_buscando),
          const SizedBox(height: Tokens.e3),
          BotonPrincipal(texto: t.consultar, alPulsar: _consultar, cargando: _buscando),
          if (_respuesta != null) ...[
            const SizedBox(height: Tokens.e3),
            Text(_respuesta!.respuesta, style: Theme.of(context).textTheme.bodyLarge),
            if (_respuesta!.citas.isNotEmpty)
              Text(_respuesta!.citas.join(' · '), style: Theme.of(context).textTheme.bodyMedium),
          ],
          ]),
        ),
      ),
      actions: [TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(t.cancelar))],
    );
  }
}

/// Fila de bandeja con acciones. En pantallas angostas (320 dp con texto al 200 %) las acciones
/// no caben como `trailing` del ListTile: pasan debajo del texto y se envuelven.
ListTile _filaDeBandeja(BuildContext context,
    {required Widget titulo, required Widget subtitulo, required List<Widget> acciones}) {
  final angosto = MediaQuery.sizeOf(context).width < 480;
  return ListTile(
    title: titulo,
    subtitle: angosto
        ? Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            subtitulo,
            const SizedBox(height: Tokens.e1),
            Wrap(children: acciones),
          ])
        : subtitulo,
    trailing: angosto ? null : FittedBox(child: Row(children: acciones)),
    isThreeLine: angosto,
  );
}

/// Lista de fuentes pedidas por R-01; el contenido se consulta antes de aprobarlo.
class _BandejaDeIngestas extends ConsumerWidget {
  const _BandejaDeIngestas();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    return ref.watch(ingestasProvider).when(
      data: (ingestas) {
        if (ingestas.isEmpty) return const SizedBox.shrink();
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(Tokens.e3),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text(t.ingestasParaRevisar, style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: Tokens.e2),
              for (final ingesta in ingestas)
                _filaDeBandeja(
                  context,
                  titulo: Text('${ingesta.marca} ${ingesta.modelo}'),
                  subtitulo: Text('${ingesta.url} · ${ingesta.estado.replaceAll('_', ' ')}'),
                  acciones: [
                    IconButton(
                      icon: const Icon(Icons.visibility_outlined),
                      tooltip: t.verIngesta,
                      onPressed: () => showDialog<void>(
                        context: context,
                        builder: (_) => AlertDialog(
                          title: Text(t.verIngesta),
                          content: SingleChildScrollView(
                            child: FutureBuilder<IngestaItem>(
                              future: ref.read(repositorioApiProvider).vistaPreviaIngesta(ingesta.id),
                              builder: (_, instantanea) => instantanea.hasData
                                  ? Text(instantanea.data!.markdown)
                                  : Text(ingesta.estado.replaceAll('_', ' ')),
                            ),
                          ),
                        ),
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.fact_check_outlined),
                      tooltip: t.verTareas,
                      onPressed: () async {
                        final tareas = await ref.read(repositorioApiProvider).tareasDeIngesta(ingesta.id);
                        if (!context.mounted) return;
                        await showDialog<void>(
                          context: context,
                          builder: (_) => _DialogoDeTareas(ingestaId: ingesta.id, tareas: tareas),
                        );
                      },
                    ),
                    IconButton(
                      icon: const Icon(Icons.chat_bubble_outline),
                      tooltip: t.consultarBorrador,
                      onPressed: () => showDialog<void>(
                        context: context,
                        builder: (_) => _DialogoDeConsulta(ingestaId: ingesta.id),
                      ),
                    ),
                  ],
                ),
            ]),
          ),
        );
      },
      loading: () => const SizedBox.shrink(),
      error: (_, _) => const SizedBox.shrink(),
    );
  }
}

/// F3: bandeja de Manuales pendientes. Sin nuevo destino en la barra: vive en el catálogo de R-01.
class _BandejaDeManuales extends ConsumerWidget {
  const _BandejaDeManuales();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    Future<void> decidir(int id, bool aprobar) async {
      await ref.read(repositorioApiProvider).decidirManual(id, aprobar: aprobar);
      if (context.mounted) ref.invalidate(manualesProvider);
    }

    return ref.watch(manualesProvider).when(
      data: (manuales) {
        final pendientes = manuales.where((m) => !m.aprobado).toList();
        if (pendientes.isEmpty) return const SizedBox.shrink();
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(Tokens.e3),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text(t.manualesParaRevisar, style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: Tokens.e2),
              for (final manual in pendientes)
                _filaDeBandeja(
                  context,
                  titulo: Text('${manual.fuente} · ${manual.marca} ${manual.modelo}'),
                  subtitulo: Text(manual.url),
                  acciones: [
                    IconButton(
                      icon: const Icon(Icons.visibility_outlined),
                      tooltip: t.verManual,
                      onPressed: () => showDialog<void>(
                        context: context,
                        builder: (_) => AlertDialog(
                          title: Text(t.verManual),
                          content: SingleChildScrollView(child: Text(manual.markdown)),
                        ),
                      ),
                    ),
                    TextButton(onPressed: () => decidir(manual.id, false), child: Text(t.rechazar)),
                    TextButton(onPressed: () => decidir(manual.id, true), child: Text(t.aprobar)),
                  ],
                ),
            ]),
          ),
        );
      },
      loading: () => const SizedBox.shrink(),
      error: (_, _) => const SizedBox.shrink(),
    );
  }
}

/// RF-23 / ADR 0034 (P-27): una sola pantalla de catálogo para Componentes y Repuestos,
/// más las bandejas de conocimiento que R-01 revisa. R-01 administra; R-04 solo consulta.
class PantallaComponentes extends ConsumerStatefulWidget {
  const PantallaComponentes({super.key});

  @override
  ConsumerState<PantallaComponentes> createState() => _EstadoComponentes();
}

class _EstadoComponentes extends ConsumerState<PantallaComponentes> {
  int _pestana = 0;
  int? _desactivandoId;
  bool _formulario = false;
  bool _enviando = false;
  int? _editando;
  final _nombre = TextEditingController();
  final _tipo = TextEditingController();
  final _fuente = TextEditingController();

  bool get _esRepuesto => _pestana == 1;
  FutureProvider<List<ComponenteItem>> get _catalogo => _esRepuesto ? repuestosProvider : componentesProvider;

  @override
  void dispose() {
    _nombre.dispose();
    _tipo.dispose();
    _fuente.dispose();
    super.dispose();
  }

  void _abrirFormulario([ComponenteItem? item]) {
    _editando = item?.id;
    _nombre.text = item?.nombre ?? '';
    _tipo.text = item?.tipo ?? '';
    _fuente.text = item?.fuente ?? '';
    setState(() => _formulario = true);
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    if (_nombre.text.trim().isEmpty || _tipo.text.trim().isEmpty) return;
    setState(() => _enviando = true);
    final repo = ref.read(repositorioApiProvider);
    try {
      if (_esRepuesto) {
        if (_editando == null) {
          await repo.crearRepuesto(nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim());
        } else {
          await repo.editarRepuesto(_editando!, nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim());
        }
      } else {
        if (_editando == null) {
          await repo.crearComponente(nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim());
        } else {
          await repo.editarComponente(_editando!, nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim());
        }
      }
      ref.invalidate(_catalogo);
      if (!mounted) return;
      setState(() {
        _formulario = false;
        _enviando = false;
        _editando = null;
      });
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }

  Future<void> _desactivar(ComponenteItem item) async {
    final t = Textos.of(context);
    final esRepuesto = _esRepuesto;
    final confirmado = await mostrarConfirmacion(
      context,
      titulo: t.desactivarComponenteTitulo(item.nombre),
      resumen: [item.tipo, if (item.fuente.isNotEmpty) item.fuente],
      consecuencia: t.desactivarComponenteConsecuencia,
      confirmar: t.desactivarComponente,
      destructivo: true,
    );
    if (!confirmado || !mounted) return;
    setState(() => _desactivandoId = item.id);
    final repo = ref.read(repositorioApiProvider);
    try {
      if (esRepuesto) {
        await repo.desactivarRepuesto(item.id);
      } else {
        await repo.desactivarComponente(item.id);
      }
      ref.invalidate(_catalogo);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.guardado)));
    } on SesionVencida {
      // El diálogo global de reautenticación ya lo explica; no se duplica con un snackbar.
      return;
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    } finally {
      if (mounted) setState(() => _desactivandoId = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esAdmin = ref.watch(sesionProvider).rol == Rol.r01;
    if (_formulario) {
      return PlantillaDeFormulario(
        enviando: _enviando,
        accion: _editando == null ? (_esRepuesto ? t.crearRepuesto : t.crearComponente) : t.guardar,
        alEnviar: _guardar,
        alCancelar: () => setState(() => _formulario = false),
        campos: [
          CampoDeTexto(etiqueta: t.nombreComponente, controlador: _nombre, habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.tipo, controlador: _tipo, habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.fuente, controlador: _fuente, habilitado: !_enviando),
        ],
      );
    }
    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (esAdmin) const _FormularioDeIngesta(),
          if (esAdmin) const _BandejaDeIngestas(),
          if (esAdmin) const _BandejaDeManuales(),
          Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: ControlSegmentado<int>(
              opciones: [OpcionSegmentada(0, t.tituloComponentes), OpcionSegmentada(1, t.tituloRepuestos)],
              seleccion: _pestana,
              alCambiar: (v) => setState(() {
                _pestana = v;
                _formulario = false;
              }),
            ),
          ),
          PlantillaDeLista(
            physics: const NeverScrollableScrollPhysics(),
            estado: estadoDesdeAsync(ref.watch(_catalogo)),
            mensajeVacio: t.sinComponentes,
            iconoVacio: Icons.settings_outlined,
            alReintentar: () => ref.invalidate(_catalogo),
            constructor: (items) => Padding(
              padding: const EdgeInsets.all(Tokens.margenLateral),
              child: Column(
                children: [
                  for (final item in items)
                    Padding(
                      padding: const EdgeInsets.only(bottom: Tokens.e3),
                      child: TarjetaDeComponente(
                        componente: item,
                        alEditar: esAdmin ? () => _abrirFormulario(item) : null,
                        alDesactivar: esAdmin ? () => _desactivar(item) : null,
                        desactivando: _desactivandoId == item.id,
                      ),
                    ),
                ],
              ),
            ),
          ),
          if (esAdmin)
            SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.all(Tokens.margenLateral),
                child: BotonPrincipal(
                  texto: _esRepuesto ? t.crearRepuesto : t.crearComponente,
                  alPulsar: () => _abrirFormulario(),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
