import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

/// Contenido común: con `cargando`, el indicador va DENTRO del botón junto al texto (DESIGN.md §5) y el botón no responde.
Widget _contenido(String texto, IconData? icono, bool cargando) => Row(mainAxisSize: MainAxisSize.min, children: [
      if (cargando)
        const SizedBox.square(dimension: 18, child: CircularProgressIndicator(strokeWidth: 2))
      else if (icono != null)
        Icon(icono, size: 18),
      if (cargando || icono != null) const SizedBox(width: Tokens.e2),
      Flexible(child: Text(texto, textAlign: TextAlign.center)),
    ]);

/// Mientras carga, el lector de pantalla oye «`texto`, en curso» y el botón queda inactivo.
Widget _anunciar(BuildContext context, String texto, bool cargando, Widget boton) => cargando
    ? Semantics(button: true, enabled: false, label: Textos.of(context).enProgreso(texto), excludeSemantics: true, child: boton)
    : boton;

/// Botón principal (DESIGN.md §5): relleno `primary`, 48 dp de alto (56 dp en planta, P3). Sin `alPulsar` está deshabilitado.
class BotonPrincipal extends StatelessWidget {
  const BotonPrincipal({super.key, required this.texto, this.alPulsar, this.cargando = false, this.icono, this.planta = false});
  final String texto;
  final VoidCallback? alPulsar;
  final bool cargando, planta;
  final IconData? icono;

  @override
  Widget build(BuildContext context) {
    final alto = planta ? Tokens.objetivoPlanta : Tokens.objetivoMinimo;
    return _anunciar(context, texto, cargando, FilledButton(
      style: FilledButton.styleFrom(minimumSize: Size(alto, alto)),
      onPressed: cargando ? null : alPulsar,
      child: _contenido(texto, icono, cargando),
    ));
  }
}

/// Botón secundario: contorno `outline`, mismo tamaño que el principal.
class BotonSecundario extends StatelessWidget {
  const BotonSecundario({super.key, required this.texto, this.alPulsar, this.cargando = false, this.icono, this.planta = false});
  final String texto;
  final VoidCallback? alPulsar;
  final bool cargando, planta;
  final IconData? icono;

  @override
  Widget build(BuildContext context) {
    final alto = planta ? Tokens.objetivoPlanta : Tokens.objetivoMinimo;
    return _anunciar(context, texto, cargando, OutlinedButton(
      style: OutlinedButton.styleFrom(minimumSize: Size(alto, alto)),
      onPressed: cargando ? null : alPulsar,
      child: _contenido(texto, icono, cargando),
    ));
  }
}

/// Botón destructivo: texto y contorno en `error`. La separación de 16 dp respecto del principal la pone quien los coloca (moléculas).
class BotonDestructivo extends StatelessWidget {
  const BotonDestructivo({super.key, required this.texto, this.alPulsar, this.cargando = false, this.icono, this.planta = false});
  final String texto;
  final VoidCallback? alPulsar;
  final bool cargando, planta;
  final IconData? icono;

  @override
  Widget build(BuildContext context) {
    final alto = planta ? Tokens.objetivoPlanta : Tokens.objetivoMinimo;
    final error = Theme.of(context).colorScheme.error;
    return _anunciar(context, texto, cargando, OutlinedButton(
      style: OutlinedButton.styleFrom(minimumSize: Size(alto, alto), foregroundColor: error, side: BorderSide(color: error)),
      onPressed: cargando ? null : alPulsar,
      child: _contenido(texto, icono, cargando),
    ));
  }
}
