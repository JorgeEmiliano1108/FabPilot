import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';

/// Búsqueda y chips de filtro (DESIGN.md P2). Una sola fila desplazable; la búsqueda conserva el teclado.
class BarraDeFiltros extends StatefulWidget {
  const BarraDeFiltros({super.key, required this.busqueda, required this.alBuscar, required this.filtros,
    required this.seleccion, required this.alFiltrar, this.etiquetaBusqueda, this.mostrarBusqueda = true});
  final String busqueda, seleccion;
  final ValueChanged<String> alBuscar, alFiltrar;
  final List<String> filtros;
  final String? etiquetaBusqueda;
  final bool mostrarBusqueda;

  @override
  State<BarraDeFiltros> createState() => _EstadoBarraDeFiltros();
}

class _EstadoBarraDeFiltros extends State<BarraDeFiltros> {
  late final TextEditingController _controlador = TextEditingController(text: widget.busqueda);

  @override
  void didUpdateWidget(covariant BarraDeFiltros viejo) {
    super.didUpdateWidget(viejo);
    if (viejo.busqueda != widget.busqueda && _controlador.text != widget.busqueda) _controlador.text = widget.busqueda;
  }

  @override
  void dispose() {
    _controlador.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          if (widget.mostrarBusqueda) TextField(
            controller: _controlador,
            onChanged: widget.alBuscar,
            decoration: InputDecoration(
              prefixIcon: const Icon(Icons.search),
              labelText: widget.etiquetaBusqueda,
              border: const OutlineInputBorder(),
              isDense: true,
            ),
          ),
          if (widget.mostrarBusqueda) const SizedBox(height: Tokens.e3),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(children: [
              for (final f in widget.filtros) Padding(
                padding: const EdgeInsets.only(right: Tokens.e2),
                child: FilterChip(label: Text(f), selected: f == widget.seleccion, onSelected: (_) => widget.alFiltrar(f)),
              ),
            ]),
          ),
        ]),
      );
}
