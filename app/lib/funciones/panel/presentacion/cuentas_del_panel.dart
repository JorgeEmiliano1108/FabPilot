import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/moleculas/dialogo_de_confirmacion.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../datos/panel_providers.dart';

/// R-05: las cuentas de la plataforma y su acceso (DT-135).
class CuentasDelPanel extends ConsumerWidget {
  const CuentasDelPanel({super.key});

  Future<void> _cambiarEstado(BuildContext context, WidgetRef ref, CuentaDePlataforma c) async {
    final t = Textos.of(context);
    final confirmado = await mostrarConfirmacion(context,
        titulo: c.activa ? t.desactivarCuenta : t.reactivarCuenta,
        resumen: [c.correo],
        consecuencia: c.activa ? t.desactivarCuentaConsecuencia : t.reactivarCuentaConsecuencia,
        confirmar: c.activa ? t.desactivar : t.reactivar,
        destructivo: c.activa);
    if (!confirmado || !context.mounted) return;
    try {
      await ref.read(accionesDelPanelProvider).cambiarEstadoDeCuenta(c.id, activa: !c.activa);
    } catch (e) {
      if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mensajeHumano(e))));
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    return PlantillaDeLista(
      estado: estadoDesdeAsync(ref.watch(cuentasPlataformaProvider)),
      mensajeVacio: t.sinUsuarios,
      iconoVacio: Icons.people_outline,
      alReintentar: () => ref.invalidate(cuentasPlataformaProvider),
      constructor: (cuentas) => Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: Column(children: [
          for (final c in cuentas)
            ListTile(
              title: Text(c.correo),
              subtitle: Text([
                c.rol == 'R-05' ? t.rolR05 : t.rolR04,
                if (c.pyme != null) c.pyme!,
                if (!c.activa) t.cuentaDesactivada,
              ].join(' · ')),
              trailing: c.propia
                  ? null
                  : IconButton(
                      tooltip: c.activa ? t.desactivarCuenta : t.reactivarCuenta,
                      icon: Icon(c.activa ? Icons.person_off_outlined : Icons.person_add_alt),
                      onPressed: () => _cambiarEstado(context, ref, c),
                    ),
            ),
        ]),
      ),
    );
  }
}
