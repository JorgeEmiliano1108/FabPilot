import 'package:flutter/material.dart';

import '../../nucleo/demo/modelos.dart';
import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

String montoMxn(double v) => '\$${v.toStringAsFixed(2)} MXN';

/// Detalle de un borrador (P5): etiqueta de «aún no comprado», repuesto, cantidad, monto, máquina y origen.
class ResumenDeBorrador extends StatelessWidget {
  const ResumenDeBorrador({super.key, required this.borrador, this.alVerAlerta});
  final BorradorDemo borrador;
  final VoidCallback? alVerAlerta;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Container(
            width: double.infinity,
            decoration: BoxDecoration(color: esquema.primaryContainer, borderRadius: BorderRadius.circular(Tokens.rRadioCampo)),
            padding: const EdgeInsets.all(Tokens.e2),
            child: Text(t.propuestoIA, style: TextStyle(color: esquema.onPrimaryContainer)),
          ),
          const SizedBox(height: Tokens.e4),
          Text(borrador.repuestoNombre ?? borrador.descripcion, style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: Tokens.e2),
          Text('${t.cantidad}: ${borrador.cantidad}', style: Theme.of(context).textTheme.bodyLarge),
          Text('${t.monto}: ${montoMxn(borrador.monto)}', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: Tokens.e2),
          Text('${t.maquina}: ${borrador.maquinaNombre}', style: Theme.of(context).textTheme.bodyMedium),
          Text(fechaCorta(borrador.creadoEn), style: Theme.of(context).textTheme.bodySmall),
          if (alVerAlerta != null && borrador.alertaId != null) ...[
            const SizedBox(height: Tokens.e3),
            BotonSecundario(texto: t.verAlerta, alPulsar: alVerAlerta),
          ],
          if (borrador.estado != 'pendiente') ...[
            const SizedBox(height: Tokens.e3),
            ChipDeEstado(estado: borrador.estado == 'aprobado' ? EstadoDeDominio.aprobado : EstadoDeDominio.rechazado),
          ],
        ]),
      ),
    );
  }
}
