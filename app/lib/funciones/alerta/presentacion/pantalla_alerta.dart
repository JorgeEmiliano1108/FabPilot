import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../ui/moleculas/moleculas.dart';
import 'detalle_de_alerta.dart';

/// P4 · Alerta y Diagnóstico (DESIGN §8), en su propia ruta `/alertas/:alertaId`.
class PantallaAlerta extends StatelessWidget {
  const PantallaAlerta({super.key});

  @override
  Widget build(BuildContext context) {
    final alertaId = int.tryParse(GoRouterState.of(context).pathParameters['alertaId'] ?? '');
    if (alertaId == null) {
      return EstadoVacio(icono: Icons.notification_important_outlined, mensaje: Textos.of(context).sinAlertas);
    }
    return DetalleDeAlerta(alertaId: alertaId);
  }
}
