import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/reloj.dart';
import '../../../nucleo/sesion/autenticacion.dart';
import '../../../ui/organismos/organismos.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../datos/diagnostico.dart';
import 'dialogo_diagnostico.dart';
import 'mensajes_de_acceso.dart';

/// P1 · Inicio de sesión (DESIGN.md §8, RF-01). La página valida, llama al servicio y decide el mensaje; los campos son el
/// organismo `CamposDeAcceso` y la plantilla aporta el banner y la acción (ADR 0022).
/// Al acceder, la sesión cambia y el enrutador lleva a la pantalla inicial del rol.
class PantallaInicioSesion extends ConsumerStatefulWidget {
  const PantallaInicioSesion({super.key});

  @override
  ConsumerState<PantallaInicioSesion> createState() => _EstadoInicioSesion();
}

class _EstadoInicioSesion extends ConsumerState<PantallaInicioSesion> {
  final _correo = TextEditingController();
  final _contrasena = TextEditingController();
  String? _errorCorreo, _errorContrasena, _error;
  bool _enviando = false;

  @override
  void dispose() {
    _correo.dispose();
    _contrasena.dispose();
    super.dispose();
  }

  Future<void> _acceder() async {
    if (_enviando) return;
    final t = Textos.of(context);
    setState(() {
      _errorCorreo = errorDeCorreo(t, _correo.text);
      _errorContrasena = errorDeContrasena(t, _contrasena.text);
      _error = null;
    });
    if (_errorCorreo != null || _errorContrasena != null) return;
    setState(() => _enviando = true);
    try {
      await ref.read(servicioDeAutenticacionProvider).iniciar(_correo.text.trim(), _contrasena.text);
    } catch (e) {
      if (!mounted) return;
      // El diagnóstico remoto (sin logs ni ADB) muestra la causa exacta y la versión que falló.
      ref.read(diagnosticoProvider.notifier).registrarError(e);
      _contrasena.clear(); // la contraseña no se queda en pantalla tras un fallo
      setState(() => _error = mensajeDeAcceso(t, e, ref.read(relojProvider)()));
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return AutofillGroup(
      child: PlantillaDeFormulario(
        error: _error,
        enviando: _enviando,
        accion: t.iniciarSesion,
        alEnviar: _acceder,
        campos: [
          // En tablet y escritorio el acceso no se estira: tarjeta centrada de 480 dp como máximo.
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: CamposDeAcceso(
                correo: _correo,
                contrasena: _contrasena,
                errorCorreo: _errorCorreo,
                errorContrasena: _errorContrasena,
                alVerDiagnostico: () => mostrarDiagnostico(context),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
