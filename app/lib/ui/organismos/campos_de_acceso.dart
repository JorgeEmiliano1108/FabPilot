import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Organismo P1 (ADR 0022): encabezado y campos del acceso, con el error de cada campo.
/// Es puro: recibe los controladores y los mensajes, y no lee providers, red ni sesión. La página lo coloca dentro de
/// `PlantillaDeFormulario`, que aporta el banner general, el desplazamiento y la acción de envío.
class CamposDeAcceso extends StatelessWidget {
  const CamposDeAcceso({
    super.key,
    required this.correo,
    required this.contrasena,
    this.errorCorreo,
    this.errorContrasena,
    this.alVerDiagnostico,
  });
  final TextEditingController correo, contrasena;
  final String? errorCorreo, errorContrasena;

  /// Abre el informe de diagnóstico (versión, servidor, último error, prueba de conexión).
  final VoidCallback? alVerDiagnostico;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final estilos = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: Tokens.e8),
        Semantics(header: true, child: Text(t.nombreApp, style: estilos.headlineSmall, textAlign: TextAlign.center)),
        const SizedBox(height: Tokens.e2),
        Text(t.tituloInicioSesion, style: estilos.titleMedium, textAlign: TextAlign.center),
        const SizedBox(height: Tokens.e8),
        CampoDeTexto(
          etiqueta: t.correoElectronico,
          controlador: correo,
          teclado: TextInputType.emailAddress,
          autocompletado: const [AutofillHints.email, AutofillHints.username],
          error: errorCorreo,
        ),
        const SizedBox(height: Tokens.e4),
        CampoDeTexto(
          etiqueta: t.contrasena,
          controlador: contrasena,
          oculto: true,
          autocompletado: const [AutofillHints.password],
          error: errorContrasena,
        ),
        const SizedBox(height: Tokens.e4),
        TextButton(
          onPressed: alVerDiagnostico,
          style: TextButton.styleFrom(minimumSize: const Size(Tokens.objetivoMinimo, Tokens.objetivoMinimo)),
          child: Text(t.problemasParaEntrar, style: estilos.bodyMedium, textAlign: TextAlign.center),
        ),
      ],
    );
  }
}
