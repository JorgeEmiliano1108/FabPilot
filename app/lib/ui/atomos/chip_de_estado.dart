import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import 'icono_de_riesgo.dart';

/// Estados de dominio de DESIGN.md §6: un único chip para toda la app. Los textos son los del glosario (`CONTEXT.md`): «Pendiente de
/// envío» y «Borrador», nunca «Orden».
enum EstadoDeDominio {
  riesgoBajo, riesgoMedio, riesgoAlto, sinDato,
  abierto, cerrado, pendienteDeEnvio, sincronizado, errorDeEnvio,
  enProceso, completo, incompleto, sinEvidencia,
  borrador, aprobado, rechazado,
  modoBasico, mantenimiento, maquinaMuda,
  porRevisar,
}

enum _Tono { riesgo, neutro, error }

/// RF-07 / DESIGN §6: un diagnóstico ausente NO es «Completo». Mientras no haya resultado, se muestra «En proceso».
EstadoDeDominio estadoDeDiagnostico(String? estado) => switch (estado) {
      null => EstadoDeDominio.enProceso,
      'en_proceso' => EstadoDeDominio.enProceso,
      'sin_evidencia_suficiente' => EstadoDeDominio.sinEvidencia,
      'incompleto' => EstadoDeDominio.incompleto,
      'completo' => EstadoDeDominio.completo,
      _ => EstadoDeDominio.enProceso,
    };

/// Un solo mapeo de nivel de riesgo a chip para toda la app (CONTEXT.md: «Nivel de riesgo»).
EstadoDeDominio estadoDeRiesgo(NivelDeRiesgo nivel) => switch (nivel) {
      NivelDeRiesgo.alto => EstadoDeDominio.riesgoAlto,
      NivelDeRiesgo.medio => EstadoDeDominio.riesgoMedio,
      NivelDeRiesgo.bajo => EstadoDeDominio.riesgoBajo,
      NivelDeRiesgo.sinDato => EstadoDeDominio.sinDato,
    };

/// Chip de estado: icono + texto, al menos 32 dp de alto. El color acompaña, nunca es la única señal.
class ChipDeEstado extends StatelessWidget {
  const ChipDeEstado({super.key, required this.estado});
  final EstadoDeDominio estado;

  NivelDeRiesgo? get _nivel => switch (estado) {
        EstadoDeDominio.riesgoBajo => NivelDeRiesgo.bajo,
        EstadoDeDominio.riesgoMedio => NivelDeRiesgo.medio,
        EstadoDeDominio.riesgoAlto => NivelDeRiesgo.alto,
        _ => null,
      };

  _Tono get _tono => _nivel != null
      ? _Tono.riesgo
      : (estado == EstadoDeDominio.errorDeEnvio || estado == EstadoDeDominio.incompleto ? _Tono.error : _Tono.neutro);

  String _texto(Textos t) => switch (estado) {
        EstadoDeDominio.riesgoBajo => t.riesgoBajo,
        EstadoDeDominio.riesgoMedio => t.riesgoMedio,
        EstadoDeDominio.riesgoAlto => t.riesgoAlto,
        EstadoDeDominio.sinDato => t.sinDato,
        EstadoDeDominio.abierto => t.estadoAbierto,
        EstadoDeDominio.porRevisar => t.estadoPorRevisar,
        EstadoDeDominio.cerrado => t.estadoCerrado,
        EstadoDeDominio.pendienteDeEnvio => t.estadoPendienteDeEnviar,
        EstadoDeDominio.sincronizado => t.estadoSincronizado,
        EstadoDeDominio.errorDeEnvio => t.estadoErrorDeEnvio,
        EstadoDeDominio.enProceso => t.estadoEnProceso,
        EstadoDeDominio.completo => t.estadoCompleto,
        EstadoDeDominio.incompleto => t.estadoIncompleto,
        EstadoDeDominio.sinEvidencia => t.estadoSinEvidencia,
        EstadoDeDominio.borrador => t.estadoBorrador,
        EstadoDeDominio.aprobado => t.estadoAprobado,
        EstadoDeDominio.rechazado => t.estadoRechazado,
        EstadoDeDominio.modoBasico => t.modoBasico,
        EstadoDeDominio.mantenimiento => t.estadoMantenimiento,
        EstadoDeDominio.maquinaMuda => t.maquinaMuda,
      };

  IconData get _icono => switch (estado) {
        EstadoDeDominio.riesgoBajo || EstadoDeDominio.riesgoMedio || EstadoDeDominio.riesgoAlto => Icons.circle, // se reemplaza por el del riesgo
        EstadoDeDominio.abierto => Icons.timer_outlined,
        EstadoDeDominio.cerrado => Icons.check,
        EstadoDeDominio.pendienteDeEnvio => Icons.schedule,
        EstadoDeDominio.sincronizado => Icons.cloud_done_outlined,
        EstadoDeDominio.errorDeEnvio => Icons.sync_problem,
        EstadoDeDominio.enProceso => Icons.hourglass_top,
        EstadoDeDominio.completo => Icons.task_alt,
        EstadoDeDominio.incompleto => Icons.error_outline,
        EstadoDeDominio.sinEvidencia => Icons.help_outline,
        EstadoDeDominio.sinDato => Icons.help_outline,
        EstadoDeDominio.borrador => Icons.edit_note,
        EstadoDeDominio.aprobado => Icons.verified_outlined,
        EstadoDeDominio.rechazado => Icons.block,
        EstadoDeDominio.modoBasico => Icons.event_repeat,
        EstadoDeDominio.mantenimiento => Icons.event_available_outlined,
        EstadoDeDominio.maquinaMuda => Icons.sensors_off,
        EstadoDeDominio.porRevisar => Icons.rule,
      };

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    final nivel = _nivel;
    final (Color fondo, Color texto, Color borde, Color colorIcono, IconData icono) = switch (_tono) {
      _Tono.riesgo => () {
          final e = estiloDeRiesgo(context, nivel!);
          return (e.fondo, e.texto, e.borde, e.texto, e.icono);
        }(),
      _Tono.error => (esquema.surfaceContainerLowest, esquema.error, esquema.error, esquema.error, _icono),
      _Tono.neutro => (esquema.surfaceContainerLowest, esquema.onSurface, esquema.outline, esquema.onSurfaceVariant, _icono),
    };
    return Container(
      constraints: const BoxConstraints(minHeight: 32),
      padding: const EdgeInsets.symmetric(horizontal: Tokens.e3, vertical: Tokens.e1),
      decoration: BoxDecoration(color: fondo, border: Border.all(color: borde), borderRadius: BorderRadius.circular(Tokens.rRadioChip)),
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(icono, size: 18, color: colorIcono),
        const SizedBox(width: Tokens.e1),
        Flexible(child: Text(_texto(t), style: Theme.of(context).textTheme.labelLarge!.copyWith(color: texto))),
      ]),
    );
  }
}
