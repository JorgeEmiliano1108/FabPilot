import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'l10n/textos.dart';
import 'nucleo/estados/estados.dart';
import 'nucleo/navegacion/enrutador.dart';
import 'nucleo/sesion/autenticacion.dart';
import 'nucleo/tema/tema.dart';

class AplicacionMantenimiento extends ConsumerWidget {
  const AplicacionMantenimiento({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // RF-13 está fuera del MVP: la base local cifrada solo se abrirá cuando esa función entre en alcance.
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
