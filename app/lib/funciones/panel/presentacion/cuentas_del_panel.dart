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

  Future<void> _restablecer(BuildContext context, WidgetRef ref, CuentaDePlataforma c) async {
    final t = Textos.of(context);
    final avisos = ScaffoldMessenger.of(context);
    final clave = await showDialog<String>(context: context, builder: (_) => _DialogoDeClave(correo: c.correo));
    if (clave == null || !context.mounted) return;
    try {
      await ref.read(accionesDelPanelProvider).restablecerClave(c.id, clave);
      avisos.showSnackBar(SnackBar(content: Text(t.claveRestablecida)));
    } catch (e) {
      avisos.showSnackBar(SnackBar(content: Text(mensajeHumano(e))));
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
            // Las acciones van debajo: al lado estrechaban el correo hasta partirlo (387 dp, letra al 200 %).
            ListTile(
              // El único corte permitido es tras la arroba; lo que se lee en voz alta es el correo tal cual.
              title: Text(c.correo.replaceFirst('@', '@\u200B'), semanticsLabel: c.correo),
              subtitle: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text([
                  c.rol == 'R-05' ? t.rolR05 : t.rolR04,
                  if (c.pyme != null) c.pyme!,
                  if (!c.activa) t.cuentaDesactivada,
                ].join(' · ')),
                if (!c.propia)
                  Wrap(spacing: Tokens.e2, children: [
                    IconButton(
                      tooltip: t.restablecerClave,
                      icon: const Icon(Icons.key_outlined),
                      onPressed: () => _restablecer(context, ref, c),
                    ),
                    IconButton(
                      tooltip: c.activa ? t.desactivarCuenta : t.reactivarCuenta,
                      icon: Icon(c.activa ? Icons.person_off_outlined : Icons.person_add_alt),
                      onPressed: () => _cambiarEstado(context, ref, c),
                    ),
                  ]),
              ]),
            ),
        ]),
      ),
    );
  }
}

/// Pide la contraseña temporal. Va oculta y solo sale de aquí hacia el servidor.
class _DialogoDeClave extends StatefulWidget {
  const _DialogoDeClave({required this.correo});
  final String correo;

  @override
  State<_DialogoDeClave> createState() => _EstadoDialogoDeClave();
}

class _EstadoDialogoDeClave extends State<_DialogoDeClave> {
  final _clave = TextEditingController();

  @override
  void dispose() {
    _clave.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return AlertDialog(
      title: Text(t.restablecerClave),
      scrollable: true,
      content: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(widget.correo),
        const SizedBox(height: Tokens.e2),
        Text(t.restablecerClaveConsecuencia),
        const SizedBox(height: Tokens.e3),
        TextField(controller: _clave, obscureText: true, autofocus: true, decoration: InputDecoration(labelText: t.claveTemporal)),
      ]),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(t.cancelar)),
        FilledButton(
          onPressed: () {
            if (_clave.text.isNotEmpty) Navigator.of(context).pop(_clave.text);
          },
          child: Text(t.restablecer),
        ),
      ],
    );
  }
}
