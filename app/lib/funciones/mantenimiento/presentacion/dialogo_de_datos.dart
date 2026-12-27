import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/validaciones.dart';
import '../../../ui/atomos/campo_de_texto.dart';
import '../datos/mantenimiento_providers.dart';

/// Los dos datos que mejoran la estimación: la fecha de compra y lo que cuesta una hora detenida.
class DialogoDeDatos extends ConsumerStatefulWidget {
  const DialogoDeDatos({super.key, required this.estimacion});
  final EstimacionItem estimacion;

  @override
  ConsumerState<DialogoDeDatos> createState() => _EstadoDialogo();
}

class _EstadoDialogo extends ConsumerState<DialogoDeDatos> {
  late final _fecha = TextEditingController(text: widget.estimacion.fechaCompra ?? '');
  late final _costo = TextEditingController(text: widget.estimacion.costoHoraParo?.toStringAsFixed(2) ?? '');
  String? _errorFecha, _errorCosto, _error;
  bool _enviando = false;

  @override
  void dispose() {
    _fecha.dispose();
    _costo.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    final fecha = _fecha.text.trim();
    final costo = leerMonto(_costo.text);
    setState(() {
      _errorFecha = fecha.isNotEmpty && !esFechaValida(fecha) ? t.fechaInvalida : null;
      _errorCosto = _costo.text.trim().isNotEmpty && costo == null ? t.costoInvalido : null;
    });
    if (_errorFecha != null || _errorCosto != null) return;
    if (fecha.isEmpty && costo == null) return Navigator.of(context).pop(false);
    setState(() => _enviando = true);
    try {
      await ref.read(corregirMaquinaProvider)(widget.estimacion.id,
          fechaCompra: fecha.isEmpty ? null : fecha, costoHoraParo: costo);
      if (mounted) Navigator.of(context).pop(true);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _enviando = false;
        _error = mensajeHumano(e);
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return AlertDialog(
      title: Text(widget.estimacion.nombre),
      scrollable: true,
      content: Column(mainAxisSize: MainAxisSize.min, children: [
        CampoDeTexto(etiqueta: t.fechaCompra, controlador: _fecha, ayuda: t.fechaCompraAyuda, error: _errorFecha, habilitado: !_enviando),
        const SizedBox(height: Tokens.e3),
        CampoDeTexto(etiqueta: t.costoPorHora, controlador: _costo, ayuda: t.costoPorHoraAyuda, error: _errorCosto,
            teclado: const TextInputType.numberWithOptions(decimal: true), habilitado: !_enviando),
        if (_error != null) Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
      ]),
      actions: [
        TextButton(onPressed: _enviando ? null : () => Navigator.of(context).pop(false), child: Text(t.cancelar)),
        FilledButton(onPressed: _enviando ? null : _guardar, child: Text(t.guardar)),
      ],
    );
  }
}
