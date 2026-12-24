// DESIGN §4: el tema no usa texto por debajo de 14 sp y define los roles M3 que usan los componentes.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tema.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tokens.dart';

void main() {
  test('ningún rol tipográfico baja de 14 sp', () {
    for (final brillo in Brightness.values) {
      final texto = construirTema(brillo).textTheme;
      for (final estilo in [
        texto.headlineMedium, texto.headlineSmall, texto.titleLarge, texto.titleMedium, texto.titleSmall,
        texto.bodyLarge, texto.bodyMedium, texto.bodySmall, texto.labelLarge, texto.labelMedium,
      ]) {
        expect(estilo?.fontSize, greaterThanOrEqualTo(14));
      }
    }
  });

  test('los roles M3 que usan los componentes están definidos en claro y oscuro', () {
    for (final esquema in [Tokens.claro, Tokens.oscuro]) {
      expect(esquema.secondaryContainer, isNot(esquema.surface));
      expect(esquema.onSecondaryContainer, isNot(esquema.secondaryContainer));
      expect(esquema.surfaceContainerHighest, isNot(esquema.surface));
      expect(esquema.outlineVariant, isNot(esquema.outline));
      expect(esquema.inverseSurface, isNot(esquema.surface));
      expect(esquema.errorContainer, isNot(esquema.error));
    }
  });

  test('las tarjetas de lista usan el radio de 16 dp del ADR 0066', () {
    for (final brillo in Brightness.values) {
      final forma = construirTema(brillo).cardTheme.shape! as RoundedRectangleBorder;
      expect(forma.borderRadius, BorderRadius.circular(16));
    }
  });

  test('el control segmentado del tema conserva el objetivo táctil mínimo (56 dp para guantes)', () {
    for (final brillo in Brightness.values) {
      final estilo = construirTema(brillo).segmentedButtonTheme.style;
      expect(estilo?.minimumSize?.resolve({}), const Size(Tokens.objetivoMinimo, Tokens.objetivoMinimo));
    }
  });
}
