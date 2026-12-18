import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app.dart';
import 'arranque.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  // DT-105: el primer frame no espera a la red; `Arranque` restaura la sesión en segundo plano.
  runApp(const ProviderScope(child: Arranque(construirApp: _aplicacion)));
}

Widget _aplicacion() => const AplicacionMantenimiento();
