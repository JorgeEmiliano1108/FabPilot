import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

/// Marca de FabPilot: monograma «F» geométrico con punto de estado.
/// Se dibuja en vectorial para no depender de assets ni de una resolución fija.
class LogoFabPilot extends StatelessWidget {
  const LogoFabPilot({super.key, this.tamano = 32, this.mostrarNombre = false});
  final double tamano;
  final bool mostrarNombre;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    final marca = Semantics(
      image: true,
      label: 'FabPilot',
      child: ExcludeSemantics(
        child: CustomPaint(
          size: Size.square(tamano),
          painter: _MarcaFabPilot(fondo: esquema.primary, trazo: esquema.onPrimary),
        ),
      ),
    );
    if (!mostrarNombre) return marca;
    return Row(mainAxisSize: MainAxisSize.min, children: [
      marca,
      const SizedBox(width: Tokens.e2),
      Text(Textos.of(context).nombreApp, style: Theme.of(context).textTheme.titleMedium),
    ]);
  }
}

class _MarcaFabPilot extends CustomPainter {
  _MarcaFabPilot({required this.fondo, required this.trazo});
  final Color fondo, trazo;

  @override
  void paint(Canvas canvas, Size size) {
    final lado = size.shortestSide;
    final fondoPintado = Paint()..color = fondo;
    canvas.drawRRect(
      RRect.fromRectAndRadius(Offset.zero & Size.square(lado), Radius.circular(lado * 0.28)),
      fondoPintado,
    );

    final pincel = Paint()
      ..color = trazo
      ..strokeWidth = lado * 0.13
      ..strokeCap = StrokeCap.round;
    final x = lado * 0.32;
    final arriba = lado * 0.25, abajo = lado * 0.75, medio = lado * 0.49;
    canvas.drawLine(Offset(x, arriba), Offset(x, abajo), pincel);
    canvas.drawLine(Offset(x, arriba), Offset(lado * 0.69, arriba), pincel);
    canvas.drawLine(Offset(x, medio), Offset(lado * 0.59, medio), pincel);
    canvas.drawCircle(Offset(lado * 0.70, lado * 0.70), lado * 0.065, Paint()..color = trazo);
  }

  @override
  bool shouldRepaint(covariant _MarcaFabPilot anterior) =>
      anterior.fondo != fondo || anterior.trazo != trazo;
}
