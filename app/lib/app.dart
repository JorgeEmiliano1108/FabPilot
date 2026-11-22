import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'funciones/paros/datos/repositorio_local_provider.dart';
import 'l10n/textos.dart';
import 'nucleo/estados/estados.dart';
import 'nucleo/navegacion/enrutador.dart';
import 'nucleo/sesion/autenticacion.dart';
import 'nucleo/tema/tema.dart';

class AplicacionMantenimiento extends ConsumerWidget {
  const AplicacionMantenimiento({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // Abre la base local al arrancar (solo existe en Android; en web el proveedor devuelve null, D-09).
    ref.watch(repositorioLocalProvider);
    return MaterialApp.router(
      debugShowCheckedModeBanner: false,
      onGenerateTitle: (c) => Textos.of(c).nombreApp,
      theme: construirTema(Brightness.light),
      darkTheme: construirTema(Brightness.dark),
      themeMode: ThemeMode.system, // [Supuesto S-4]
      locale: const Locale('es', 'MX'),
      supportedLocales: Textos.supportedLocales,
      localizationsDelegates: const [
        Textos.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      routerConfig: ref.watch(enrutadorProvider),
      builder: (context, child) =>
          CapaDeSesionVencida(
            child: child ?? const SizedBox.shrink(),
            alReautenticar: (contrasena) => ref.read(servicioDeAutenticacionProvider).reautenticar(contrasena),
          ),
    );
  }
}
