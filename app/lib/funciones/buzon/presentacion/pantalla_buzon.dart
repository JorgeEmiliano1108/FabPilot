import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../datos/buzon_providers.dart';

/// El mismo tope que valida el servidor.
const _largoMaximo = 1000;

/// RF-35: donde el Administrador y el Técnico escriben una recomendación sobre la app.
class PantallaBuzon extends ConsumerStatefulWidget {
  const PantallaBuzon({super.key});

  @override
  ConsumerState<PantallaBuzon> createState() => _EstadoBuzon();
}

class _EstadoBuzon extends ConsumerState<PantallaBuzon> {
  final _texto = TextEditingController();
  bool _enviando = false;
  String? _errorDelCampo, _errorDeEnvio;

  @override
  void dispose() {
    _texto.dispose();
    super.dispose();
  }

  Future<void> _enviar() async {
    final t = Textos.of(context);
    final texto = _texto.text.trim();
    setState(() {
      _errorDelCampo = texto.isEmpty ? t.recomendacionVacia : null;
      _errorDeEnvio = null;
    });
    if (texto.isEmpty) return;
    setState(() => _enviando = true);
    try {
      await ref.read(enviarRecomendacionProvider)(texto);
      if (!mounted) return;
      _texto.clear();
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.recomendacionEnviada)));
    } catch (e) {
      if (!mounted) return;
      // El texto se queda en el campo: en planta la señal falla a menudo.
      setState(() => _errorDeEnvio = e is ErrorDelServidor && e.detalle.isNotEmpty ? e.detalle : t.recomendacionNoEnviada);
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return PlantillaDeFormulario(
      planta: true,
      enviando: _enviando,
      error: _errorDeEnvio,
      accion: t.enviar,
      alEnviar: _enviar,
      campos: [
        Text(t.buzonIntroduccion),
        // Texto suelto y no `ayuda` del campo, que corta a las tres líneas: este aviso se lee entero.
        Text(t.buzonAviso),
        CampoDeTexto(
          etiqueta: t.tuRecomendacion,
          controlador: _texto,
          habilitado: !_enviando,
          error: _errorDelCampo,
          teclado: TextInputType.multiline,
          maxCaracteres: _largoMaximo,
          maxLineas: 6,
        ),
      ],
    );
  }
}
