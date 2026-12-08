import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import 'banner_de_estado.dart';

/// Aviso de datos cacheados: dice la antigüedad cuando se conoce y nunca la inventa.
class BannerDeDatosGuardados extends StatelessWidget {
  const BannerDeDatosGuardados({super.key, this.actualizadoEn});
  final DateTime? actualizadoEn;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final cuando = actualizadoEn;
    final mensaje = cuando == null
        ? t.bannerSinConexion
        : () {
            final minutos = DateTime.now().difference(cuando).inMinutes;
            return minutos < 60
                ? t.datosGuardadosHaceMinutos(minutos.clamp(1, 59))
                : t.datosGuardadosHaceHoras(
                    DateTime.now().difference(cuando).inHours,
                  );
          }();
    return BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: mensaje);
  }
}
