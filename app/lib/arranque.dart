import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'nucleo/sesion/restauracion.dart';
import 'nucleo/tema/tema.dart';

/// Resultado de restaurar la sesión al abrir la app (DT-105). Nunca falla: restaurar ya falla cerrado,
/// y cualquier error inesperado deja la app sin sesión, en el inicio de sesión.
final arranqueProvider = FutureProvider<void>((ref) async {
  try {
    await ref.read(restauracionDeSesionProvider).restaurar();
  } catch (_) {
    // Falla cerrada: sin sesión restaurada se entra al inicio de sesión.
  }
});

/// Pinta de inmediato un estado de carga y entra a la aplicación cuando la restauración termina.
/// Antes `main` esperaba la red antes de `runApp`: con red lenta el primer frame tardaba hasta el timeout de 10 s.
class Arranque extends ConsumerWidget {
  const Arranque({super.key, required this.construirApp});
  final Widget Function() construirApp;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final restauracion = ref.watch(arranqueProvider);
    if (restauracion.isLoading) return const _Cargando();
    return construirApp();
  }
}

class _Cargando extends StatelessWidget {
  const _Cargando();

  @override
  Widget build(BuildContext context) => MaterialApp(
        debugShowCheckedModeBanner: false,
        // El mismo tema que la app: sin destello blanco en modo oscuro.
        theme: construirTema(Brightness.light),
        darkTheme: construirTema(Brightness.dark),
        home: Scaffold(
          body: Center(child: Semantics(label: 'Cargando', child: const CircularProgressIndicator())),
        ),
      );
}
