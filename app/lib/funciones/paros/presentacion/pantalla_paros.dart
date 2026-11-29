import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/presentacion/pantalla_maquinas.dart';

final parosProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).paros());

/// P3 · Paros: listado del historial y registro en línea. La acción de planta usa unbotón de 56 dp (DESIGN §5).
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
  String? _errorMaquina;
  bool _enviando = false;
  int? _cerrando;
  final _causa = TextEditingController();

  @override
  void dispose() {
    _causa.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    final causa = _causa.text.trim();
    if (_maquinaId == null || causa.isEmpty) {
      setState(() {
        _errorMaquina = _maquinaId == null ? t.elegirMaquina : null;
      });
      return;
    }
    setState(() => _enviando = true);
    try {
      await ref.read(repositorioApiProvider).crearParo(
            maquina: _maquinaId!, inicio: DateTime.now(), tipo: _tipo, causa: causa,
          );
      if (!mounted) return;
      ref.invalidate(parosProvider);
      setState(() {
        _formulario = false;
        _causa.clear();
        _maquinaId = null;
        _maquinaNombre = null;
        _enviando = false;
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

  /// RF-05: cierra un paro abierto. La hora de fin va precargada con «ahora» y siempre se confirma (DESIGN §8, P-05).
  Future<void> _cerrar(ParoItem paro) async {
    final t = Textos.of(context);
    final fin = DateTime.now();
    final nombre = (ref.read(panelProvider).value ?? const <MaquinaPanel>[])
            .where((m) => m.id == paro.maquinaId)
            .map((m) => m.nombre)
            .firstOrNull ??
        '${t.maquina} ${paro.maquinaId}';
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
      await ref.read(repositorioApiProvider).cerrarParo(paro.id, fin);
      if (!mounted) return;
      ref.invalidate(parosProvider);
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
    if (_formulario) {
      final maquinasAsync = ref.watch(panelProvider);
      final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];
      return PlantillaDeFormulario(
        planta: true,
        enviando: _enviando,
        accion: t.registrarParo,
        alEnviar: _guardar,
        alCancelar: () => setState(() => _formulario = false),
        campos: [
          SelectorDeMaquina(
            maquinas: nombres,
            seleccion: _maquinaNombre,
            error: _errorMaquina,
            alElegir: (nombre) {
              final elegida = maquinasAsync.value?.where((m) => m.nombre == nombre).firstOrNull;
              setState(() {
                _maquinaNombre = nombre;
                _maquinaId = elegida?.id;
                _errorMaquina = null;
              });
            },
          ),
          DropdownButtonFormField<String>(
            initialValue: _tipo,
            decoration: InputDecoration(labelText: t.tipo, floatingLabelBehavior: FloatingLabelBehavior.always),
            items: [
              DropdownMenuItem(value: 'no_planificado', child: Text(t.noPlanificado)),
              DropdownMenuItem(value: 'planificado', child: Text(t.planificado)),
            ],
            onChanged: _enviando ? null : (v) => setState(() => _tipo = v ?? 'no_planificado'),
          ),
          CampoDeTexto(etiqueta: t.causa, controlador: _causa, habilitado: !_enviando),
        ],
      );
    }

    return Column(children: [
      Expanded(
        child: PlantillaDeLista(
          estado: estadoDesdeAsync(ref.watch(parosProvider)),
          mensajeVacio: t.sinParos,
          iconoVacio: Icons.build_circle_outlined,
          alReintentar: () => ref.invalidate(parosProvider),
          constructor: (paros) => Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Column(children: [
              for (final p in paros)
                Padding(
                  padding: const EdgeInsets.only(bottom: Tokens.e3),
                  child: TarjetaDeParo(
                    paro: p,
                    alCerrar: p.fin == null && _cerrando == null ? () => _cerrar(p) : null,
                  ),
                ),
            ]),
          ),
        ),
      ),
      SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.margenLateral),
          child: BotonPrincipal(texto: t.registrarParo, planta: true, alPulsar: () => setState(() => _formulario = true)),
        ),
      ),
    ]);
  }
}
