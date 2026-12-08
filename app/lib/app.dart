import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'l10n/textos.dart';
import 'nucleo/estados/estados.dart';
import 'nucleo/navegacion/enrutador.dart';
import 'nucleo/sesion/autenticacion.dart';
import 'nucleo/tema/modo_de_tema.dart';
import 'nucleo/tema/tema.dart';

class AplicacionMantenimiento extends ConsumerWidget {
  const AplicacionMantenimiento({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // RF-13: la base local cifrada se abre cuando la pantalla de Paros la necesita (solo Android);
    // en web no existe y la app lo dice al intentar guardar sin conexión.
    return MaterialApp.router(
      debugShowCheckedModeBanner: false,
      onGenerateTitle: (c) => Textos.of(c).nombreApp,
      theme: construirTema(Brightness.light),
      darkTheme: construirTema(Brightness.dark),
      themeMode: ref.watch(modoDeTemaProvider), // [Supuesto S-4], elegible desde el cajón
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
