import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../nucleo/red/cliente_api.dart' hide SinConexion;
import '../../../nucleo/reloj.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../datos/cola_offline_providers.dart';
import '../datos/paros_notifier.dart';
import '../datos/repositorio_local_provider.dart';
import '../dominio/paro_local.dart';
import '../dominio/registrar_paro.dart';
import '../dominio/sincronizador.dart';

/// P3 · Paros: historial en línea y cola offline visible (RF-13).
/// La acción de planta vive en una barra fija inferior de 56 dp; lo que no se pudo
/// enviar se guarda en el teléfono y se muestra con su estado, sin perderlo.
class PantallaParos extends ConsumerStatefulWidget {
  const PantallaParos({super.key});

  @override
  ConsumerState<PantallaParos> createState() => _EstadoPantallaParos();
}

class _EstadoPantallaParos extends ConsumerState<PantallaParos> {
  bool _formulario = false;
  int? _maquinaId;
  String? _maquinaNombre;
  String _tipo = 'no_planificado';
  String? _errorMaquina, _errorCausa, _errorGeneral;
  bool _enviando = false;
  int? _cerrando;
  String? _bannerLocal;
  bool _sincronizando = false;
  String? _progreso;
  /// UUID del paro en captura: el mismo viaja al servidor o a la cola local,
  /// así un timeout con reintento no duplica (el servidor es idempotente por UUID).
  String? _uuid;
  final _causa = TextEditingController();

  @override
  void dispose() {
    _causa.dispose();
    super.dispose();
  }

  List<ParoItem> get _abiertos =>
      (ref.read(parosProvider).value?.items ?? const <ParoItem>[]).where((p) => p.fin == null).toList();

  List<ParoLocal> get _abiertosLocales =>
      (ref.read(parosPendientesProvider).value ?? const <ParoLocal>[]).where((p) => p.abierto).toList();

  String _nombreDe(Map<int, String> nombres, Textos t, int id) => nombres[id] ?? '${t.maquina} $id';

  String _fecha(DateTime d, MaterialLocalizations m) {
    final local = d.toLocal();
    return '${m.formatShortDate(local)} · ${m.formatTimeOfDay(TimeOfDay.fromDateTime(local), alwaysUse24HourFormat: true)}';
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    final causa = _causa.text.trim();
    if (_maquinaId == null || causa.isEmpty) {
      setState(() {
        _errorMaquina = _maquinaId == null ? t.elegirMaquina : null;
        _errorCausa = causa.isEmpty ? t.causaObligatoria : null;
      });
      return;
    }
    final nombre = _maquinaNombre ?? '${t.maquina} $_maquinaId';
    if (_abiertos.any((p) => p.maquinaId == _maquinaId) || _abiertosLocales.any((p) => p.maquinaId == _maquinaId)) {
      setState(() => _errorMaquina = t.yaHayParoAbierto(nombre));
      return;
    }

    setState(() => _enviando = true);
    // Una sola hora para el intento en línea y para la cola local: si la red falla a mitad,
    // el paro no se guarda con un inicio posterior al momento en que se capturó.
    final ahora = ref.read(relojProvider)();
    try {
      await ref.read(parosProvider.notifier).crear(
            maquina: _maquinaId!,
            inicio: ahora,
            tipo: _tipo,
            causa: causa,
            uuidCliente: _uuid,
          );
      if (!mounted) return;
      setState(() {
        _formulario = false;
        _uuid = null;
        _causa.clear();
        _maquinaId = null;
        _maquinaNombre = null;
        _enviando = false;
        _errorCausa = null;
        _errorGeneral = null;
      });
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      // El formulario NO se limpia: se conserva lo capturado y se marca el campo.
      setState(() {
        _enviando = false;
        _errorMaquina = e.mensajeDeCampo('maquina') ?? _errorMaquina;
        _errorCausa = e.mensajeDeCampo('causa');
        _errorGeneral = e.mensajeDeCampo('fin') ?? e.mensajeDeCampo('inicio');
      });
      if (e.detalle.isNotEmpty) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
      }
    } on FalloDeRed {
      // Sin red (o timeout): no se pierde el paro; se guarda en el teléfono con la misma hora y UUID.
      await _guardarEnElTelefono(t, ahora);
    } catch (_) {
      if (!mounted) return;
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }

