import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/organismos/organismos.dart';

/// S6: hoja modal reutilizable. La abre P-10 (con su Diagnóstico) o una notificación con contexto.
Future<void> mostrarHojaDeChat(
  BuildContext context,
  WidgetRef ref, {
  required String contextoTipo,
  required int contextoId,
  String? titulo,
  DiagnosticoItem? diagnostico,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    // El MediaQuery se lee con el contexto de la HOJA, que sí se reconstruye cuando
    // el teclado cambia; el contexto del llamador no. La altura descuenta el teclado
    // para que la hoja entera quepa por encima de él.
    builder: (hoja) {
      final teclado = MediaQuery.viewInsetsOf(hoja).bottom;
      final alto = MediaQuery.sizeOf(hoja).height;
      return AnimatedPadding(
        duration: const Duration(milliseconds: 150),
        curve: Curves.easeOut,
        padding: EdgeInsets.only(bottom: teclado),
        child: SizedBox(
          // Con el teclado abierto la hoja ocupa todo el espacio restante: al 75 %
          // de una pantalla pequeña el contenido no cabe.
          height: teclado > 0 ? alto - teclado : alto * 0.75,
          child: Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: _HojaDeChat(contextoTipo: contextoTipo, contextoId: contextoId,
                titulo: titulo, diagnostico: diagnostico),
          ),
        ),
      );
    },
  );
}

class _HojaDeChat extends ConsumerStatefulWidget {
  const _HojaDeChat({required this.contextoTipo, required this.contextoId, this.titulo, this.diagnostico});
  final String contextoTipo;
  final int contextoId;
  final String? titulo;
  final DiagnosticoItem? diagnostico;

  @override
  ConsumerState<_HojaDeChat> createState() => _EstadoHojaDeChat();
}

class _EstadoHojaDeChat extends ConsumerState<_HojaDeChat> {
  /// 120 sondeos cada 500 ms: un minuto. Pasado ese plazo se deja de preguntar.
  static const _maxSondeos = 120;

  final _pregunta = TextEditingController();
  final _mensajes = <MensajeDeConversacionItem>[];
  int? _conversacionId;
  bool _enviando = false;
  bool _cargando = false;
  int _sondeos = 0;
  Timer? _sondeo;

  @override
  void initState() {
    super.initState();
    _pregunta.addListener(_refrescar);
  }

  void _refrescar() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _sondeo?.cancel();
    _pregunta.removeListener(_refrescar);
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
    } on ErrorDelServidor catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.detalle.isEmpty ? t.errorGuardar : e.detalle)));
      }
    } catch (_) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  void _iniciarSondeo() {
    _sondeo?.cancel();
    _sondeos = 0;
    _sondeo = Timer.periodic(const Duration(milliseconds: 500), (_) => _cargar());
    _cargar();
  }

  Future<void> _cargar() async {
    final id = _conversacionId;
    if (id == null || _cargando) return;
    if (++_sondeos > _maxSondeos) {
      _sondeo?.cancel();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(Textos.of(context).chatSinRespuesta)));
      }
      return;
    }
    _cargando = true;
    try {
      final mensajes = await ref.read(repositorioApiProvider).conversacion(id);
      if (!mounted) return;
      setState(() => _mensajes
        ..clear()
        ..addAll(mensajes));
      if (!mensajes.any((m) => m.enProceso)) _sondeo?.cancel();
    } catch (_) {
      _sondeo?.cancel();
    } finally {
      _cargando = false;
    }
  }

  Widget _resumenDelDiagnostico(Textos t) {
    final diagnostico = widget.diagnostico!;
    final esquema = Theme.of(context).colorScheme;
    return Container(
      margin: const EdgeInsets.only(bottom: Tokens.e2),
      padding: const EdgeInsets.all(Tokens.e3),
      decoration: BoxDecoration(
        color: esquema.primaryContainer,
        borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(Icons.troubleshoot, size: 18, color: esquema.onPrimaryContainer),
          const SizedBox(width: Tokens.e1),
          Expanded(
            child: Text(t.chatDiagnostico,
                style: Theme.of(context).textTheme.labelLarge?.copyWith(color: esquema.onPrimaryContainer)),
          ),
          Text(t.chatEvidencias(diagnostico.evidenciaDetalle.length),
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: esquema.onPrimaryContainer)),
        ]),
        const SizedBox(height: Tokens.e1),
        Text(
          diagnostico.causaProbable.isEmpty ? t.diagnosticoPendiente : diagnostico.causaProbable,
          style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: esquema.onPrimaryContainer),
        ),
        const SizedBox(height: Tokens.e1),
        Text(t.chatPreguntaPorQue,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: esquema.onPrimaryContainer)),
      ]),
    );
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Column(children: [
      if (widget.diagnostico != null) _resumenDelDiagnostico(t),
      Expanded(
        child: PanelDeChat(
          titulo: widget.titulo ?? t.chatTitulo,
          mensajes: _mensajes,
          controlador: _pregunta,
          alEnviar: (_enviando || _pregunta.text.trim().isEmpty) ? null : _enviar,
          alCerrar: () => Navigator.of(context).pop(),
          enviando: _enviando,
          maxCaracteres: 500,
        ),
      ),
    ]);
  }
}
