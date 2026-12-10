// ADR 0022, rebanada 2: los átomos de DESIGN.md §5. Cada uno se prueba por estado, con las pautas de accesibilidad y con goldens en
// tema claro, tema oscuro y texto al 200 %.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tokens.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';

import '../banco.dart';

void main() {
  group('Botones (principal, secundario, destructivo)', () {
    testWidgets('habilitado: llama al pulsar, mide al menos 48 dp y cumple las pautas', (t) async {
      var pulsado = 0;
      await montarComponente(t, BotonPrincipal(texto: 'Guardar paro', alPulsar: () => pulsado++));
      expect(t.getSize(find.byType(BotonPrincipal)).height, greaterThanOrEqualTo(Tokens.objetivoMinimo));
      await t.tap(find.text('Guardar paro'));
      expect(pulsado, 1);
      await cumpleAccesibilidad(t);
    });

    testWidgets('en planta mide al menos 64 dp: un dedo con guante contacta 0-7 mm', (t) async {
      await montarComponente(t, BotonPrincipal(texto: 'Cerrar paro', alPulsar: () {}, planta: true));
      expect(t.getSize(find.byType(BotonPrincipal)).height, greaterThanOrEqualTo(64));
    });

    testWidgets('sin acción está deshabilitado y no responde', (t) async {
      await montarComponente(t, const BotonPrincipal(texto: 'Guardar paro'));
      expect(t.widget<FilledButton>(find.byType(FilledButton)).onPressed, isNull);
    });

    testWidgets('cargando: muestra el indicador DENTRO del botón, no responde y anuncia que está en curso', (t) async {
      var pulsado = 0;
      await montarComponente(t, BotonPrincipal(texto: 'Guardar paro', alPulsar: () => pulsado++, cargando: true));
      expect(find.descendant(of: find.byType(BotonPrincipal), matching: find.byType(CircularProgressIndicator)), findsOneWidget);
      await t.tap(find.byType(BotonPrincipal));
      expect(pulsado, 0);
      expect(find.bySemanticsLabel('Guardar paro, en curso'), findsOneWidget);
    });

    testWidgets('secundario y destructivo: mismo tamaño mínimo y su propio estilo', (t) async {
      await montarComponente(t, Column(mainAxisSize: MainAxisSize.min, children: [
        BotonSecundario(texto: 'Cancelar', alPulsar: () {}),
        BotonDestructivo(texto: 'Rechazar', alPulsar: () {}),
      ]));
      for (final b in [BotonSecundario, BotonDestructivo]) {
        expect(t.getSize(find.byType(b)).height, greaterThanOrEqualTo(Tokens.objetivoMinimo));
      }
      final destructivo = t.widget<OutlinedButton>(find.descendant(of: find.byType(BotonDestructivo), matching: find.byType(OutlinedButton)));
      final contexto = t.element(find.byType(BotonDestructivo));
      expect(destructivo.style!.foregroundColor!.resolve({}), Theme.of(contexto).colorScheme.error);
      await cumpleAccesibilidad(t);
    });
  });

  group('IconoDeRiesgo (DT-53, DU-1)', () {
    testWidgets('los tres niveles tienen formas distintas y su etiqueta para el lector de pantalla', (t) async {
      await montarComponente(t, const Row(mainAxisSize: MainAxisSize.min, children: [
        IconoDeRiesgo(nivel: NivelDeRiesgo.bajo), IconoDeRiesgo(nivel: NivelDeRiesgo.medio), IconoDeRiesgo(nivel: NivelDeRiesgo.alto),
      ]));
      final iconos = t.widgetList<Icon>(find.byType(Icon)).map((i) => i.icon).toList();
      expect(iconos, [Icons.check_circle_outline, Icons.warning_amber_rounded, Icons.report_outlined]);
      expect(iconos.toSet(), hasLength(3), reason: 'el riesgo no puede distinguirse solo por color (WCAG 1.4.1)');
      for (final e in ['Riesgo bajo', 'Riesgo medio', 'Riesgo alto']) {
        expect(find.bySemanticsLabel(e), findsOneWidget);
      }
    });

    test('un nivel desconocido nunca se inventa como Bajo', () {
      expect(nivelDeRiesgoDesde('bajo'), NivelDeRiesgo.bajo);
      expect(nivelDeRiesgoDesde('medio'), NivelDeRiesgo.medio);
      expect(nivelDeRiesgoDesde('alto'), NivelDeRiesgo.alto);
      expect(nivelDeRiesgoDesde('otro'), NivelDeRiesgo.sinDato);
      expect(nivelDeRiesgoDesde(''), NivelDeRiesgo.sinDato);
    });

    testWidgets('Sin dato usa tono neutro y etiqueta para el lector', (t) async {
      await montarComponente(t, const Column(children: [
        IconoDeRiesgo(nivel: NivelDeRiesgo.sinDato),
        ChipDeEstado(estado: EstadoDeDominio.sinDato),
      ]));
      expect(t.widget<Icon>(find.byType(Icon).first).icon, Icons.help_outline);
      expect(find.text('Sin dato'), findsOneWidget);
      expect(find.bySemanticsLabel('Nivel de riesgo sin dato'), findsOneWidget);
    });
  });

  group('ChipDeEstado (DESIGN.md §6)', () {
    testWidgets('cada estado de dominio lleva icono y texto, y mide al menos 32 dp', (t) async {
      for (final e in EstadoDeDominio.values) {
        await montarComponente(t, ChipDeEstado(estado: e));
        expect(find.byType(Icon), findsOneWidget, reason: e.name);
        expect(find.byType(Text), findsOneWidget, reason: e.name);
        expect(t.getSize(find.byType(ChipDeEstado)).height, greaterThanOrEqualTo(32), reason: e.name);
        await cumpleAccesibilidad(t);
      }
    });

    testWidgets('los textos son los del glosario: «Pendiente de envío» y nunca «Orden»', (t) async {
      final textos = <String>[];
      for (final e in EstadoDeDominio.values) {
        await montarComponente(t, ChipDeEstado(estado: e));
        textos.add(t.widget<Text>(find.byType(Text)).data!);
      }
      expect(textos, containsAll(['Pendiente de envío', 'Borrador', 'Sin evidencia suficiente', 'Alto']));
      expect(textos.where((x) => x.contains('Orden')), isEmpty);
    });

    testWidgets('el riesgo usa el icono de IconoDeRiesgo y los errores el color de error', (t) async {
      await montarComponente(t, const ChipDeEstado(estado: EstadoDeDominio.riesgoAlto));
      expect(t.widget<Icon>(find.byType(Icon)).icon, Icons.report_outlined);
      await montarComponente(t, const ChipDeEstado(estado: EstadoDeDominio.errorDeEnvio));
      final contexto = t.element(find.byType(ChipDeEstado));
      expect(t.widget<Icon>(find.byType(Icon)).color, Theme.of(contexto).colorScheme.error);
    });
  });

  group('CampoDeTexto', () {
    testWidgets('la etiqueta siempre está visible, el error y la ayuda se muestran y escribe en su controlador', (t) async {
      final c = TextEditingController();
      addTearDown(c.dispose);
      await montarComponente(t, CampoDeTexto(etiqueta: 'Correo electrónico', controlador: c, ayuda: 'El de tu empresa', error: 'Escribe un correo válido, como nombre@empresa.com'));
      expect(find.text('Correo electrónico'), findsOneWidget);
      expect(find.text('Escribe un correo válido, como nombre@empresa.com'), findsOneWidget);
      await t.enterText(find.byType(TextField), 'a@b.mx');
      expect(c.text, 'a@b.mx');
      expect(t.widget<TextField>(find.byType(TextField)).decoration!.floatingLabelBehavior, FloatingLabelBehavior.always);
    });

    testWidgets('oculto: empieza tapado y el botón de 48 dp con etiqueta lo muestra (MASVS)', (t) async {
      await montarComponente(t, CampoDeTexto(etiqueta: 'Contraseña', controlador: TextEditingController(), oculto: true));
      expect(t.widget<TextField>(find.byType(TextField)).obscureText, isTrue);
      await t.tap(find.byTooltip('Mostrar contraseña'));
      await t.pump();
      expect(t.widget<TextField>(find.byType(TextField)).obscureText, isFalse);
      expect(find.byTooltip('Ocultar contraseña'), findsOneWidget);
      await cumpleAccesibilidad(t);
    });

    testWidgets('deshabilitado no acepta texto', (t) async {
      await montarComponente(t, CampoDeTexto(etiqueta: 'Máquina', controlador: TextEditingController(), habilitado: false));
      expect(t.widget<TextField>(find.byType(TextField)).enabled, isFalse);
    });

    testWidgets('el error es una región viva: TalkBack lo anuncia al aparecer', (t) async {
      await montarComponente(t, CampoDeTexto(etiqueta: 'Causa', controlador: TextEditingController(), error: 'Escribe la causa.'));
      final manejo = t.ensureSemantics();
      expect(t.getSemantics(find.text('Escribe la causa.')), isSemantics(isLiveRegion: true));
      manejo.dispose();
    });
  });

  group('ControlSegmentado', () {
    testWidgets('una opción preseleccionada, 48 dp de alto y cambia al pulsar la otra', (t) async {
      String? elegido;
      await montarComponente(t, ControlSegmentado<String>(
        opciones: const [OpcionSegmentada('no_planificado', 'No planificado'), OpcionSegmentada('planificado', 'Planificado')],
        seleccion: 'no_planificado',
        alCambiar: (v) => elegido = v,
      ));
      expect(t.getSize(find.byType(ControlSegmentado<String>)).height, greaterThanOrEqualTo(Tokens.objetivoMinimo));
      await t.tap(find.text('Planificado'));
      expect(elegido, 'planificado');
      await cumpleAccesibilidad(t);
    });
  });

  group('Insignia', () {
    testWidgets('muestra la cuenta, 99+ si pasa de 99, nada si es 0, y anuncia la etiqueta', (t) async {
      await montarComponente(t, const Insignia(cantidad: 3, etiqueta: 'Notificaciones, 3 sin leer', child: Icon(Icons.notifications_outlined)));
      expect(find.text('3'), findsOneWidget);
      expect(find.bySemanticsLabel('Notificaciones, 3 sin leer'), findsOneWidget);
      await montarComponente(t, const Insignia(cantidad: 150, etiqueta: 'x', child: Icon(Icons.notifications_outlined)));
      expect(find.text('99+'), findsOneWidget);
      await montarComponente(t, const Insignia(cantidad: 0, etiqueta: 'x', child: Icon(Icons.notifications_outlined)));
      expect(t.widget<Badge>(find.byType(Badge)).isLabelVisible, isFalse);
    });
  });

  group('BloqueEsqueleto e IndicadorDeProgreso', () {
    testWidgets('el esqueleto no se anuncia ni tiene animación', (t) async {
      await montarComponente(t, const BloqueEsqueleto(ancho: 200, alto: 16));
      expect(t.getSize(find.byType(BloqueEsqueleto)), const Size(200, 16));
      expect(t.binding.hasScheduledFrame, isFalse);
      expect(find.descendant(of: find.byType(BloqueEsqueleto), matching: find.byType(ExcludeSemantics)), findsOneWidget);
    });

    testWidgets('con pasos conocidos es determinado y anuncia «Enviando 2 de 3» como región viva', (t) async {
      await montarComponente(t, const IndicadorDeProgreso(mensaje: 'Enviando 2 de 3', actual: 2, total: 3));
      expect(t.widget<LinearProgressIndicator>(find.byType(LinearProgressIndicator)).value, closeTo(2 / 3, 1e-9));
      expect(find.text('Enviando 2 de 3'), findsOneWidget);
      final manejo = t.ensureSemantics();
      final nodo = t.getSemantics(find.byType(IndicadorDeProgreso));
      expect(nodo.flagsCollection.isLiveRegion, isTrue);
      manejo.dispose();
    });

    testWidgets('sin pasos es indeterminado y muestra el mensaje', (t) async {
      await montarComponente(t, const IndicadorDeProgreso(mensaje: 'Analizando la alerta… puede tardar hasta un minuto'));
      expect(t.widget<LinearProgressIndicator>(find.byType(LinearProgressIndicator)).value, isNull);
      expect(find.text('Analizando la alerta… puede tardar hasta un minuto'), findsOneWidget);
    });
  });

  group('Goldens: claro, oscuro y texto al 200 %', () {
    final muestras = <String, Widget>{
      'botones': Column(mainAxisSize: MainAxisSize.min, children: [
        BotonPrincipal(texto: 'Guardar paro', alPulsar: () {}), const SizedBox(height: Tokens.e2),
        BotonSecundario(texto: 'Cancelar', alPulsar: () {}), const SizedBox(height: Tokens.e2),
        BotonDestructivo(texto: 'Rechazar', alPulsar: () {}), const SizedBox(height: Tokens.e2),
        const BotonPrincipal(texto: 'Deshabilitado'),
      ]),
      'riesgo': const Wrap(spacing: Tokens.e2, runSpacing: Tokens.e2, children: [
        ChipDeEstado(estado: EstadoDeDominio.riesgoBajo), ChipDeEstado(estado: EstadoDeDominio.riesgoMedio), ChipDeEstado(estado: EstadoDeDominio.riesgoAlto),
        ChipDeEstado(estado: EstadoDeDominio.pendienteDeEnvio), ChipDeEstado(estado: EstadoDeDominio.errorDeEnvio), ChipDeEstado(estado: EstadoDeDominio.borrador),
      ]),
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
