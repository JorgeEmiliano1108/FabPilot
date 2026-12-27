import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/navegacion/destinos.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/autenticacion.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/plantillas/plantillas.dart';

/// DT-144: obligatoria mientras la contraseña sea la temporal; desde el menú, cuando cada quien quiera.
class PantallaCambiarContrasena extends ConsumerStatefulWidget {
  const PantallaCambiarContrasena({super.key});

  @override
  ConsumerState<PantallaCambiarContrasena> createState() => _Estado();
}

class _Estado extends ConsumerState<PantallaCambiarContrasena> {
  final _actual = TextEditingController();
  final _nueva = TextEditingController();
  final _repetida = TextEditingController();
  bool _enviando = false;
  String? _error;

  @override
  void dispose() {
    for (final c in [_actual, _nueva, _repetida]) {
      c.dispose();
    }
    super.dispose();
  }

  /// Lo que se puede comprobar aquí; el servidor vuelve a validar y además rechaza las contraseñas comunes.
  String? _errorDeCampos(Textos t) {
    if (_actual.text.isEmpty) return t.escribeContrasenaActual;
    if (_nueva.text.length < 12) return t.contrasenaCorta;
    return _nueva.text == _repetida.text ? null : t.contrasenasNoCoinciden;
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    var error = _errorDeCampos(t);
    if (error != null) {
      setState(() => _error = error);
      return;
    }
    final obligatorio = ref.read(sesionProvider).debeCambiarClave;
    final mensajes = ScaffoldMessenger.of(context);
    final enrutador = GoRouter.of(context);
    setState(() {
      _enviando = true;
      _error = null;
    });
    try {
      await ref.read(servicioDeAutenticacionProvider).cambiarContrasena(_actual.text, _nueva.text);
    } on ErrorDelServidor catch (e) {
      // En un 400 el servidor no dice qué campo falló con palabras: se explican las causas posibles.
      error = e.estado == 400 ? t.contrasenaRechazada : e.detalle;
    } catch (_) {
      error = t.errorGuardar;
    }
    if (!mounted) return;
    if (error != null) {
      setState(() {
        _enviando = false;
        _error = error;
      });
      return;
    }
    mensajes.showSnackBar(SnackBar(content: Text(t.contrasenaCambiada)));
    obligatorio || !enrutador.canPop() ? enrutador.go(pantallaInicialPorRol[ref.read(sesionProvider).rol!]!) : enrutador.pop();
  }

  Widget _campo(String etiqueta, TextEditingController c) =>
      CampoDeTexto(etiqueta: etiqueta, controlador: c, habilitado: !_enviando, oculto: true);

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final obligatorio = ref.watch(sesionProvider.select((s) => s.debeCambiarClave));
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: !obligatorio,
        title: Text(t.cambiarContrasena),
        actions: [
          if (obligatorio)
            TextButton(
                onPressed: () => ref.read(servicioDeAutenticacionProvider).cerrar(), child: Text(t.cerrarSesion)),
        ],
      ),
      body: SafeArea(
        top: false,
        child: AnchoDeLectura(
          child: PlantillaDeFormulario(
            enviando: _enviando,
            error: _error,
            accion: t.guardar,
            alEnviar: _guardar,
            campos: [
              if (obligatorio) Text(t.cambiaLaTemporal),
              _campo(t.contrasenaActual, _actual),
              _campo(t.contrasenaNueva, _nueva),
              _campo(t.contrasenaRepetida, _repetida),
            ],
          ),
        ),
      ),
    );
  }
}
