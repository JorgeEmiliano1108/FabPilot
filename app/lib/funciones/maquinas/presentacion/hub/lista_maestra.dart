import 'package:flutter/material.dart';

import '../../../../l10n/textos.dart';
import '../../../../nucleo/datos/modelos.dart';
import '../../../../nucleo/tema/tokens.dart';
import '../../../../ui/atomos/atomos.dart';
import '../../../../ui/moleculas/moleculas.dart';

class ListaMaestraDeMaquinas extends StatefulWidget {
  const ListaMaestraDeMaquinas({super.key, required this.maquinas, required this.seleccionada, required this.alElegir});
  final List<MaquinaPanel> maquinas;
  final int seleccionada;
  final ValueChanged<MaquinaPanel> alElegir;

  @override
  State<ListaMaestraDeMaquinas> createState() => _EstadoListaMaestra();
}

class _EstadoListaMaestra extends State<ListaMaestraDeMaquinas> {
  final _busqueda = TextEditingController();

  @override
  void dispose() {
    _busqueda.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final filtro = _busqueda.text.trim().toLowerCase();
    final visibles = widget.maquinas.where((m) => m.nombre.toLowerCase().contains(filtro)).toList();
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.margenLateral, Tokens.margenLateral, Tokens.e2),
        child: TextField(
          controller: _busqueda,
          onChanged: (_) => setState(() {}),
          decoration: InputDecoration(labelText: t.buscarMaquina, prefixIcon: const Icon(Icons.search)),
        ),
      ),
      Expanded(
        child: visibles.isEmpty
            ? EstadoVacio(icono: Icons.precision_manufacturing_outlined, mensaje: t.ningunaMaquina)
            : ListView.builder(
                itemCount: visibles.length,
                itemBuilder: (_, i) {
                  final m = visibles[i];
                  return ListTile(
                    selected: m.id == widget.seleccionada,
                    leading: m.esModoBasico
                        ? const Icon(Icons.event_repeat)
                        : IconoDeRiesgo(nivel: nivelDeRiesgoDesde(m.nivelDeRiesgo)),
                    title: Text(m.nombre, maxLines: 1, overflow: TextOverflow.ellipsis),
                    subtitle: Text('${m.marca} ${m.modelo}'.trim(), maxLines: 1, overflow: TextOverflow.ellipsis),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => widget.alElegir(m),
                  );
                },
              ),
      ),
    ]);
  }
}
