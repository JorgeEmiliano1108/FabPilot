import 'dart:math' as math;

import 'package:flutter/material.dart';

/// Borde discontinuo reutilizable (XAI): dibuja el contorno con trazos y huecos sin
/// depender de paquetes externos. Es solo decoración: no añade semántica ni es la
/// única señal de nada (siempre acompaña a icono y texto).
class BordeDiscontinuo extends StatelessWidget {
  const BordeDiscontinuo({
    super.key,
    required this.child,
    required this.color,
    this.radio = 12,
    this.grosor = 2,
    this.trazo = 6,
    this.hueco = 4,
  });

  final Widget child;
  final Color color;
  final double radio, grosor, trazo, hueco;

  @override
  Widget build(BuildContext context) => CustomPaint(
    foregroundPainter: _PintorDeBordeDiscontinuo(
      color: color,
      radio: radio,
      grosor: grosor,
      trazo: trazo,
      hueco: hueco,
    ),
    child: child,
  );
}

class _PintorDeBordeDiscontinuo extends CustomPainter {
  const _PintorDeBordeDiscontinuo({
    required this.color,
    required this.radio,
    required this.grosor,
    required this.trazo,
    required this.hueco,
  });

  final Color color;
  final double radio, grosor, trazo, hueco;

  @override
  void paint(Canvas canvas, Size size) {
    final contorno = RRect.fromRectAndRadius(
      (Offset.zero & size).deflate(grosor / 2),
      Radius.circular(radio),
    );
    final camino = Path()..addRRect(contorno);
    final pintura = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = grosor
      ..strokeCap = StrokeCap.round;

    for (final metrica in camino.computeMetrics()) {
      var distancia = 0.0;
      while (distancia < metrica.length) {
        canvas.drawPath(
          metrica.extractPath(
            distancia,
            math.min(distancia + trazo, metrica.length),
          ),
          pintura,
        );
        distancia += trazo + hueco;
      }
    }
  }

  @override
  bool shouldRepaint(covariant _PintorDeBordeDiscontinuo anterior) =>
      anterior.color != color ||
      anterior.radio != radio ||
      anterior.grosor != grosor ||
      anterior.trazo != trazo ||
      anterior.hueco != hueco;
}
