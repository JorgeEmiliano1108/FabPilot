import 'package:flutter/material.dart';

import '../../../../l10n/textos.dart';
import '../../../../nucleo/tema/tokens.dart';
import '../../../../ui/moleculas/moleculas.dart';

class AccesoASeccion extends StatelessWidget {
  const AccesoASeccion({super.key, 
    required this.icono,
    required this.titulo,
    required this.detalle,
    required this.alTocar,
  });
  final IconData icono;
  final String titulo, detalle;
  final VoidCallback alTocar;

  @override
  Widget build(BuildContext context) => Card(
    child: ListTile(
      leading: Icon(icono),
      title: Text(titulo),
      subtitle: detalle.isEmpty ? null : Text(detalle),
      trailing: const Icon(Icons.chevron_right),
      onTap: alTocar,
    ),
  );
}

class TodoEnOrden extends StatelessWidget {
  const TodoEnOrden({super.key, required this.t});
  final Textos t;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(Tokens.e4),
      decoration: BoxDecoration(
        color: esquema.surfaceContainerLowest,
        border: Border.all(color: esquema.outline),
        borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.check_circle_outline, color: esquema.primary),
              const SizedBox(width: Tokens.e2),
              Expanded(
                child: Text(
                  t.hubTodoEnOrden,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
            ],
          ),
          const SizedBox(height: Tokens.e2),
          Text(
            t.hubTodoEnOrdenDetalle,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      ),
    );
  }
}

class FilaDeError extends StatelessWidget {
  const FilaDeError({super.key, required this.t, required this.alReintentar});
  final Textos t;
  final VoidCallback alReintentar;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: Tokens.e2),
    child: Row(
      children: [
        const Icon(Icons.error_outline, size: 18),
        const SizedBox(width: Tokens.e1),
        Expanded(
          child: Text(
            t.errorGuardar,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ),
        TextButton(onPressed: alReintentar, child: Text(t.reintentar)),
      ],
    ),
  );
}

class MaquinaNoEncontrada extends StatelessWidget {
  const MaquinaNoEncontrada({super.key, required this.alVolver});
  final VoidCallback alVolver;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Padding(
      padding: const EdgeInsets.all(Tokens.margenLateral),
      child: EstadoVacio(
        icono: Icons.precision_manufacturing_outlined,
        mensaje: t.hubMaquinaNoEncontrada,
        accion: t.volver,
        alAccionar: alVolver,
      ),
    );
  }
}
