import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:uuid/uuid.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/red/cliente_api.dart' hide SinConexion;
import '../../../nucleo/reloj.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../datos/aviso_de_paro_local.dart';
import '../datos/cola_offline_providers.dart';
import '../datos/paros_locales.dart';
import '../datos/paros_notifier.dart';
import '../dominio/paro_local.dart';

/// P-04 · Registrar paro (ADR 0066): pantalla de detalle con una sola acción. Funciona sin conexión (RF-13).
class PantallaRegistrarParo extends ConsumerStatefulWidget {
  const PantallaRegistrarParo({super.key, this.maquinaId, this.planificado = false});

  /// Cuando se llega desde Mantenimiento: la Máquina y el tipo ya se saben.
  final int? maquinaId;
  final bool planificado;

  @override
  ConsumerState<PantallaRegistrarParo> createState() => _EstadoRegistrarParo();
}

class _EstadoRegistrarParo extends ConsumerState<PantallaRegistrarParo> {
  late int? _maquinaId = widget.maquinaId;
  bool _propuesta = false; // la máquina vino del último paro, no de la persona
  bool _eligio = false;
  late String _tipo = widget.planificado ? 'planificado' : 'no_planificado';
  String? _errorMaquina, _errorCausa, _errorGeneral;
  bool _enviando = false;

  /// El mismo UUID viaja al servidor o a la cola local: un timeout con reintento no duplica.
  final _uuid = const Uuid().v4();
  final _causa = TextEditingController();

  @override
  void dispose() {
    _causa.dispose();
    super.dispose();
  }

  List<ParoItem> get _delServidor => ref.read(parosProvider).value?.items ?? const <ParoItem>[];
  List<ParoLocal> get _locales => ref.read(parosPendientesProvider).value ?? const <ParoLocal>[];

  bool _tieneParoAbierto(int maquina) =>
      _delServidor.any((p) => p.maquinaId == maquina && p.fin == null) ||
      _locales.any((p) => p.maquinaId == maquina && p.abierto);

  String _nombreDe(Textos t, int id) =>
      ref.read(panelProvider).value?.where((m) => m.id == id).firstOrNull?.nombre ?? '${t.maquina} $id';

  /// Propone la máquina del paro más reciente. Se fija una sola vez, para que un refresco no la cambie
  /// bajo el dedo; nunca si la persona ya eligió o si esa máquina sigue detenida.
  void _proponerMaquina(List<ParoItem> paros, List<MaquinaPanel> maquinas) {
    if (_eligio || _maquinaId != null || paros.isEmpty) return;
    final ultima = paros.reduce((a, b) => b.inicio.isAfter(a.inicio) ? b : a).maquinaId;
    if (!maquinas.any((m) => m.id == ultima) || _tieneParoAbierto(ultima)) return;
    _maquinaId = ultima;
    _propuesta = true;
  }

  List<String> _causasRecientes(List<ParoItem> paros) {
    final ordenados = [...paros]..sort((a, b) => b.inicio.compareTo(a.inicio));
    return {for (final p in ordenados) p.causa.trim()}.where((c) => c.isNotEmpty).take(4).toList();
  }

  void _volver() => context.canPop() ? context.pop() : context.go('/paros');

  Future<void> _guardar() async {
    final t = Textos.of(context);
    final causa = _causa.text.trim();
    final maquina = _maquinaId;
    if (maquina == null || causa.isEmpty) {
      setState(() {
        _errorMaquina = maquina == null ? t.elegirMaquina : null;
        _errorCausa = causa.isEmpty ? t.causaObligatoria : null;
      });
      return;
    }
    if (_tieneParoAbierto(maquina)) {
      setState(() => _errorMaquina = t.yaHayParoAbierto(_nombreDe(t, maquina)));
      return;
    }

    setState(() => _enviando = true);
    // Una sola hora para el intento en línea y para la cola local: si la red falla a mitad,
    // el paro no se guarda con un inicio posterior al momento en que se capturó.
    final ahora = ref.read(relojProvider)();
    try {
      await ref.read(parosProvider.notifier).crear(
            maquina: maquina,
            inicio: ahora,
            tipo: _tipo,
            causa: causa,
            uuidCliente: _uuid,
          );
      if (mounted) _volver();
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      // El formulario NO se limpia: se conserva lo capturado y se marca el campo.
      setState(() {
        _enviando = false;
        _errorMaquina = e.mensajeDeCampo('maquina') ?? _errorMaquina;
        _errorCausa = e.mensajeDeCampo('causa');
        _errorGeneral = e.mensajeDeCampo('fin') ?? e.mensajeDeCampo('inicio');
      });
      if (e.detalle.isNotEmpty) _avisar(e.detalle);
    } on FalloDeRed {
      // Sin red (o timeout): no se pierde el paro; se guarda en el teléfono con la misma hora y UUID.
      await _guardarEnElTelefono(t, maquina, ahora);
    } catch (_) {
      if (!mounted) return;
      setState(() => _enviando = false);
      _avisar(t.errorGuardar);
    }
  }

  void _avisar(String mensaje) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mensaje)));

  Future<void> _guardarEnElTelefono(Textos t, int maquina, DateTime ahora) async {
    try {
      final guardado = await ref.read(parosLocalesProvider).registrar(
            maquinaId: maquina,
            tipo: _tipo == 'planificado' ? TipoDeParo.planificado : TipoDeParo.noPlanificado,
            causa: _causa.text.trim(),
            inicio: ahora,
            uuid: _uuid,
          );
      if (!mounted) return;
      if (!guardado) {
        setState(() => _enviando = false);
        _avisar(t.colaOfflineNoDisponibleEnWeb);
        return;
      }
      ref.read(avisoDeParoLocalProvider.notifier).mostrar(t.paroGuardadoLocal);
      _volver();
    } catch (_) {
      if (!mounted) return;
      setState(() => _enviando = false);
      _avisar(t.errorGuardar);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final maquinas = ref.watch(panelProvider).value ?? const <MaquinaPanel>[];
    final paros = ref.watch(parosProvider).value?.items ?? const <ParoItem>[];
    ref.watch(parosPendientesProvider);
    _proponerMaquina(paros, maquinas);
    final seleccion = maquinas.where((m) => m.id == _maquinaId).firstOrNull?.nombre;
    final causas = _causasRecientes(paros);

    return PlantillaDeFormulario(
      planta: true,
      enviando: _enviando,
      error: _errorGeneral,
      accion: t.registrarParo,
      alEnviar: _guardar,
      alCancelar: _volver,
      campos: [
        Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          SelectorDeMaquina(
            maquinas: maquinas.map((m) => m.nombre).toList(),
            seleccion: seleccion,
            error: _errorMaquina,
            alElegir: (nombre) {
              final elegida = maquinas.where((m) => m.nombre == nombre).firstOrNull;
              setState(() {
                _eligio = true;
                _propuesta = false;
                _maquinaId = elegida?.id;
                _errorMaquina = elegida != null && _tieneParoAbierto(elegida.id) ? t.yaHayParoAbierto(nombre) : null;
              });
            },
          ),
          if (_propuesta && seleccion != null) Text(t.maquinaDelUltimoParo, style: Theme.of(context).textTheme.bodyMedium),
        ]),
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
        if (causas.isNotEmpty)
          SugerenciasDeCausa(
            causas: causas,
            alElegir: _enviando
                ? null
                : (causa) => setState(() {
                      _causa.text = causa;
                      _errorCausa = null;
                    }),
          ),
      ],
    );
  }
}
