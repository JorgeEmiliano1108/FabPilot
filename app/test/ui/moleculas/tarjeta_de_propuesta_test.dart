// Rebanada XAI: TarjetaDePropuesta. Estados, transparencia de origen, igualdad de
// peso en la decisión y accesibilidad (ADR 0022, DESIGN §1 y §5).
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tokens.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../banco.dart';

void main() {
  PropuestaDeAgente propuesta({
    EstadoDePropuesta estado = EstadoDePropuesta.propuesta,
    String antiguedad = 'hace 4 min',
    String decididaPor = '',
    String decididaEn = '',
    String motivo = '',
    String mensaje = '',
    List<EvidenciaDePropuesta> evidencias = const [],
  }) => PropuestaDeAgente(
    estado: estado,
    titulo: 'Rodamiento 6205-2RS',
    detalle: '1 pieza · \$1,250.00 MXN',
    contexto: 'Torno CNC 03 · Alerta A-118',
    antiguedad: antiguedad,
    decididaPor: decididaPor,
    decididaEn: decididaEn,
    motivoDeRechazo: motivo,
    mensaje: mensaje,
    evidencias: evidencias,
  );

  group('TarjetaDePropuesta', () {
    // Visto en el teléfono (387 dp, letra al 200 %): «Rechazar» se partía como «Rechaz/ar».
    testWidgets('con letra grande, Aprobar y Rechazar no parten la palabra', (t) async {
      await montarComponente(
        t,
        SingleChildScrollView(child: TarjetaDePropuesta(propuesta: propuesta(), alAprobar: () {}, alRechazar: () {})),
        escala: 2,
        tam: const Size(387, 860),
      );

      for (final palabra in ['Aprobar', 'Rechazar']) {
        expect(t.getSize(find.text(palabra)).height, lessThan(2 * 14 * 2), reason: '$palabra cabe en una línea');
      }
      expect(t.getSize(find.byKey(const Key('aprobar'))), t.getSize(find.byKey(const Key('rechazar'))));
    });

    testWidgets('propuesta: origen de IA, evidencia y botones de igual peso', (
      t,
    ) async {
      var aprobados = 0, rechazados = 0, abiertas = 0;
      await montarComponente(
        t,
        TarjetaDePropuesta(
          propuesta: propuesta(
            evidencias: [
              EvidenciaDePropuesta(
                referencia: 'L-20481',
                alAbrir: () => abiertas++,
              ),
              const EvidenciaDePropuesta(referencia: 'P-318'),
            ],
          ),
          alAprobar: () => aprobados++,
          alRechazar: () => rechazados++,
        ),
        tam: const Size(412, 800),
      );

      expect(
        find.text('Sugerencia del asistente · No ejecutada · hace 4 min'),
        findsOneWidget,
      );
      expect(find.text('Rodamiento 6205-2RS'), findsOneWidget);
      expect(find.text('1 pieza · \$1,250.00 MXN'), findsOneWidget);
      expect(find.text('Basada en 2 datos citados'), findsOneWidget);
      // Solo la evidencia con destino es un botón; la otra es texto.
      expect(find.byType(ActionChip), findsOneWidget);
      await t.tap(find.byType(ActionChip));
      expect(abiertas, 1);

      final aprobar = t.getSize(find.byKey(const Key('aprobar')));
      final rechazar = t.getSize(find.byKey(const Key('rechazar')));
      expect(aprobar, rechazar);
      expect(aprobar.height, greaterThanOrEqualTo(Tokens.objetivoPlanta));

      await t.tap(find.byKey(const Key('aprobar')));
      await t.tap(find.byKey(const Key('rechazar')));
      expect(aprobados, 1);
      expect(rechazados, 1);
      await cumpleAccesibilidad(t);
    });

    testWidgets(
      'aprobada: sello humano, sin botones de decisión y borde sólido',
      (t) async {
        var bitacora = 0;
        await montarComponente(
          t,
          TarjetaDePropuesta(
            propuesta: propuesta(
              estado: EstadoDePropuesta.aprobada,
              decididaPor: 'Laura Ríos',
              decididaEn: '25 oct 14:32',
            ),
            alVerBitacora: () => bitacora++,
          ),
          tam: const Size(412, 800),
        );

        expect(
          find.text('Decidido por Laura Ríos · 25 oct 14:32'),
          findsOneWidget,
        );
        expect(find.byType(BordeDiscontinuo), findsNothing);
        expect(find.byKey(const Key('aprobar')), findsNothing);
        expect(find.byKey(const Key('rechazar')), findsNothing);
        await t.tap(find.text('Ver bitácora'));
        expect(bitacora, 1);
        await cumpleAccesibilidad(t);
      },
    );

    testWidgets('rechazada: conserva el motivo entre comillas', (t) async {
      await montarComponente(
        t,
        TarjetaDePropuesta(
          propuesta: propuesta(
            estado: EstadoDePropuesta.rechazada,
            decididaPor: 'Laura Ríos',
            decididaEn: '25 oct 14:32',
            motivo: 'El repuesto no corresponde a la falla',
          ),
        ),
        tam: const Size(412, 800),
      );
      expect(
        find.text('«El repuesto no corresponde a la falla»'),
        findsOneWidget,
      );
      expect(find.byKey(const Key('aprobar')), findsNothing);
    });

    testWidgets('en proceso: progreso real y ninguna acción de decisión', (
      t,
    ) async {
      await montarComponente(
        t,
        TarjetaDePropuesta(
          propuesta: propuesta(
            estado: EstadoDePropuesta.enProceso,
            antiguedad: '',
          ),
        ),
        tam: const Size(412, 800),
      );
      expect(find.byType(IndicadorDeProgreso), findsOneWidget);
      expect(
        find.text('El asistente está analizando la alerta…'),
        findsWidgets,
      );
      expect(find.byKey(const Key('aprobar')), findsNothing);
    });

    testWidgets(
      'sin evidencia, exceso de límite y obsoleta: mensaje neutral, sin decisión',
      (t) async {
        for (final (estado, texto) in [
          (
            EstadoDePropuesta.sinEvidencia,
            'No hay datos suficientes para respaldar una propuesta.',
          ),
          (
            EstadoDePropuesta.excedeLimite,
            'El monto supera el límite de tu empresa. Gestiona la compra manualmente.',
          ),
          (EstadoDePropuesta.obsoleta, 'Esta propuesta ya no está vigente.'),
        ]) {
          await montarComponente(
            t,
            TarjetaDePropuesta(propuesta: propuesta(estado: estado)),
            tam: const Size(412, 800),
          );
          expect(find.text(texto), findsOneWidget);
          expect(find.byKey(const Key('aprobar')), findsNothing);
          expect(find.byKey(const Key('rechazar')), findsNothing);
        }
      },
    );

    testWidgets('error: mensaje humano y reintento opcional', (t) async {
      var reintentos = 0;
      await montarComponente(
        t,
        TarjetaDePropuesta(
          propuesta: propuesta(
            estado: EstadoDePropuesta.error,
            mensaje: 'La conexión se interrumpió.',
          ),
          alReintentar: () => reintentos++,
        ),
        tam: const Size(412, 800),
      );
      expect(
        find.text('El asistente no pudo completar la propuesta.'),
        findsOneWidget,
      );
      expect(find.text('La conexión se interrumpió.'), findsOneWidget);
      await t.tap(find.text('Reintentar'));
      expect(reintentos, 1);
    });

    testWidgets('texto al 200 % sin desbordes', (t) async {
      await montarComponente(
        t,
        TarjetaDePropuesta(
          propuesta: propuesta(
            evidencias: const [EvidenciaDePropuesta(referencia: 'L-20481')],
          ),
          alAprobar: () {},
          alRechazar: () {},
        ),
        escala: 2,
        tam: const Size(412, 1400),
      );
      expect(t.takeException(), isNull);
    });
  });

  group('Goldens de TarjetaDePropuesta', () {
    // La escala de grises demuestra que el origen no depende del color: el borde
    // discontinuo, el icono y el texto siguen distinguiendo la sugerencia.
    const grises = ColorFilter.matrix(<double>[
      0.2126,
      0.7152,
      0.0722,
      0,
      0,
      0.2126,
      0.7152,
      0.0722,
      0,
      0,
      0.2126,
      0.7152,
      0.0722,
      0,
      0,
      0,
      0,
      0,
      1,
      0,
    ]);

    for (final (nombre, brillo, escala, filtro) in [
      ('propuesta_claro', Brightness.light, 1.0, false),
      ('propuesta_oscuro', Brightness.dark, 1.0, false),
      ('propuesta_grises', Brightness.light, 1.0, true),
      ('propuesta_texto200', Brightness.light, 2.0, false),
    ]) {
      testWidgets(nombre, (t) async {
        await montarComponente(
          t,
          filtro
              ? const ColorFiltered(colorFilter: grises, child: _Muestra())
              : const _Muestra(),
          brillo: brillo,
          escala: escala,
          tam: const Size(412, 720),
        );
        await coincideConGolden(t, nombre);
      });
    }
  });
}

/// La muestra completa (tarjeta + decisión) para los goldens.
class _Muestra extends StatelessWidget {
  const _Muestra();

  @override
  Widget build(BuildContext context) => TarjetaDePropuesta(
    propuesta: const PropuestaDeAgente(
      estado: EstadoDePropuesta.propuesta,
      titulo: 'Rodamiento 6205-2RS',
      detalle: '1 pieza · \$1,250.00 MXN',
      contexto: 'Torno CNC 03 · Alerta A-118',
      antiguedad: 'hace 4 min',
      evidencias: [
        EvidenciaDePropuesta(referencia: 'L-20481'),
        EvidenciaDePropuesta(referencia: 'P-318'),
      ],
    ),
    alAprobar: () {},
    alRechazar: () {},
  );
}
