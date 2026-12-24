import 'dart:async';

import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/datos/modelos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Tarjeta fija del Paro abierto del Técnico: cronómetro vivo desde `inicio`,
/// máquina, tipo y cierre. Se anuncia como una sola frase; el cronómetro no es
/// una región viva (no debe interrumpir al lector cada segundo).
class TarjetaDeParoAbierto extends StatefulWidget {
  const TarjetaDeParoAbierto({
    super.key,
    required this.paro,
    required this.maquina,
    this.alCerrar,
    this.ahora,
  });

  final ParoItem paro;
  final String maquina;
  final VoidCallback? alCerrar;

  /// Reloj inyectable para pruebas deterministas.
  final DateTime Function()? ahora;

  @override
  State<TarjetaDeParoAbierto> createState() => _EstadoParoAbierto();
}

class _EstadoParoAbierto extends State<TarjetaDeParoAbierto> {
  Timer? _reloj;
  late Duration _transcurrido;

  DateTime get _ahora => (widget.ahora ?? DateTime.now)();

  @override
  void initState() {
    super.initState();
    _transcurrido = _calcular();
    _reloj = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() => _transcurrido = _calcular());
    });
  }

  @override
  void dispose() {
    _reloj?.cancel();
    super.dispose();
  }

  Duration _calcular() {
    final d = _ahora.difference(widget.paro.inicio.toLocal());
    return d.isNegative ? Duration.zero : d;
  }

  static String formato(Duration d) {
    final h = d.inHours.toString().padLeft(2, '0');
    final m = (d.inMinutes % 60).toString().padLeft(2, '0');
    final s = (d.inSeconds % 60).toString().padLeft(2, '0');
    return '$h:$m:$s';
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    final material = MaterialLocalizations.of(context);
    final local = widget.paro.inicio.toLocal();
    final fecha =
        '${material.formatShortDate(local)} · '
        '${material.formatTimeOfDay(TimeOfDay.fromDateTime(local), alwaysUse24HourFormat: true)}';
    final tipo = widget.paro.tipo == 'planificado'
        ? t.planificado
        : t.noPlanificado;
    final duracion = formato(_transcurrido);

    return Container(
      padding: const EdgeInsets.all(Tokens.e4),
      decoration: BoxDecoration(
        color: esquema.primaryContainer,
        border: Border.all(color: esquema.primary, width: 2),
        borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Icon(Icons.timer_outlined, color: esquema.onPrimaryContainer),
              const SizedBox(width: Tokens.e2),
              Expanded(
                child: Text(
                  t.hubParoAbierto,
                  style: Theme.of(context).textTheme.labelLarge
                      ?.copyWith(color: esquema.onPrimaryContainer),
                ),
              ),
              ChipDeEstado(estado: EstadoDeDominio.abierto),
            ],
          ),
          const SizedBox(height: Tokens.e2),
          Text(
            widget.maquina,
            style: Theme.of(context).textTheme.titleMedium
                ?.copyWith(color: esquema.onPrimaryContainer),
          ),
          if (widget.paro.causa.isNotEmpty)
            Text(widget.paro.causa,
                style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: esquema.onPrimaryContainer)),
          const SizedBox(height: Tokens.e1),
          Semantics(
            label: '${t.hubParoAbierto}: ${widget.maquina}, $duracion',
            child: ExcludeSemantics(
              child: Text(
                duracion,
                style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  color: esquema.onPrimaryContainer,
                  fontFeatures: const [FontFeature.tabularFigures()],
                ),
              ),
            ),
          ),
          Text(
            '$fecha · $tipo',
            style: Theme.of(context).textTheme.bodyMedium
                ?.copyWith(color: esquema.onPrimaryContainer),
          ),
          const SizedBox(height: Tokens.e3),
          BotonPrincipal(
            texto: t.cerrarParo,
            icono: Icons.stop_circle_outlined,
            planta: true,
            alPulsar: widget.alCerrar,
          ),
        ],
      ),
    );
  }
}
