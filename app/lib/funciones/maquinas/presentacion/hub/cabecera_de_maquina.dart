import 'package:flutter/material.dart';

import '../../../../l10n/textos.dart';
import '../../../../nucleo/datos/modelos.dart';
import '../../../../nucleo/tema/tokens.dart';
import '../../../../ui/atomos/atomos.dart';
import '../../../../ui/moleculas/moleculas.dart';

class CabeceraDeMaquina extends StatelessWidget {
  const CabeceraDeMaquina({super.key, required this.maquina, required this.alActualizar});
  final MaquinaPanel maquina;
  final VoidCallback alActualizar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final tema = Theme.of(context);
    final nivel = nivelDeRiesgoDesde(maquina.nivelDeRiesgo);
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        Tokens.margenLateral,
        Tokens.margenLateral,
        Tokens.margenLateral,
        0,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  maquina.nombre,
                  style: tema.textTheme.headlineSmall,
                ),
              ),
              IconButton(
                tooltip: t.actualizar,
                icon: const Icon(Icons.refresh_outlined),
                onPressed: alActualizar,
              ),
            ],
          ),
          if (maquina.marca.isNotEmpty || maquina.modelo.isNotEmpty)
            Text(
              '${maquina.marca} ${maquina.modelo}'.trim(),
              style: tema.textTheme.bodyMedium,
            ),
          const SizedBox(height: Tokens.e2),
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: Tokens.e2,
            runSpacing: Tokens.e1,
            children: [
              ChipDeEstado(estado: maquina.esModoBasico
                  ? EstadoDeDominio.modoBasico
                  : maquina.esMuda
                      ? EstadoDeDominio.maquinaMuda
                      : estadoDeRiesgo(nivel)),
              Text(
                maquina.esModoBasico
                    ? t.modoBasicoBanner
                    : maquina.puntaje == null
                        ? t.hubSinPuntaje
                        : t.puntajeContraUmbral(
                            maquina.puntaje!.toStringAsFixed(2),
                            maquina.umbral.toStringAsFixed(2),
                          ),
                style: tema.textTheme.bodyMedium,
              ),
            ],
          ),
          // DT-86: la antigüedad real solo existe en Modo Predictivo; en Básico no hay lecturas.
          if (!maquina.esModoBasico && maquina.ultimaLectura != null) ...[
            const SizedBox(height: Tokens.e1),
            AntiguedadDeLectura(marca: maquina.ultimaLectura!),
          ],
          // ND-03: la calidad del día es una cifra neutra; sin rechazos se dice.
          if (maquina.calidad != null) ...[
            const SizedBox(height: Tokens.e1),
            Text(maquina.calidad!.rechazadas == 0
                ? t.sinRechazos
                : t.rechazoDelDia((maquina.calidad!.porcentajeRechazo * 100).round(),
                    maquina.calidad!.motivos.isEmpty ? '' : maquina.calidad!.motivos.first.motivo)),
          ],
          if (!maquina.esModoBasico && maquina.puntaje != null) ...[
            const SizedBox(height: Tokens.e2),
            BarraDeRiesgo(
              puntaje: maquina.puntaje!,
              umbral: maquina.umbral,
              nivel: nivel,
            ),
          ],
          const SizedBox(height: Tokens.e2),
          Text(
            t.hubRiesgoExplicacion,
            style: tema.textTheme.bodyMedium?.copyWith(
              color: tema.colorScheme.onSurfaceVariant,
            ),
          ),
        ],
      ),
    );
  }
}
