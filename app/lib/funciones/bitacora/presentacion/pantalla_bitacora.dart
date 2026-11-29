import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart' show PlantillaDeLista;
import '../../maquinas/presentacion/pantalla_maquinas.dart';

final bitacoraProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).bitacora());

/// RF-20: el Técnico escribe entradas técnicas por Máquina; R-01 además lee la Bitácora de auditoría.
class PantallaBitacora extends ConsumerStatefulWidget {
  const PantallaBitacora({super.key});

  @override
  ConsumerState<PantallaBitacora> createState() => _EstadoBitacora();
}

class _EstadoBitacora extends ConsumerState<PantallaBitacora> {
  int? _maquinaId;
  String? _maquinaNombre;
  final _accion = TextEditingController();
  bool _enviando = false;

  @override
  void dispose() {
    _accion.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    if (_maquinaId == null || _accion.text.trim().isEmpty) return;
    setState(() => _enviando = true);
    try {
      await ref.read(repositorioApiProvider).escribirBitacora(maquina: _maquinaId!, accion: _accion.text.trim());
      if (!mounted) return;
      _accion.clear();
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.guardado)));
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

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esAdmin = ref.watch(sesionProvider).rol == Rol.r01;
    final maquinasAsync = ref.watch(panelProvider);
    final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];

    return Column(children: [
      Expanded(
        child: PlantillaDeLista(
          estado: esAdmin
              ? estadoDesdeAsync(ref.watch(bitacoraProvider))
              : const Vacio<List<EntradaBitacoraItem>>(),
          mensajeVacio: t.sinBitacora,
          iconoVacio: Icons.history_toggle_off_outlined,
          alReintentar: esAdmin ? () => ref.invalidate(bitacoraProvider) : null,
          constructor: (entradas) => Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Column(children: [
              for (final e in entradas) Padding(padding: const EdgeInsets.only(bottom: Tokens.e3), child: FilaDeBitacora(entrada: e)),
            ]),
          ),
        ),
      ),
      SafeArea(
        top: false,
        child: Container(
          decoration: BoxDecoration(
            color: Theme.of(context).colorScheme.surfaceContainerLowest,
            border: Border(top: BorderSide(color: Theme.of(context).colorScheme.outline)),
          ),
          padding: const EdgeInsets.all(Tokens.margenLateral),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxHeight: 240),
            child: SingleChildScrollView(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                SelectorDeMaquina(
                  maquinas: nombres,
                  seleccion: _maquinaNombre,
                  alElegir: (nombre) {
                    final elegida = maquinasAsync.value?.where((m) => m.nombre == nombre).firstOrNull;
                    setState(() {
                      _maquinaNombre = nombre;
                      _maquinaId = elegida?.id;
                    });
                  },
                ),
                const SizedBox(height: Tokens.e4),
                CampoDeTexto(etiqueta: t.accion, controlador: _accion, habilitado: !_enviando),
                const SizedBox(height: Tokens.e4),
                BotonPrincipal(texto: t.escribirBitacora, alPulsar: _guardar, cargando: _enviando),
              ]),
            ),
          ),
        ),
      ),
    ]);
  }
}
