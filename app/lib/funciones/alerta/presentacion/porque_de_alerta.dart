import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../datos/alertas_providers.dart';
import 'detalle_de_alerta.dart';

/// El porqué de una propuesta, antes de decidirla (ADR 0066): la causa de su Alerta y, si hay sitio,
/// la evidencia. No bloquea la decisión: si no carga, lo dice y deja abrir la Alerta.
class PorQueDeAlerta extends ConsumerWidget {
  const PorQueDeAlerta({super.key, required this.alertaId, this.conEvidencia = false});
  final int alertaId;
  final bool conEvidencia;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final texto = Theme.of(context).textTheme;
    final estado = ref.watch(alertaProvider(alertaId));
    final alerta = estado.value;
    final causa = alerta?.diagnostico?.causaProbable ?? '';

    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Text(t.porQueSePropone, style: texto.titleMedium),
      const SizedBox(height: Tokens.e1),
      Text(
        alerta == null
            ? (estado.hasError ? t.causaNoDisponible : t.cargandoCausa)
            : (causa.isEmpty ? t.sinEvidenciaDetalle : causa),
        style: texto.bodyLarge,
      ),
      if (conEvidencia && alerta != null) ...[
        const SizedBox(height: Tokens.e3),
        ...filasDeEvidencia(context, alerta),
      ],
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton(onPressed: () => context.push('/alertas/$alertaId'), child: Text(t.verAlerta)),
      ),
      const SizedBox(height: Tokens.e2),
    ]);
  }
}
