import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../maquinas/presentacion/pantalla_maquinas.dart';

/// RF-22: el informe Markdown se genera en C-03 y se muestra/descarga desde la app (sin PDF en Flutter).
/// El técnico añade una nota (máx. 500 caracteres): se escribe en la bitácora y se vuelve a pedir el informe.
class PantallaInforme extends ConsumerStatefulWidget {
  const PantallaInforme({super.key});

  @override
  ConsumerState<PantallaInforme> createState() => _EstadoInforme();
}

class _EstadoInforme extends ConsumerState<PantallaInforme> {
  static const int maxNota = 500;
  int? _maquinaId;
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

  Future<void> _descargar() async {
    final t = Textos.of(context);
    final contexto = context;
    setState(() => _cargando = true);
    try {
      final texto = await ref.read(repositorioApiProvider).informe(_maquinaId!);
      if (!mounted) return;
      setState(() => _markdown = texto);
    } on ErrorDelServidor catch (e) {
      if (contexto.mounted) ScaffoldMessenger.of(contexto).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (contexto.mounted) ScaffoldMessenger.of(contexto).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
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
      final repo = ref.read(repositorioApiProvider);
      await repo.escribirBitacora(maquina: _maquinaId!, accion: nota);
      final texto = await repo.informe(_maquinaId!);
      if (!mounted) return;
      setState(() {
        _markdown = texto;
        _nota.clear();
      });
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.guardado)));
    } catch (e) {
      if (contexto.mounted) {
        final detalle = e is ErrorDelServidor && e.detalle.isNotEmpty ? e.detalle : t.errorGuardar;
        ScaffoldMessenger.of(contexto).showSnackBar(SnackBar(content: Text(detalle)));
      }
    } finally {
      if (mounted) setState(() => _guardandoNota = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final maquinasAsync = ref.watch(panelProvider);
    final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];

    return Padding(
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
          ayuda: t.maximoCaracteres(maxNota),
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
        Expanded(
          child: _markdown == null
              ? Center(child: Text(t.sinInforme, textAlign: TextAlign.center))
              : SingleChildScrollView(
                  child: SelectableText(_markdown!, style: Theme.of(context).textTheme.bodyMedium),
                ),
        ),
      ]),
    );
  }
}
