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
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../datos/bitacora_providers.dart';

/// RF-20: el Técnico escribe entradas técnicas por Máquina y lee la de esa Máquina;
/// R-01 además lee la Bitácora de auditoría completa de su PYME.
class PantallaBitacora extends ConsumerStatefulWidget {
  const PantallaBitacora({super.key});

  @override
  ConsumerState<PantallaBitacora> createState() => _EstadoBitacora();
}

class _EstadoBitacora extends ConsumerState<PantallaBitacora> {
  static const _tipos = <String?>[
    null, 'nota_tecnica', 'cierre_paro', 'correccion_paro', 'decision_borrador', 'agente', 'sistema',
  ];

  int? _maquinaId;
  String? _maquinaNombre;
  String? _tipo;
  final _accion = TextEditingController();
  bool _enviando = false;

  @override
  void dispose() {
    _accion.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    final maquina = _maquinaId;
    if (maquina == null || _accion.text.trim().isEmpty) return;
    setState(() => _enviando = true);
    try {
      await ref.read(repositorioApiProvider).escribirBitacora(maquina: maquina, accion: _accion.text.trim());
      if (!mounted) return;
      _accion.clear();
      ref.invalidate(bitacoraProvider((maquinaId: _maquinaId, tipo: _tipo)));
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.guardado)));
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text(e.detalle.isEmpty ? t.errorGuardar : e.detalle),
      ));
    } catch (_) {
      if (!mounted) return;
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }

  String _etiquetaTipo(Textos t, String? tipo) =>
      tipo == null ? t.todasLasEntradas : etiquetaDeTipoDeBitacora(t, tipo);

  Widget _filtros(Textos t) => SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral, vertical: Tokens.e2),
        child: Row(children: [
          for (final tipo in _tipos)
            Padding(
              padding: const EdgeInsets.only(right: Tokens.e2),
              child: ChoiceChip(
                label: Text(_etiquetaTipo(t, tipo)),
                selected: _tipo == tipo,
                onSelected: (_) => setState(() => _tipo = tipo),
              ),
            ),
        ]),
      );

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esAdmin = ref.watch(sesionProvider).rol == Rol.r01;
    final maquinasAsync = ref.watch(panelProvider);
    final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];
    final filtro = (maquinaId: _maquinaId, tipo: _tipo);
    final puedeLeer = esAdmin || _maquinaId != null;
    final entradasAsync = puedeLeer
        ? ref.watch(bitacoraProvider(filtro))
        : const AsyncData(<EntradaBitacoraItem>[]);
    final puedeEscribir = _maquinaId != null && _accion.text.trim().isNotEmpty;

    final selector = Padding(
      padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.margenLateral, Tokens.margenLateral, 0),
      child: SelectorDeMaquina(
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
    );

    // El compositor queda fijo abajo; selector, filtros y entradas se desplazan juntos
    // y solo se construyen las filas visibles. Con el teclado abierto no hay desborde:
    // la lista se encoge y sigue siendo alcanzable.
    return Column(children: [
      Expanded(
        child: ListaPerezosa<EntradaBitacoraItem>(
          estado: puedeLeer ? estadoDesdeAsync(entradasAsync) : Vacio<List<EntradaBitacoraItem>>(),
          mensajeVacio: puedeLeer ? t.sinBitacora : t.eligeMaquinaBitacora,
          iconoVacio: puedeLeer ? Icons.history_toggle_off_outlined : Icons.precision_manufacturing_outlined,
          alReintentar: puedeLeer ? () => ref.invalidate(bitacoraProvider(filtro)) : null,
          padding: const EdgeInsets.all(Tokens.margenLateral),
          encabezado: [selector, if (esAdmin) _filtros(t)],
          itemBuilder: (context, e) => FilaDeBitacora(entrada: e),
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
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            CampoDeTexto(
              etiqueta: t.accion,
              controlador: _accion,
              maxCaracteres: 500,
              maxLineas: 3,
              habilitado: !_enviando,
              alCambiar: (_) => setState(() {}),
            ),
            const SizedBox(height: Tokens.e4),
            BotonPrincipal(
              texto: t.escribirBitacora,
              cargando: _enviando,
              alPulsar: puedeEscribir ? _guardar : null,
            ),
          ]),
        ),
      ),
    ]);
  }
}
