import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'funciones/paros/datos/sincronizacion.dart';
import 'l10n/textos.dart';
import 'nucleo/estados/estados.dart';
import 'nucleo/navegacion/enrutador.dart';
import 'nucleo/red/cliente_api.dart';
import 'nucleo/sesion/rol.dart';
import 'nucleo/sesion/sesion.dart';
import 'nucleo/sesion/autenticacion.dart';
import 'nucleo/tema/modo_de_tema.dart';
import 'nucleo/tema/tema.dart';

final _mensajes = GlobalKey<ScaffoldMessengerState>();

class AplicacionMantenimiento extends ConsumerWidget {
  const AplicacionMantenimiento({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // RF-13: la base local cifrada se abre cuando la pantalla de Paros la necesita (solo Android);
    // en web no existe y la app lo dice al intentar guardar sin conexión.
    // RF-13: al volver la conexión, la cola del teléfono se envía sola, en cualquier pantalla.
    ref.listen<bool>(conexionProvider, (antes, ahora) {
      final sesion = ref.read(sesionProvider);
      // Con la clave temporal el servidor rechaza todo: los paros pendientes esperan a que se cambie.
      if (ahora && antes == false && sesion.rol == Rol.r04 && !sesion.debeCambiarClave) {
        ref.read(sincronizacionProvider.notifier).sincronizar();
      }
    });
    ref.listen(sincronizacionProvider, (_, envio) {
      final contexto = _mensajes.currentContext;
      if (contexto == null || envio.resultado == null) return;
      final t = Textos.of(contexto);
      _mensajes.currentState!.showSnackBar(SnackBar(
          content: Text(envio.resultado == ResultadoDeEnvio.enviado ? t.paroEnviado : t.errorGuardar)));
    });
    return MaterialApp.router(
      scaffoldMessengerKey: _mensajes,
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
