import 'package:flutter/material.dart';

import 'tokens.dart';

/// Tema Material 3 construido con los tokens (DESIGN §4, §11). Nada por debajo de 14 sp.
ThemeData construirTema(Brightness brillo) {
  final esquema = brillo == Brightness.light ? Tokens.claro : Tokens.oscuro;
  const regular = FontWeight.w400, medio = FontWeight.w500;
  const familia = 'Roboto';
  final texto = TextTheme(
    headlineSmall: const TextStyle(fontFamily: familia, fontSize: 24, height: 32 / 24, fontWeight: regular),
    titleLarge: const TextStyle(fontFamily: familia, fontSize: 22, height: 28 / 22, fontWeight: regular),
    titleMedium: const TextStyle(fontFamily: familia, fontSize: 16, height: 24 / 16, fontWeight: medio),
    bodyLarge: const TextStyle(fontFamily: familia, fontSize: 16, height: 24 / 16, fontWeight: regular),
    bodyMedium: const TextStyle(fontFamily: familia, fontSize: 14, height: 20 / 14, fontWeight: regular),
    labelLarge: const TextStyle(fontFamily: familia, fontSize: 14, height: 20 / 14, fontWeight: medio),
  ).apply(bodyColor: esquema.onSurface, displayColor: esquema.onSurface);

  return ThemeData(
    useMaterial3: true,
    colorScheme: esquema,
    scaffoldBackgroundColor: esquema.surface,
    textTheme: texto,
    extensions: [brillo == Brightness.light ? ColoresDeRiesgo.claro : ColoresDeRiesgo.oscuro],
    cardTheme: CardThemeData(
      color: esquema.surfaceContainerLowest,
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta), side: BorderSide(color: esquema.outline)),
    ),
    dialogTheme: DialogThemeData(shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(Tokens.rRadioDialogo))),
    inputDecorationTheme: InputDecorationTheme(
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(Tokens.rRadioCampo)),
    ),
    filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(minimumSize: const Size(Tokens.objetivoMinimo, Tokens.objetivoMinimo), shape: const StadiumBorder())),
    outlinedButtonTheme: OutlinedButtonThemeData(style: OutlinedButton.styleFrom(minimumSize: const Size(Tokens.objetivoMinimo, Tokens.objetivoMinimo), shape: const StadiumBorder())),
    textButtonTheme: TextButtonThemeData(style: TextButton.styleFrom(minimumSize: const Size(Tokens.objetivoMinimo, Tokens.objetivoMinimo))),
    iconButtonTheme: IconButtonThemeData(style: IconButton.styleFrom(minimumSize: const Size(Tokens.objetivoMinimo, Tokens.objetivoMinimo))),
    appBarTheme: AppBarTheme(backgroundColor: esquema.surfaceContainerLowest, foregroundColor: esquema.onSurface, toolbarHeight: 64, elevation: 0, scrolledUnderElevation: 0),
    navigationBarTheme: NavigationBarThemeData(height: 80, backgroundColor: esquema.surfaceContainerLowest, labelBehavior: NavigationDestinationLabelBehavior.alwaysShow),
  );
}
