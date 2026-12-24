import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

/// Selector de máquina (DESIGN.md P3): campo que abre una lista con búsqueda; sugiere la última usada; sin texto libre (§9, reconocer en
/// vez de recordar). Recibe solo los nombres de la PYME de la sesión.
class SelectorDeMaquina extends StatelessWidget {
  const SelectorDeMaquina({super.key, required this.maquinas, required this.alElegir, this.seleccion, this.sugerida, this.error});
  final List<String> maquinas;
  final ValueChanged<String> alElegir;
  final String? seleccion, sugerida, error;

  Future<void> _abrir(BuildContext context) async {
    final elegida = await showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      builder: (c) => _Lista(maquinas: maquinas, sugerida: sugerida),
    );
    if (elegida != null) alElegir(elegida);
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    return Semantics(
      button: true,
      label: '${t.maquina}: ${seleccion ?? t.elegirMaquina}${error != null ? '. $error' : ''}',
      excludeSemantics: true,
      child: InkWell(
        onTap: () => _abrir(context),
        child: InputDecorator(
          isEmpty: seleccion == null,
          decoration: InputDecoration(
            labelText: t.maquina,
            floatingLabelBehavior: FloatingLabelBehavior.always,
            errorText: error,
            suffixIcon: const Icon(Icons.arrow_drop_down),
            constraints: const BoxConstraints(minHeight: Tokens.objetivoPlanta),
          ),
          child: Text(seleccion ?? t.elegirMaquina, style: TextStyle(color: seleccion == null ? esquema.onSurfaceVariant : esquema.onSurface)),
        ),
      ),
    );
  }
}

class _Lista extends StatefulWidget {
  const _Lista({required this.maquinas, this.sugerida});
  final List<String> maquinas;
  final String? sugerida;

  @override
  State<_Lista> createState() => _EstadoLista();
}

class _EstadoLista extends State<_Lista> {
  String _filtro = '';

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final f = _filtro.toLowerCase();
    final visibles = [for (final m in widget.maquinas) if (m.toLowerCase().contains(f)) m];
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: TextField(
              // Con pocas máquinas se tocan directo; el teclado solo tapaba la lista.
              autofocus: widget.maquinas.length > 6,
              decoration: InputDecoration(labelText: t.buscarMaquina, prefixIcon: const Icon(Icons.search)),
              onChanged: (v) => setState(() => _filtro = v),
            ),
          ),
          if (visibles.isEmpty)
            Padding(padding: const EdgeInsets.all(Tokens.e6), child: Text(t.ningunaMaquina, textAlign: TextAlign.center))
          else
            Flexible(
              child: ListView(shrinkWrap: true, children: [
                for (final m in visibles)
                  ListTile(
                    minTileHeight: Tokens.objetivoPlanta,
                    title: Text(m),
                    subtitle: m == widget.sugerida ? Text(t.ultimaUsada) : null,
                    onTap: () => Navigator.of(context).pop(m),
                  ),
              ]),
            ),
        ]),
      ),
    );
  }
}
