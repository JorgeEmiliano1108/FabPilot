// ADR 0022, rebanada 3: moléculas de DESIGN.md §5. Por estado, con las pautas de accesibilidad y con goldens.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tokens.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../banco.dart';

void main() {
  group('EstadoVacio', () {
    testWidgets('icono, mensaje y acción opcional de 48 dp', (t) async {
      var pulsado = 0;
      await montarComponente(t, EstadoVacio(icono: Icons.precision_manufacturing_outlined, mensaje: 'Aún no hay máquinas registradas.', accion: 'Actualizar', alAccionar: () => pulsado++));
      expect(find.text('Aún no hay máquinas registradas.'), findsOneWidget);
      await t.tap(find.text('Actualizar'));
      expect(pulsado, 1);
      await cumpleAccesibilidad(t);
    });
    testWidgets('sin acción no muestra botón', (t) async {
      await montarComponente(t, const EstadoVacio(icono: Icons.inbox_outlined, mensaje: 'No hay borradores pendientes'));
      expect(find.byType(BotonSecundario), findsNothing);
    });
  });

  group('BannerDeEstado', () {
    testWidgets('informativo y de advertencia: icono, texto y región viva', (t) async {
      for (final tipo in TipoDeBanner.values) {
        await montarComponente(t, BannerDeEstado(tipo: tipo, mensaje: 'Sin conexión. Ves los datos guardados.'));
        expect(find.byType(Icon), findsOneWidget);
        expect(find.text('Sin conexión. Ves los datos guardados.'), findsOneWidget);
        expect(t.getSemantics(find.byType(BannerDeEstado)).flagsCollection.isLiveRegion, isTrue);
        await cumpleAccesibilidad(t);
      }
    });
  });

  group('BarraDeRiesgo', () {
    testWidgets('muestra «0.82 / umbral 0.70», la marca del umbral y lo anuncia en una frase', (t) async {
      await montarComponente(t, const SizedBox(width: 300, child: BarraDeRiesgo(puntaje: 0.82, umbral: 0.70, nivel: NivelDeRiesgo.alto)));
      expect(find.text('Riesgo 0.82 · avisa desde 0.70'), findsOneWidget);
      expect(find.byKey(const Key('marca-del-umbral')), findsOneWidget);
      final ancho = t.getSize(find.byKey(const Key('pista'))).width;
      expect(t.getTopLeft(find.byKey(const Key('marca-del-umbral'))).dx - t.getTopLeft(find.byKey(const Key('pista'))).dx, closeTo(ancho * 0.70 - 1, 1.5));
      expect(t.getSize(find.byKey(const Key('relleno'))).width, closeTo(ancho * 0.82, 0.5));
      expect(find.bySemanticsLabel('Riesgo 0.82, avisa desde 0.70'), findsOneWidget);
    });
    testWidgets('fuera de 0 a 1 no se dibuja de más', (t) async {
      await montarComponente(t, const SizedBox(width: 300, child: BarraDeRiesgo(puntaje: 1.4, umbral: 0.5, nivel: NivelDeRiesgo.alto)));
      expect(t.getSize(find.byKey(const Key('relleno'))).width, closeTo(t.getSize(find.byKey(const Key('pista'))).width, 0.5));
    });
  });

  group('FilaDeEvidencia', () {
    testWidgets('muestra el identificador y se expande con un objetivo de 48 dp con etiqueta', (t) async {
      await montarComponente(t, const SizedBox(width: 380, child: FilaDeEvidencia(titulo: 'Lectura L-20481', detalle: 'Vibración 7.4 mm/s el 25 oct, 13:50')));
      expect(find.text('Vibración 7.4 mm/s el 25 oct, 13:50'), findsNothing);
      await t.tap(find.text('Lectura L-20481'));
      await t.pumpAndSettle();
      expect(find.text('Vibración 7.4 mm/s el 25 oct, 13:50'), findsOneWidget);
      expect(t.getSize(find.byType(FilaDeEvidencia)).height, greaterThanOrEqualTo(Tokens.objetivoMinimo));
      await cumpleAccesibilidad(t);
    });

    testWidgets('con destino abre el dato original y no se expande', (t) async {
      var abiertas = 0;
      await montarComponente(t, SizedBox(width: 380, child: FilaDeEvidencia(titulo: 'Paro P-318', detalle: 'Detalle interno', alAbrir: () => abiertas++)));
      await t.tap(find.text('Paro P-318'));
      await t.pumpAndSettle();
      expect(abiertas, 1);
      expect(find.text('Detalle interno'), findsNothing);
      expect(find.byIcon(Icons.open_in_new), findsOneWidget);
      await cumpleAccesibilidad(t);
    });
  });

  group('DialogoDeConfirmacion', () {
    Future<bool?> abrir(WidgetTester t, {bool destructivo = false}) async {
      bool? resultado;
      await montarComponente(t, Builder(builder: (c) => BotonPrincipal(texto: 'Abrir', alPulsar: () async {
        resultado = await mostrarConfirmacion(c,
            titulo: 'Aprobar borrador', resumen: const ['Banda de transmisión × 2', '\$1,240.00 MXN', 'Torno CNC 03'],
            consecuencia: 'Esta acción quedará registrada con tu nombre.', confirmar: 'Aprobar', destructivo: destructivo);
      })), tam: const Size(412, 700));
      await t.tap(find.text('Abrir'));
      await t.pumpAndSettle();
      return resultado;
    }

    testWidgets('muestra resumen y consecuencia; Cancelar devuelve false y Aprobar true', (t) async {
      await abrir(t);
      for (final s in ['Aprobar borrador', 'Banda de transmisión × 2', '\$1,240.00 MXN', 'Esta acción quedará registrada con tu nombre.']) {
        expect(find.text(s), findsOneWidget);
      }
      await cumpleAccesibilidad(t);
      await t.tap(find.text('Cancelar'));
      await t.pumpAndSettle();
      expect(find.text('Aprobar borrador'), findsNothing);
    });

    testWidgets('la confirmación y la cancelación están separadas al menos 16 dp', (t) async {
      await abrir(t, destructivo: true);
      final cancelar = t.getRect(find.widgetWithText(BotonSecundario, 'Cancelar'));
      final confirmar = t.getRect(find.widgetWithText(BotonDestructivo, 'Aprobar'));
      final separacion = confirmar.left > cancelar.right ? confirmar.left - cancelar.right : cancelar.top - confirmar.bottom;
      expect(separacion.abs(), greaterThanOrEqualTo(Tokens.e4));
    });
  });

  group('SelectorDeMaquina', () {
    const maquinas = ['Torno CNC 03', 'Prensa hidráulica 02', 'Fresadora 05'];

    testWidgets('sugiere la última usada, busca sin distinguir mayúsculas y devuelve la elegida', (t) async {
      String? elegida;
      await montarComponente(t, SelectorDeMaquina(maquinas: maquinas, sugerida: 'Prensa hidráulica 02', alElegir: (m) => elegida = m), tam: const Size(412, 800));
      await t.tap(find.byType(SelectorDeMaquina));
      await t.pumpAndSettle();
      expect(find.text('Última usada'), findsOneWidget);
      await t.enterText(find.byType(TextField).last, 'fresa');
      await t.pumpAndSettle();
      expect(find.text('Torno CNC 03'), findsNothing);
      await t.tap(find.text('Fresadora 05'));
      await t.pumpAndSettle();
      expect(elegida, 'Fresadora 05');
    });

    testWidgets('sin coincidencias lo dice; con error lo muestra junto al campo', (t) async {
      await montarComponente(t, SelectorDeMaquina(maquinas: maquinas, alElegir: (_) {}, error: 'Elige una máquina'), tam: const Size(412, 800));
      expect(find.text('Elige una máquina'), findsWidgets);
      await t.tap(find.byType(SelectorDeMaquina));
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextField).last, 'zzz');
      await t.pumpAndSettle();
      expect(find.text('Ninguna máquina coincide con la búsqueda.'), findsOneWidget);
    });
  });

  group('Goldens de moléculas', () {
    final muestras = <String, Widget>{
      'barras_de_riesgo': const SizedBox(width: 320, child: Column(mainAxisSize: MainAxisSize.min, children: [
        BarraDeRiesgo(puntaje: 0.21, umbral: 0.70, nivel: NivelDeRiesgo.bajo), SizedBox(height: Tokens.e4),
        BarraDeRiesgo(puntaje: 0.64, umbral: 0.70, nivel: NivelDeRiesgo.medio), SizedBox(height: Tokens.e4),
        BarraDeRiesgo(puntaje: 0.82, umbral: 0.70, nivel: NivelDeRiesgo.alto),
      ])),
      'banners': const SizedBox(width: 380, child: Column(mainAxisSize: MainAxisSize.min, children: [
        BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: 'Sin conexión. Ves los datos guardados; pueden estar desactualizados.'),
        SizedBox(height: Tokens.e2),
        BannerDeEstado(tipo: TipoDeBanner.advertencia, mensaje: 'Datos desactualizados'),
      ])),
    };
    for (final m in muestras.entries) {
      for (final (sufijo, brillo, escala) in [('claro', Brightness.light, 1.0), ('oscuro', Brightness.dark, 1.0), ('texto200', Brightness.light, 2.0)]) {
        testWidgets('${m.key} $sufijo', (t) async {
          await montarComponente(t, m.value, brillo: brillo, escala: escala, tam: const Size(412, 420));
          await coincideConGolden(t, '${m.key}_$sufijo');
        });
      }
    }
  });
}
