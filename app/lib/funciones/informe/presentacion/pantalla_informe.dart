import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../datos/informe_providers.dart';

/// RF-22: el informe Markdown se genera en C-03 y se muestra/descarga desde la app (sin PDF en Flutter).
/// El técnico añade una nota (máx. 500 caracteres): se escribe en la bitácora y se vuelve a pedir el informe.
class PantallaInforme extends ConsumerStatefulWidget {
  const PantallaInforme({super.key, this.maquinaId});

  /// La Máquina desde la que se abrió, si se llegó desde su pantalla.
  final int? maquinaId;

  @override
  ConsumerState<PantallaInforme> createState() => _EstadoInforme();
}

class _EstadoInforme extends ConsumerState<PantallaInforme> {
  static const int maxNota = 500;
  late int? _maquinaId = widget.maquinaId;
  String? _maquinaNombre;
  String? _markdown;
  bool _cargando = false;
  bool _guardandoNota = false;
  final _nota = TextEditingController();

  @override
  void dispose() {
    _nota.dispose();
    super.dispose();
  }

  Future<bool> _descargar({bool avisar = true}) async {
    final t = Textos.of(context);
    final contexto = context;
    setState(() => _cargando = true);
    try {
      final texto = await ref.read(descargarInformeProvider)(_maquinaId!);
      if (!mounted) return true;
      setState(() => _markdown = texto);
      return true;
    } on ErrorDelServidor catch (e) {
      if (avisar && contexto.mounted) ScaffoldMessenger.of(contexto).showSnackBar(SnackBar(content: Text(e.detalle)));
      return false;
    } catch (_) {
      if (avisar && contexto.mounted) ScaffoldMessenger.of(contexto).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
      return false;
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  Future<void> _guardarNota() async {
    final t = Textos.of(context);
    final contexto = context;
    final nota = _nota.text.trim();
    if (_maquinaId == null || nota.isEmpty || nota.length > maxNota) return;
    setState(() => _guardandoNota = true);
    try {
      await ref.read(agregarNotaAlInformeProvider)(maquina: _maquinaId!, nota: nota);
    } catch (e) {
      if (contexto.mounted) {
        final detalle = e is ErrorDelServidor && e.detalle.isNotEmpty ? e.detalle : t.errorGuardar;
        ScaffoldMessenger.of(contexto).showSnackBar(SnackBar(content: Text(detalle)));
      }
      return;
    } finally {
      if (mounted) setState(() => _guardandoNota = false);
    }
    if (!mounted) return;
    // La nota ya quedó escrita: se limpia ANTES de pedir el informe para que un fallo de
    // actualización no invite a reenviarla y duplicarla.
    _nota.clear();
    final actualizado = await _descargar(avisar: false);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(actualizado ? t.guardado : t.notaGuardadaSinActualizar)),
    );
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final maquinasAsync = ref.watch(panelProvider);
    final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];
    _maquinaNombre ??= maquinasAsync.value?.where((m) => m.id == _maquinaId).firstOrNull?.nombre;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(Tokens.margenLateral),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            SelectorDeMaquina(
              maquinas: nombres,
              seleccion: _maquinaNombre,
              alElegir: (nombre) {
                final elegida = maquinasAsync.value?.where((m) => m.nombre == nombre).firstOrNull;
                setState(() {
                  _maquinaNombre = nombre;
                  _maquinaId = elegida?.id;
                  _markdown = null;
                });
              },
            ),
            const SizedBox(height: Tokens.e4),
            BotonPrincipal(
              texto: t.descargarInforme,
              cargando: _cargando,
              alPulsar: _maquinaId == null ? null : _descargar,
            ),
            const SizedBox(height: Tokens.e6),
            CampoDeTexto(
              etiqueta: t.notaTecnica,
              controlador: _nota,
              ayuda: _maquinaId == null ? t.eligeMaquinaParaNota : t.maximoCaracteres(maxNota),
              maxCaracteres: maxNota,
              maxLineas: 4,
              habilitado: !_guardandoNota,
              alCambiar: (_) => setState(() {}),
            ),
            const SizedBox(height: Tokens.e4),
            BotonPrincipal(
              texto: t.guardarNota,
              cargando: _guardandoNota,
              alPulsar: (_maquinaId == null || _nota.text.trim().isEmpty) ? null : _guardarNota,
            ),
            const SizedBox(height: Tokens.e4),
            _markdown == null
                ? Padding(
                    padding: const EdgeInsets.symmetric(vertical: Tokens.e6),
                    child: Text(t.sinInforme, textAlign: TextAlign.center),
                  )
                : SelectableText(_markdown!, style: Theme.of(context).textTheme.bodyMedium),
          ]),
    );
  }
}
