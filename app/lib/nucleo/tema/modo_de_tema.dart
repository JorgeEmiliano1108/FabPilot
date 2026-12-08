import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Preferencia de apariencia (DESIGN §3.3): claro, oscuro o sistema.
class ModoDeTema extends Notifier<ThemeMode> {
  @override
  ThemeMode build() => ThemeMode.system;

  void cambiar(ThemeMode modo) => state = modo;
}

final modoDeTemaProvider = NotifierProvider<ModoDeTema, ThemeMode>(ModoDeTema.new);