  Future<void> _guardarEnElTelefono(Textos t, DateTime ahora) async {
    final repo = await ref.read(repositorioLocalProvider.future);
    if (!mounted) return;
    if (repo == null) {
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.colaOfflineNoDisponibleEnWeb)));
      return;
    }
    try {
      await RegistrarParo(repo, ahora: () => ahora, generarUuid: () => _uuid ?? const Uuid().v4())(
        maquinaId: _maquinaId,
        tipo: _tipo == 'planificado' ? TipoDeParo.planificado : TipoDeParo.noPlanificado,
        causa: _causa.text.trim(),
        inicio: ahora,
      );
      ref.invalidate(parosPendientesProvider);
      if (!mounted) return;
      setState(() {
        _enviando = false;
        _formulario = false;
        _uuid = null;
        _bannerLocal = t.paroGuardadoLocal;
        _causa.clear();
        _maquinaId = null;
        _maquinaNombre = null;
        _errorMaquina = null;
        _errorCausa = null;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }

  Future<void> _sincronizar() async {
    if (_sincronizando) return;
    final t = Textos.of(context);
    final repo = await ref.read(repositorioLocalProvider.future);
    if (!mounted || repo == null) return;
    setState(() {
      _sincronizando = true;
      _progreso = null;
    });
    try {
      final resumen = await Sincronizador(repo, ref.read(enviadorDeParosProvider))
          .sincronizar(alAvanzar: (p) {
        if (mounted) setState(() => _progreso = t.enviandoNDeM(p.actual, p.total));
      });
      if (!mounted) return;
      ref.invalidate(parosPendientesProvider);
      ref.invalidate(parosProvider);
      if (resumen.enviados > 0) {
        setState(() => _bannerLocal = null);
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.paroEnviado)));
      } else if (resumen.conError > 0) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
      }
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    } finally {
      if (mounted) {
        setState(() {
          _sincronizando = false;
          _progreso = null;
        });
      }
    }
  }

  Future<void> _cerrarLocal(ParoLocal p) async {
    final t = Textos.of(context);
    final confirmado = await mostrarConfirmacion(
      context,
      titulo: t.cerrarParoTitulo,
      resumen: [p.causa, _fecha(p.inicio, MaterialLocalizations.of(context))],
      consecuencia: t.cerrarParoConsecuencia,
      confirmar: t.cerrarParo,
    );
    if (!confirmado || !mounted) return;
    final repo = await ref.read(repositorioLocalProvider.future);
    if (repo == null) return;
    try {
      await CerrarParoLocal(repo)(p.uuid);
      ref.invalidate(parosPendientesProvider);
    } on ErrorDeValidacion catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.mensaje)));
    }
  }

  /// RF-05: cierra un paro abierto del servidor. La hora de fin va precargada con «ahora» y siempre se confirma.
  Future<void> _revisar(ParoItem paro) async {
    try {
      await ref.read(parosProvider.notifier).revisar(paro.id);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mensajeHumano(e))));
    }
  }

  Future<void> _cerrar(ParoItem paro) async {
    final t = Textos.of(context);
    final fin = DateTime.now();
    final nombre = _nombreDe(
      {for (final m in ref.read(panelProvider).value ?? const <MaquinaPanel>[]) m.id: m.nombre}, t, paro.maquinaId);
    final confirmado = await mostrarConfirmacion(
      context,
      titulo: t.cerrarParoTitulo,
      resumen: [nombre, '${t.horaFin}: ${MaterialLocalizations.of(context).formatTimeOfDay(TimeOfDay.fromDateTime(fin))}'],
      consecuencia: t.cerrarParoConsecuencia,
      confirmar: t.cerrarParo,
    );
    if (!confirmado || !mounted) return;
    setState(() => _cerrando = paro.id);
    try {
      await ref.read(parosProvider.notifier).cerrar(paro.id, fin);
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorCerrarParo)));
    } finally {
      if (mounted) setState(() => _cerrando = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final nombres = {
      for (final m in ref.watch(panelProvider).value ?? const <MaquinaPanel>[]) m.id: m.nombre,
    };
    // Al volver la conexión, lo pendiente se envía solo (una vez por transición).
    ref.listen<bool>(conexionProvider, (antes, ahora) {
      if (ahora && antes == false) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (mounted) _sincronizar();
        });
      }
    });

    if (_formulario) {
      final maquinasAsync = ref.watch(panelProvider);
      final nombresLista = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];
      return PlantillaDeFormulario(
        planta: true,
        enviando: _enviando,
        error: _errorGeneral,
        accion: t.registrarParo,
        alEnviar: _guardar,
        alCancelar: () => setState(() => _formulario = false),
        campos: [
          SelectorDeMaquina(
            maquinas: nombresLista,
            seleccion: _maquinaNombre,
            error: _errorMaquina,
            alElegir: (nombre) {
              final elegida = maquinasAsync.value?.where((m) => m.nombre == nombre).firstOrNull;
              final yaAbierto = elegida != null &&
                  (_abiertos.any((p) => p.maquinaId == elegida.id) ||
                      _abiertosLocales.any((p) => p.maquinaId == elegida.id));
              setState(() {
                _maquinaNombre = nombre;
                _maquinaId = elegida?.id;
                _errorMaquina = yaAbierto ? t.yaHayParoAbierto(nombre) : null;
              });
            },
          ),
          ControlSegmentado<String>(
            opciones: [
              OpcionSegmentada('no_planificado', t.noPlanificado),
              OpcionSegmentada('planificado', t.planificado),
            ],
            seleccion: _tipo,
            alCambiar: (v) => setState(() => _tipo = v),
          ),
          CampoDeTexto(
            etiqueta: t.causa,
            controlador: _causa,
            habilitado: !_enviando,
            error: _errorCausa,
            maxCaracteres: maxCausaDeParo,
            alCambiar: (_) {
              if (_errorCausa != null) setState(() => _errorCausa = null);
            },
          ),
        ],
      );
    }

    final parosAsync = ref.watch(parosProvider);
    final pendientes = ref.watch(parosPendientesProvider).value ?? const <ParoLocal>[];
    final abierto = (parosAsync.value?.items ?? const <ParoItem>[]).where((p) => p.fin == null).firstOrNull;
    final material = MaterialLocalizations.of(context);
    final delServidor = _listaDelServidor(t, parosAsync, abierto, pendientes.isNotEmpty, nombres);

    return Column(children: [
      Expanded(
        child: _listaPaginada(
          t,
          parosAsync,
          encabezados: [
            // El paro abierto va primero y destacado, dentro de la lista: en 320 dp con texto
            // al 200 % una tarjeta fija fuera del desplazamiento desbordaba la pantalla.
            if (abierto != null)
              Padding(
                padding: const EdgeInsets.only(bottom: Tokens.e2),
                child: TarjetaDeParoAbierto(
                  paro: abierto,
                  maquina: _nombreDe(nombres, t, abierto.maquinaId),
                  alCerrar: _cerrando == null ? () => _cerrar(abierto) : null,
                ),
              ),
            if (_bannerLocal != null && pendientes.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(bottom: Tokens.e2),
                child: BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: _bannerLocal!),
              ),
            if (pendientes.isNotEmpty) _seccionPendientes(t, pendientes, nombres, material),
          ],
          avisos: delServidor.avisos,
          filas: delServidor.filas,
          nombres: nombres,
        ),
      ),
      Container(
        decoration: BoxDecoration(
          color: Theme.of(context).colorScheme.surfaceContainerLowest,
          border: Border(top: BorderSide(color: Theme.of(context).colorScheme.outlineVariant)),
        ),
        padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.e2, Tokens.margenLateral, Tokens.e2),
        child: SafeArea(
          top: false,
          child: BotonPrincipal(
            texto: t.registrarParo,
            planta: true,
            alPulsar: () => setState(() {
              _uuid = const Uuid().v4();
              _formulario = true;
            }),
          ),
        ),
      ),
    ]);
  }

  Widget _seccionPendientes(Textos t, List<ParoLocal> pendientes, Map<int, String> nombres, MaterialLocalizations m) {
    final esquema = Theme.of(context).colorScheme;
    return Container(
      margin: const EdgeInsets.only(bottom: Tokens.e3),
      padding: const EdgeInsets.all(Tokens.e3),
      decoration: BoxDecoration(
        color: esquema.surfaceContainerLow,
        border: Border.all(color: esquema.outline),
        borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [
          const Icon(Icons.schedule, size: 18),
          const SizedBox(width: Tokens.e1),
          Expanded(child: Text(t.pendientesDeEnvioTitulo, style: Theme.of(context).textTheme.titleSmall)),
          if (_sincronizando)
            Text(_progreso ?? t.pendientesDeEnvioTitulo, style: Theme.of(context).textTheme.bodyMedium)
          else
            TextButton(onPressed: _sincronizar, child: Text(t.enviarAhora)),
        ]),
        for (final p in pendientes) ...[
          const Divider(),
          Row(children: [
            Expanded(child: Text(p.causa, style: Theme.of(context).textTheme.titleSmall)),
            ChipDeEstado(
              estado: p.estado == EstadoDeEnvio.errorDeEnvio ? EstadoDeDominio.errorDeEnvio : EstadoDeDominio.pendienteDeEnvio,
            ),
          ]),
          Text('${_nombreDe(nombres, t, p.maquinaId)} · ${_fecha(p.inicio, m)}',
              style: Theme.of(context).textTheme.bodyMedium),
          if (p.ultimoError != null)
            Text(p.ultimoError!, style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: esquema.error)),
          if (p.abierto)
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(onPressed: () => _cerrarLocal(p), child: Text(t.cerrarParo)),
            ),
        ],
      ]),
    );
  }

  /// La lista del servidor en una sola lista perezosa: cabeceras fijas, avisos de estado,
  /// filas y el pie que dice cuántas faltan. Solo se construyen las filas visibles.
  Widget _listaPaginada(
    Textos t,
    AsyncValue<ListaDeParos> async, {
    required List<Widget> encabezados,
    required List<Widget> avisos,
    required List<ParoItem> filas,
    required Map<int, String> nombres,
  }) {
    final lista = async.value;
    final pie = lista == null
        ? null
        : PieDeListaPaginada(
            mostrados: lista.items.length,
            total: lista.total,
            cargando: lista.cargandoMas,
            error: lista.errorAlCargarMas,
            alCargarMas: () => ref.read(parosProvider.notifier).cargarMas(),
            alReintentar: () => ref.read(parosProvider.notifier).cargarMas(),
          );
    final fijos = [...encabezados, ...avisos];
    return ListView.builder(
      padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, 0, Tokens.margenLateral, Tokens.e4),
      itemCount: fijos.length + filas.length + (pie == null ? 0 : 1),
      itemBuilder: (context, i) {
        if (i < fijos.length) return fijos[i];
        final j = i - fijos.length;
        if (j >= filas.length) return pie!;
        final p = filas[j];
        return Padding(
          padding: const EdgeInsets.only(bottom: Tokens.e3),
          child: TarjetaDeParo(
            paro: p,
            nombreDeMaquina: _nombreDe(nombres, t, p.maquinaId),
            alCerrar: p.fin == null && _cerrando == null ? () => _cerrar(p) : null,
            alRevisar: p.requiereRevision && ref.watch(sesionProvider).rol == Rol.r01 ? () => _revisar(p) : null,
          ),
        );
      },
    );
  }

  /// Lo que la lista del servidor aporta: avisos fijos arriba y las filas que se pintan perezosas.
  ({List<Widget> avisos, List<ParoItem> filas}) _listaDelServidor(Textos t, AsyncValue<ListaDeParos> async,
      ParoItem? abierto, bool hayPendientes, Map<int, String> nombres) {
    switch (estadoDesdeAsync(async)) {
      case Cargando():
        return (
          avisos: const [BloqueEsqueleto(alto: 88), SizedBox(height: Tokens.e2), BloqueEsqueleto(alto: 88)],
          filas: const [],
        );
      case ErrorDePantalla(:final mensaje):
        return (
          avisos: [
            Row(children: [
              const Icon(Icons.error_outline, size: 18),
              const SizedBox(width: Tokens.e1),
              Expanded(child: Text(mensaje, style: Theme.of(context).textTheme.bodyMedium)),
              TextButton(onPressed: () => ref.read(parosProvider.notifier).refrescar(), child: Text(t.reintentar)),
            ]),
          ],
          filas: const [],
        );
      case SinConexion(:final guardados, :final actualizadoEn):
        // La caché de lectura conserva la lista paginada.
        final items = guardados?.items ?? const <ParoItem>[];
        return (
          avisos: [
            BannerDeDatosGuardados(actualizadoEn: actualizadoEn),
            const SizedBox(height: Tokens.e2),
            if (items.isEmpty)
              Text(t.sinDatosGuardados, style: Theme.of(context).textTheme.bodyMedium),
          ],
          filas: items.where((p) => p.id != abierto?.id).toList(),
        );
      case Vacio():
        return (avisos: [if (!hayPendientes) EstadoVacio(icono: Icons.build_circle_outlined, mensaje: t.sinParos)], filas: const []);
      case ConDatos(:final datos):
        return (avisos: const <Widget>[], filas: datos.items.where((p) => p.id != abierto?.id).toList());
    }
  }
}
