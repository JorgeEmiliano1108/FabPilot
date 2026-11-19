// ADR 0022, regla 4: las plantillas pintan los cinco casos de EstadoDePantalla igual en toda la app (DESIGN.md §7).
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/estado_de_pantalla.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';
import 'package:mantenimiento_predictivo/ui/plantillas/plantillas.dart';

import '../banco.dart';

Widget lista(EstadoDePantalla<List<String>> e, {VoidCallback? alReintentar}) => PlantillaDeLista<List<String>>(
      estado: e,
      iconoVacio: Icons.precision_manufacturing_outlined,
      mensajeVacio: 'Aún no hay máquinas registradas.',
      alReintentar: alReintentar,
      constructor: (datos) => Column(children: [for (final d in datos) ListTile(title: Text(d))]),
    );

void main() {
  const tam = Size(412, 500);

  group('PlantillaDeLista', () {
    testWidgets('cargando: esqueleto sin spinner y un solo anuncio «Cargando»', (t) async {
      await montarComponente(t, lista(const Cargando()), tam: tam);
      expect(find.byType(BloqueEsqueleto), findsWidgets);
      expect(find.byType(CircularProgressIndicator), findsNothing);
      expect(find.bySemanticsLabel('Cargando'), findsOneWidget);
    });

    testWidgets('vacío: icono, por qué y acción de actualizar si hay cómo', (t) async {
      var reintentos = 0;
      await montarComponente(t, lista(const Vacio(), alReintentar: () => reintentos++), tam: tam);
      expect(find.text('Aún no hay máquinas registradas.'), findsOneWidget);
      await t.tap(find.text('Actualizar'));
      expect(reintentos, 1);
      await cumpleAccesibilidad(t);
    });

    testWidgets('error reintentable: mensaje humano y «Reintentar»; sin reintento, sin botón', (t) async {
      var reintentos = 0;
      await montarComponente(t, lista(const ErrorDePantalla('No pudimos cargar las máquinas. Revisa tu conexión.'), alReintentar: () => reintentos++), tam: tam);
      expect(find.text('No pudimos cargar las máquinas. Revisa tu conexión.'), findsOneWidget);
      await t.tap(find.text('Reintentar'));
      expect(reintentos, 1);
      await montarComponente(t, lista(const ErrorDePantalla('Tu rol no puede ver esta lista.', reintentable: false), alReintentar: () {}), tam: tam);
      expect(find.text('Reintentar'), findsNothing);
    });

    testWidgets('datos: usa el constructor de la página', (t) async {
      await montarComponente(t, lista(const ConDatos(['Torno CNC 03', 'Fresadora 05'])), tam: tam);
      expect(find.text('Torno CNC 03'), findsOneWidget);
      expect(find.byType(BannerDeEstado), findsNothing);
    });

    testWidgets('sin conexión: banner y los datos guardados; sin guardados lo dice', (t) async {
      await montarComponente(t, lista(const SinConexion(['Torno CNC 03'])), tam: tam);
      expect(find.byType(BannerDeEstado), findsOneWidget);
      expect(find.text('Torno CNC 03'), findsOneWidget);
      await montarComponente(t, lista(const SinConexion(null)), tam: tam);
      expect(find.byType(BannerDeEstado), findsOneWidget);
      expect(find.text('No hay datos guardados en este teléfono.'), findsOneWidget);
    });

    for (final (nombre, estado) in <(String, EstadoDePantalla<List<String>>)>[
      ('cargando', const Cargando()), ('vacio', const Vacio()), ('error', const ErrorDePantalla('No pudimos cargar las máquinas. Revisa tu conexión.')),
      ('datos', const ConDatos(['Torno CNC 03', 'Fresadora 05'])), ('sin_conexion', const SinConexion(['Torno CNC 03'])),
    ]) {
      testWidgets('golden lista $nombre', (t) async {
        await montarComponente(t, lista(estado, alReintentar: () {}), tam: tam);
        await coincideConGolden(t, 'lista_$nombre');
      });
    }
  });

  group('PlantillaDeDetalle', () {
    testWidgets('pinta los mismos estados y el pie de acciones solo con datos', (t) async {
      Widget detalle(EstadoDePantalla<String> e) => PlantillaDeDetalle<String>(
            estado: e, mensajeVacio: 'No encontramos este borrador.', iconoVacio: Icons.description_outlined,
            constructor: (d) => Text(d), pie: BotonPrincipal(texto: 'Aprobar', alPulsar: () {}));
      await montarComponente(t, detalle(const ConDatos('Banda de transmisión')), tam: tam);
      expect(find.text('Banda de transmisión'), findsOneWidget);
      expect(find.text('Aprobar'), findsOneWidget);
      await montarComponente(t, detalle(const Cargando()), tam: tam);
      expect(find.text('Aprobar'), findsNothing);
      await montarComponente(t, detalle(const Vacio()), tam: tam);
      expect(find.text('No encontramos este borrador.'), findsOneWidget);
    });
  });

  group('PlantillaDeEsqueleto', () {
    testWidgets('muestra el título como encabezado accesible', (t) async {
      final manejo = t.ensureSemantics();
      await montarComponente(t, const PlantillaDeEsqueleto(titulo: 'Máquinas'));
      expect(find.text('Máquinas'), findsOneWidget);
      expect(t.getSemantics(find.text('Máquinas')).getSemanticsData().hasFlag(SemanticsFlag.isHeader), isTrue);
      manejo.dispose();
      await cumpleAccesibilidad(t);
    });
  });

  group('PlantillaDeFormulario', () {
    testWidgets('campos en columna, acción principal y Cancelar separados 16 dp; enviando deshabilita y anuncia', (t) async {
      var guardado = 0, cancelado = 0;
      Widget formulario({bool enviando = false}) => PlantillaDeFormulario(
            campos: [CampoDeTexto(etiqueta: 'Causa', controlador: TextEditingController())],
            accion: 'Guardar paro', alEnviar: () => guardado++, alCancelar: () => cancelado++, enviando: enviando, planta: true);
      await montarComponente(t, formulario(), tam: const Size(412, 600));
      await t.tap(find.text('Guardar paro'));
      await t.tap(find.text('Cancelar'));
      expect((guardado, cancelado), (1, 1));
      final a = t.getRect(find.byType(BotonPrincipal)), b = t.getRect(find.byType(BotonSecundario));
      final hueco = b.top >= a.bottom ? b.top - a.bottom : (a.top >= b.bottom ? a.top - b.bottom : (b.left >= a.right ? b.left - a.right : a.left - b.right));
      expect(hueco, greaterThanOrEqualTo(16), reason: 'la acción principal y Cancelar deben quedar separadas al menos 16 dp');
      await cumpleAccesibilidad(t);
      await montarComponente(t, formulario(enviando: true), tam: const Size(412, 600));
      await t.tap(find.byType(BotonPrincipal));
      expect(guardado, 1);
      expect(find.bySemanticsLabel('Guardar paro, en curso'), findsOneWidget);
    });

    testWidgets('un error general se muestra arriba como banner de advertencia', (t) async {
      await montarComponente(t, PlantillaDeFormulario(campos: const [], accion: 'Guardar', alEnviar: () {}, error: 'No se pudo guardar. Inténtalo de nuevo.'), tam: const Size(412, 600));
      expect(find.widgetWithText(BannerDeEstado, 'No se pudo guardar. Inténtalo de nuevo.'), findsOneWidget);
    });
  });
}
