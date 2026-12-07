import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/organismos/organismos.dart';

/// S6: hoja modal reutilizable. La abre P-10 o una notificación con contexto.
Future<void> mostrarHojaDeChat(
  BuildContext context,
  WidgetRef ref, {
  required String contextoTipo,
  required int contextoId,
  String? titulo,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    builder: (_) => Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: SizedBox(
        height: MediaQuery.of(context).size.height * 0.75,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.margenLateral),
          child: _HojaDeChat(contextoTipo: contextoTipo, contextoId: contextoId, titulo: titulo),
        ),
      ),
    ),
  );
}

class _HojaDeChat extends ConsumerStatefulWidget {
  const _HojaDeChat({required this.contextoTipo, required this.contextoId, this.titulo});
  final String contextoTipo;
  final int contextoId;
  final String? titulo;

  @override
  ConsumerState<_HojaDeChat> createState() => _EstadoHojaDeChat();
}

class _EstadoHojaDeChat extends ConsumerState<_HojaDeChat> {
  final _pregunta = TextEditingController();
  final _mensajes = <MensajeDeConversacionItem>[];
  int? _conversacionId;
  bool _enviando = false;
  Timer? _sondeo;

  @override
  void dispose() {
    _sondeo?.cancel();
    _pregunta.dispose();
    super.dispose();
  }

  Future<void> _enviar() async {
    final texto = _pregunta.text.trim();
    if (texto.isEmpty || _enviando) return;
    final t = Textos.of(context);
    setState(() => _enviando = true);
    final repo = ref.read(repositorioApiProvider);
    try {
      if (_conversacionId == null) {
        final creada = await repo.crearConversacion(
          contextoTipo: widget.contextoTipo, contextoId: widget.contextoId, pregunta: texto,
        );
        _conversacionId = creada.id;
      } else {
        await repo.enviarMensaje(_conversacionId!,
          contextoTipo: widget.contextoTipo, contextoId: widget.contextoId, pregunta: texto);
      }
      if (!mounted) return;
      setState(() {
        _mensajes.add(MensajeDeConversacionItem(
          id: DateTime.now().microsecondsSinceEpoch, rol: 'persona', contenido: texto, estado: 'completo'));
        _mensajes.add(MensajeDeConversacionItem(
          id: DateTime.now().microsecondsSinceEpoch + 1, rol: 'asistente', contenido: '', estado: 'en_proceso'));
        _pregunta.clear();
      });
      _iniciarSondeo();
    } catch (_) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  void _iniciarSondeo() {
    _sondeo?.cancel();
    _sondeo = Timer.periodic(const Duration(milliseconds: 500), (_) => _cargar());
    _cargar();
  }

  Future<void> _cargar() async {
    final id = _conversacionId;
    if (id == null) return;
    try {
      final mensajes = await ref.read(repositorioApiProvider).conversacion(id);
      if (!mounted) return;
      setState(() => _mensajes
        ..clear()
        ..addAll(mensajes));
      if (!mensajes.any((m) => m.enProceso)) _sondeo?.cancel();
    } catch (_) {
      _sondeo?.cancel();
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return PanelDeChat(
      titulo: widget.titulo ?? t.chatTitulo,
      mensajes: _mensajes,
      controlador: _pregunta,
      alEnviar: _enviar,
      alCerrar: () => Navigator.of(context).pop(),
      enviando: _enviando,
    );
  }
}
