import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

/// Campo de formulario (DESIGN.md §5): etiqueta siempre visible, error debajo con icono y ayuda debajo. Con `oculto` (contraseñas)
/// empieza tapado y tiene un botón de 48 dp con etiqueta para mostrar u ocultar (MASVS).
class CampoDeTexto extends StatefulWidget {
  const CampoDeTexto({
    super.key,
    required this.etiqueta,
    required this.controlador,
    this.error,
    this.ayuda,
    this.oculto = false,
    this.habilitado = true,
    this.teclado,
    this.autocompletado,
    this.alCambiar,
    this.maxCaracteres,
    this.maxLineas,
  });
  final String etiqueta;
  final TextEditingController controlador;
  final String? error, ayuda;
  final bool oculto, habilitado;
  final TextInputType? teclado;
  final Iterable<String>? autocompletado;
  final ValueChanged<String>? alCambiar;
  /// Límite duro de caracteres (p. ej. 500 en la nota técnica) y altura máxima del campo.
  final int? maxCaracteres, maxLineas;

  @override
  State<CampoDeTexto> createState() => _EstadoCampo();
}

class _EstadoCampo extends State<CampoDeTexto> {
  bool _visible = false;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    final error = widget.error;
    return TextField(
      controller: widget.controlador,
      enabled: widget.habilitado,
      obscureText: widget.oculto && !_visible,
      keyboardType: widget.teclado,
      autofillHints: widget.autocompletado,
      onChanged: widget.alCambiar,
      maxLength: widget.maxCaracteres,
      maxLines: widget.maxLineas ?? 1,
      decoration: InputDecoration(
        labelText: widget.etiqueta,
        floatingLabelBehavior: FloatingLabelBehavior.always,
        helperText: widget.ayuda,
        helperMaxLines: 3,
        // La ayuda explica por qué algo está apagado: color pleno (el atenuado daba 4.32:1).
        helperStyle: TextStyle(color: esquema.onSurface),
        error: error == null
            ? null
            : Semantics(
                // Región viva: el lector de pantalla anuncia el error al aparecer (WCAG 4.1.3).
                liveRegion: true,
                container: true,
                label: error,
                excludeSemantics: true,
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Icon(Icons.error_outline, size: 16, color: esquema.error),
                  const SizedBox(width: Tokens.e1),
                  Expanded(child: Text(error, style: TextStyle(color: esquema.error))),
                ]),
              ),
        suffixIcon: widget.oculto
            ? IconButton(
                tooltip: _visible ? t.ocultarContrasena : t.mostrarContrasena,
                icon: Icon(_visible ? Icons.visibility_off : Icons.visibility),
                onPressed: () => setState(() => _visible = !_visible),
              )
            : null,
      ),
    );
  }
}
