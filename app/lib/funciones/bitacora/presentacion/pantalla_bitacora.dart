import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../datos/bitacora_providers.dart';

/// RF-20: el Técnico escribe entradas técnicas por Máquina y lee la de esa Máquina;
/// R-04 además lee la Bitácora de auditoría completa de su PYME.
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

  @override
  void dispose() {
    _accion.dispose();
    super.dispose();
  }

  /// Guarda la entrada. Devuelve `null` si salió bien o el mensaje que se muestra junto al campo.
  Future<String?> _guardar() async {
    final t = Textos.of(context);
    final maquina = _maquinaId;
    if (maquina == null || _accion.text.trim().isEmpty) return null;
    try {
      await ref.read(escribirBitacoraProvider)(maquina: maquina, accion: _accion.text.trim());
      if (!mounted) return null;
      _accion.clear();
      ref.invalidate(bitacoraProvider((maquinaId: _maquinaId, tipo: _tipo)));
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.guardado)));
      return null;
    } on ErrorDelServidor catch (e) {
      return e.detalle.isEmpty ? t.errorGuardar : e.detalle;
    } catch (_) {
      return t.errorGuardar;
    }
  }

  void _abrirHoja() => showModalBottomSheet<void>(
        context: context,
        isScrollControlled: true,
        useSafeArea: true,
        builder: (hoja) => SingleChildScrollView(
          padding: EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.margenLateral, Tokens.margenLateral,
              Tokens.margenLateral + MediaQuery.viewInsetsOf(hoja).bottom),
          child: _Compositor(
            accion: _accion,
            hayMaquina: _maquinaId != null,
            alGuardar: _guardar,
            alTerminar: () => Navigator.of(hoja).pop(),
          ),
        ),
      );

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
    final maquinasAsync = ref.watch(panelProvider);
    final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];
    final filtro = (maquinaId: _maquinaId, tipo: _tipo);
    final entradasAsync = ref.watch(bitacoraProvider(filtro));
    // DT-134: con letra grande el formulario fijo dejaba una línea de historial.
    final enHoja = MediaQuery.textScalerOf(context).scale(14) > 14 * 1.3;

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

    // El compositor queda fijo abajo (o tras un botón con letra grande); selector, filtros y
    // entradas se desplazan juntos y solo se construyen las filas visibles.
    return Column(children: [
      Expanded(
        child: ListaPerezosa<EntradaBitacoraItem>(
          estado: estadoDesdeAsync(entradasAsync),
          mensajeVacio: t.sinBitacora,
          iconoVacio: Icons.history_toggle_off_outlined,
          alReintentar: () => ref.invalidate(bitacoraProvider(filtro)),
          padding: const EdgeInsets.all(Tokens.margenLateral),
          encabezado: [selector, _filtros(t)],
          itemBuilder: (context, e) => FilaDeBitacora(entrada: e),
        ),
      ),
      SafeArea(
        top: false,
        child: Container(
          width: double.infinity,
          decoration: BoxDecoration(
            color: Theme.of(context).colorScheme.surfaceContainerLowest,
            border: Border(top: BorderSide(color: Theme.of(context).colorScheme.outline)),
          ),
          padding: EdgeInsets.all(enHoja ? Tokens.e2 : Tokens.margenLateral),
          child: enHoja
              ? BotonPrincipal(texto: t.escribirBitacora, alPulsar: _abrirHoja)
              : _Compositor(accion: _accion, hayMaquina: _maquinaId != null, alGuardar: _guardar),
        ),
      ),
    ]);
  }
}

/// Campo y botón de una entrada técnica: fijo bajo la lista o dentro de una hoja.
class _Compositor extends StatefulWidget {
  const _Compositor({required this.accion, required this.hayMaquina, required this.alGuardar, this.alTerminar});
  final TextEditingController accion;
  final bool hayMaquina;
  final Future<String?> Function() alGuardar;
  final VoidCallback? alTerminar;

  @override
  State<_Compositor> createState() => _EstadoCompositor();
}

class _EstadoCompositor extends State<_Compositor> {
  bool _enviando = false;
  String? _error;

  Future<void> _enviar() async {
    setState(() {
      _enviando = true;
      _error = null;
    });
    final error = await widget.alGuardar();
    if (!mounted) return;
    setState(() {
      _enviando = false;
      _error = error;
    });
    if (error == null) widget.alTerminar?.call();
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return ListenableBuilder(
      listenable: widget.accion,
      builder: (context, _) => Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        CampoDeTexto(
          etiqueta: t.accion,
          controlador: widget.accion,
          error: _error,
          maxCaracteres: 500,
          maxLineas: 3,
          habilitado: !_enviando,
          ayuda: widget.hayMaquina ? null : t.bitacoraElegirMaquina,
        ),
        const SizedBox(height: Tokens.e4),
        BotonPrincipal(
          texto: t.escribirBitacora,
          cargando: _enviando,
          alPulsar: widget.hayMaquina && widget.accion.text.trim().isNotEmpty ? _enviar : null,
        ),
      ]),
    );
  }
}
