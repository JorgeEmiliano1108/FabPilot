import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app.dart';
import 'nucleo/sesion/restauracion.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final contenedor = ProviderContainer();
  // Antes de la primera pantalla: si hay refresh guardado, se intenta retomar la sesión.
  await contenedor.read(restauracionDeSesionProvider).restaurar();
  runApp(UncontrolledProviderScope(container: contenedor, child: const AplicacionMantenimiento()));
}
