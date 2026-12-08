import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

/// Quién produjo un contenido: el Asistente de IA, una persona, un sensor o el sistema.
/// Es la base de la transparencia XAI: el origen se dice con palabras, no solo con color.
enum OrigenDelContenido {
  sugerenciaIA,
  datoRegistrado,
  decisionHumana,
  sistema,
}

/// Etiqueta de origen: icono + texto. `actor` y `detalle` se añaden cuando existen,
/// por ejemplo «Decidido por Laura Ríos · 25 oct 14:32». Nunca usa el color como
/// única señal: cada origen tiene un icono de forma distinta y un texto propio.
class EtiquetaDeOrigen extends StatelessWidget {
  const EtiquetaDeOrigen({
    super.key,
    required this.origen,
    this.actor = '',
    this.detalle = '',
  });

  final OrigenDelContenido origen;
  final String actor, detalle;

  String _texto(Textos t) {
    final base = switch (origen) {
      OrigenDelContenido.sugerenciaIA =>
        '${t.origenSugerenciaIA} · ${t.origenNoEjecutada}',
      OrigenDelContenido.datoRegistrado =>
        actor.isEmpty ? t.origenDatoRegistrado : t.origenRegistradoPor(actor),
      OrigenDelContenido.decisionHumana =>
        actor.isEmpty ? t.origenDecisionHumana : t.origenDecididoPor(actor),
      OrigenDelContenido.sistema => t.origenSistema,
    };
    return detalle.isEmpty ? base : '$base · $detalle';
  }

  (IconData, Color) _estilo(BuildContext context) => switch (origen) {
    OrigenDelContenido.sugerenciaIA => (
      Icons.auto_awesome,
      coloresDeAgente(context).borde,
    ),
    OrigenDelContenido.datoRegistrado => (
      Icons.person_outline,
      Theme.of(context).colorScheme.onSurfaceVariant,
    ),
    OrigenDelContenido.decisionHumana => (
      Icons.verified_user_outlined,
      Theme.of(context).colorScheme.primary,
    ),
    OrigenDelContenido.sistema => (
      Icons.settings_outlined,
      Theme.of(context).colorScheme.onSurfaceVariant,
    ),
  };

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final (icono, color) = _estilo(context);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        ExcludeSemantics(child: Icon(icono, size: 18, color: color)),
        const SizedBox(width: Tokens.e1),
        Flexible(
          child: Text(
            _texto(t),
            style: Theme.of(context).textTheme.labelLarge
                ?.copyWith(color: color),
          ),
        ),
      ],
    );
  }
}
