import 'package:flutter/material.dart';

/// Tokens de DESIGN.md §4. Se definen una vez; toda pantalla los reutiliza.
class Tokens {
  Tokens._();

  static const claro = ColorScheme(
    brightness: Brightness.light,
    primary: Color(0xFF1F5FA8),
    onPrimary: Color(0xFFFFFFFF),
    primaryContainer: Color(0xFFD6E6F8),
    onPrimaryContainer: Color(0xFF0D3A6B),
    secondary: Color(0xFF1F5FA8),
    onSecondary: Color(0xFFFFFFFF),
    error: Color(0xFFB3261E),
    onError: Color(0xFFFFFFFF),
    surface: Color(0xFFF7F9FC),
    onSurface: Color(0xFF1B1F24),
    onSurfaceVariant: Color(0xFF444B55),
    outline: Color(0xFF6B7480),
    surfaceContainerLowest: Color(0xFFFFFFFF), // surfaceCard
  );

  static const oscuro = ColorScheme(
    brightness: Brightness.dark,
    primary: Color(0xFF9CC4F2),
    onPrimary: Color(0xFF08305A),
    primaryContainer: Color(0xFF0D3A6B),
    onPrimaryContainer: Color(0xFFD6E6F8),
    secondary: Color(0xFF9CC4F2),
    onSecondary: Color(0xFF08305A),
    error: Color(0xFFFFB4AB),
    onError: Color(0xFF690005),
    surface: Color(0xFF12161B),
    onSurface: Color(0xFFE3E7EC),
    onSurfaceVariant: Color(0xFFB4BCC7),
    outline: Color(0xFF8A94A0),
    surfaceContainerLowest: Color(0xFF1A2027),
  );

  // Cuadrícula de 4 dp (DESIGN §4.5)
  static const double e1 = 4, e2 = 8, e3 = 12, e4 = 16, e6 = 24, e8 = 32;
  static const double margenLateral = 16;
  static const double objetivoMinimo = 48; // 56 en P3 (planta)
  static const double objetivoPlanta = 56;
  static const double rRadioTarjeta = 12, rRadioChip = 8, rRadioCampo = 4, rRadioDialogo = 28;
}

/// Estados de riesgo: color + icono + texto, siempre los tres (DESIGN §4.2). Los iconos difieren en FORMA (DT-53, DU-1): Bajo círculo con
/// marca, Medio triángulo, Alto octágono (`report_outlined`). Antes Alto era `error_outline`, un círculo igual que Bajo.
@immutable
class ColoresDeRiesgo extends ThemeExtension<ColoresDeRiesgo> {
  const ColoresDeRiesgo({
    required this.bajo,
    required this.medio,
    required this.alto,
    this.sinDato = const EstiloDeRiesgo(
      fondo: Color(0xFFF7F9FC), texto: Color(0xFF444B55), borde: Color(0xFF6B7480), icono: Icons.help_outline,
    ),
  });
  final EstiloDeRiesgo bajo, medio, alto, sinDato;

  static const claro = ColoresDeRiesgo(
    bajo: EstiloDeRiesgo(fondo: Color(0xFFE3F4E8), texto: Color(0xFF17692F), borde: Color(0xFF2E8B4A), icono: Icons.check_circle_outline),
    medio: EstiloDeRiesgo(fondo: Color(0xFFFFEFCF), texto: Color(0xFF7A4A00), borde: Color(0xFFB26A00), icono: Icons.warning_amber_rounded),
    alto: EstiloDeRiesgo(fondo: Color(0xFFFDE9E7), texto: Color(0xFFA8201A), borde: Color(0xFFC62828), icono: Icons.report_outlined),
  );
  static const oscuro = ColoresDeRiesgo(
    bajo: EstiloDeRiesgo(fondo: Color(0xFF143222), texto: Color(0xFF9BE2B0), borde: Color(0xFF9BE2B0), icono: Icons.check_circle_outline),
    medio: EstiloDeRiesgo(fondo: Color(0xFF3A2A08), texto: Color(0xFFFFD28A), borde: Color(0xFFFFD28A), icono: Icons.warning_amber_rounded),
    alto: EstiloDeRiesgo(fondo: Color(0xFF42130F), texto: Color(0xFFFFB4AB), borde: Color(0xFFFFB4AB), icono: Icons.report_outlined),
  );

  @override
  ColoresDeRiesgo copyWith({EstiloDeRiesgo? bajo, EstiloDeRiesgo? medio, EstiloDeRiesgo? alto, EstiloDeRiesgo? sinDato}) =>
      ColoresDeRiesgo(
        bajo: bajo ?? this.bajo, medio: medio ?? this.medio, alto: alto ?? this.alto, sinDato: sinDato ?? this.sinDato,
      );

  @override
  ColoresDeRiesgo lerp(ThemeExtension<ColoresDeRiesgo>? other, double t) => t < 0.5 ? this : (other as ColoresDeRiesgo? ?? this);
}

@immutable
class EstiloDeRiesgo {
  const EstiloDeRiesgo({required this.fondo, required this.texto, required this.borde, required this.icono});
  final Color fondo, texto, borde;
  final IconData icono;
}
