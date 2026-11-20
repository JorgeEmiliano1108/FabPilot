import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'textos_es.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of Textos
/// returned by `Textos.of(context)`.
///
/// Applications need to include `Textos.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/textos.dart';
///
/// return MaterialApp(
///   localizationsDelegates: Textos.localizationsDelegates,
///   supportedLocales: Textos.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the Textos.supportedLocales
/// property.
abstract class Textos {
  Textos(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static Textos of(BuildContext context) {
    return Localizations.of<Textos>(context, Textos)!;
  }

  static const LocalizationsDelegate<Textos> delegate = _TextosDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('es'),
    Locale('es', 'MX'),
  ];

  /// No description provided for @nombreApp.
  ///
  /// In es, this message translates to:
  /// **'Mantenimiento predictivo'**
  String get nombreApp;

  /// No description provided for @pantallaEnConstruccion.
  ///
  /// In es, this message translates to:
  /// **'Esta pantalla se construye en el Sprint {sprint}.'**
  String pantallaEnConstruccion(int sprint);

  /// No description provided for @tituloInicioSesion.
  ///
  /// In es, this message translates to:
  /// **'Inicio de sesión'**
  String get tituloInicioSesion;

  /// No description provided for @tituloMaquinas.
  ///
  /// In es, this message translates to:
  /// **'Máquinas'**
  String get tituloMaquinas;

  /// No description provided for @tituloParos.
  ///
  /// In es, this message translates to:
  /// **'Paros'**
  String get tituloParos;

  /// No description provided for @tituloAlerta.
  ///
  /// In es, this message translates to:
  /// **'Alerta'**
  String get tituloAlerta;

  /// No description provided for @tituloBorradores.
  ///
  /// In es, this message translates to:
  /// **'Borradores'**
  String get tituloBorradores;

  /// No description provided for @tituloTablero.
  ///
  /// In es, this message translates to:
  /// **'Tablero'**
  String get tituloTablero;

  /// No description provided for @tituloNotificaciones.
  ///
  /// In es, this message translates to:
  /// **'Notificaciones'**
  String get tituloNotificaciones;

  /// No description provided for @abrirMenu.
  ///
  /// In es, this message translates to:
  /// **'Abrir menú'**
  String get abrirMenu;

  /// No description provided for @notificacionesConConteo.
  ///
  /// In es, this message translates to:
  /// **'Notificaciones, {n} sin leer'**
  String notificacionesConConteo(int n);

  /// No description provided for @volver.
  ///
  /// In es, this message translates to:
  /// **'Volver'**
  String get volver;

  /// No description provided for @pendientesDeEnviar.
  ///
  /// In es, this message translates to:
  /// **'Pendientes de enviar ({n})'**
  String pendientesDeEnviar(int n);

  /// No description provided for @ayuda.
  ///
  /// In es, this message translates to:
  /// **'Ayuda'**
  String get ayuda;

  /// No description provided for @apariencia.
  ///
  /// In es, this message translates to:
  /// **'Apariencia'**
  String get apariencia;

  /// No description provided for @acercaDe.
  ///
  /// In es, this message translates to:
  /// **'Acerca de'**
  String get acercaDe;

  /// No description provided for @cerrarSesion.
  ///
  /// In es, this message translates to:
  /// **'Cerrar sesión'**
  String get cerrarSesion;

  /// No description provided for @rolR01.
  ///
  /// In es, this message translates to:
  /// **'Administrador'**
  String get rolR01;

  /// No description provided for @rolR02.
  ///
  /// In es, this message translates to:
  /// **'Jefe de mantenimiento'**
  String get rolR02;

  /// No description provided for @rolR03.
  ///
  /// In es, this message translates to:
  /// **'Compras'**
  String get rolR03;

  /// No description provided for @rolR04.
  ///
  /// In es, this message translates to:
  /// **'Técnico'**
  String get rolR04;

  /// No description provided for @rolR05.
  ///
  /// In es, this message translates to:
  /// **'Operador de plataforma'**
  String get rolR05;

  /// No description provided for @estadoCargando.
  ///
  /// In es, this message translates to:
  /// **'Cargando'**
  String get estadoCargando;

  /// No description provided for @estadoVacioAccion.
  ///
  /// In es, this message translates to:
  /// **'Actualizar'**
  String get estadoVacioAccion;

  /// No description provided for @estadoErrorTitulo.
  ///
  /// In es, this message translates to:
  /// **'No pudimos cargar la información.'**
  String get estadoErrorTitulo;

  /// No description provided for @estadoErrorCuerpo.
  ///
  /// In es, this message translates to:
  /// **'Algo falló al hablar con el servidor. Inténtalo de nuevo.'**
  String get estadoErrorCuerpo;

  /// No description provided for @reintentar.
  ///
  /// In es, this message translates to:
  /// **'Reintentar'**
  String get reintentar;

  /// No description provided for @bannerSinConexion.
  ///
  /// In es, this message translates to:
  /// **'Sin conexión. Ves los datos guardados; pueden estar desactualizados.'**
  String get bannerSinConexion;

  /// No description provided for @bannerSinConexionParos.
  ///
  /// In es, this message translates to:
  /// **'Sin conexión. Tu paro se guardó en este teléfono y se enviará al reconectar.'**
  String get bannerSinConexionParos;

  /// No description provided for @sesionVencidaTitulo.
  ///
  /// In es, this message translates to:
  /// **'Tu sesión venció'**
  String get sesionVencidaTitulo;

  /// No description provided for @sesionVencidaCuerpo.
  ///
  /// In es, this message translates to:
  /// **'Por seguridad, escribe de nuevo tu contraseña. Lo que estabas haciendo sigue abierto.'**
  String get sesionVencidaCuerpo;

  /// No description provided for @contrasena.
  ///
  /// In es, this message translates to:
  /// **'Contraseña'**
  String get contrasena;

  /// No description provided for @continuar.
  ///
  /// In es, this message translates to:
  /// **'Continuar'**
  String get continuar;

  /// No description provided for @enviandoParos.
  ///
  /// In es, this message translates to:
  /// **'Enviando {actual} de {total}'**
  String enviandoParos(int actual, int total);

  /// No description provided for @estadoPendienteDeEnviar.
  ///
  /// In es, this message translates to:
  /// **'Pendiente de envío'**
  String get estadoPendienteDeEnviar;

  /// No description provided for @estadoSincronizado.
  ///
  /// In es, this message translates to:
  /// **'Sincronizado'**
  String get estadoSincronizado;

  /// No description provided for @estadoErrorDeEnvio.
  ///
  /// In es, this message translates to:
  /// **'Error de envío'**
  String get estadoErrorDeEnvio;

  /// No description provided for @riesgoBajo.
  ///
  /// In es, this message translates to:
  /// **'Bajo'**
  String get riesgoBajo;

  /// No description provided for @riesgoMedio.
  ///
  /// In es, this message translates to:
  /// **'Medio'**
  String get riesgoMedio;

  /// No description provided for @riesgoAlto.
  ///
  /// In es, this message translates to:
  /// **'Alto'**
  String get riesgoAlto;

  /// No description provided for @riesgoBajoSemantica.
  ///
  /// In es, this message translates to:
  /// **'Riesgo bajo'**
  String get riesgoBajoSemantica;

  /// No description provided for @riesgoMedioSemantica.
  ///
  /// In es, this message translates to:
  /// **'Riesgo medio'**
  String get riesgoMedioSemantica;

  /// No description provided for @riesgoAltoSemantica.
  ///
  /// In es, this message translates to:
  /// **'Riesgo alto'**
  String get riesgoAltoSemantica;

  /// No description provided for @estadoAbierto.
  ///
  /// In es, this message translates to:
  /// **'Abierto'**
  String get estadoAbierto;

  /// No description provided for @estadoCerrado.
  ///
  /// In es, this message translates to:
  /// **'Cerrado'**
  String get estadoCerrado;

  /// No description provided for @estadoEnProceso.
  ///
  /// In es, this message translates to:
  /// **'En proceso'**
  String get estadoEnProceso;

  /// No description provided for @estadoCompleto.
  ///
  /// In es, this message translates to:
  /// **'Completo'**
  String get estadoCompleto;

  /// No description provided for @estadoIncompleto.
  ///
  /// In es, this message translates to:
  /// **'Incompleto'**
  String get estadoIncompleto;

  /// No description provided for @estadoSinEvidencia.
  ///
  /// In es, this message translates to:
  /// **'Sin evidencia suficiente'**
  String get estadoSinEvidencia;

  /// No description provided for @estadoBorrador.
  ///
  /// In es, this message translates to:
  /// **'Borrador'**
  String get estadoBorrador;

  /// No description provided for @estadoAprobado.
  ///
  /// In es, this message translates to:
  /// **'Aprobado'**
  String get estadoAprobado;

  /// No description provided for @estadoRechazado.
  ///
  /// In es, this message translates to:
  /// **'Rechazado'**
  String get estadoRechazado;

  /// No description provided for @mostrarContrasena.
  ///
  /// In es, this message translates to:
  /// **'Mostrar contraseña'**
  String get mostrarContrasena;

  /// No description provided for @ocultarContrasena.
  ///
  /// In es, this message translates to:
  /// **'Ocultar contraseña'**
  String get ocultarContrasena;

  /// No description provided for @enProgreso.
  ///
  /// In es, this message translates to:
  /// **'{accion}, en curso'**
  String enProgreso(String accion);

  /// No description provided for @sinDatosGuardados.
  ///
  /// In es, this message translates to:
  /// **'No hay datos guardados en este teléfono.'**
  String get sinDatosGuardados;

  /// No description provided for @cancelar.
  ///
  /// In es, this message translates to:
  /// **'Cancelar'**
  String get cancelar;

  /// No description provided for @maquina.
  ///
  /// In es, this message translates to:
  /// **'Máquina'**
  String get maquina;

  /// No description provided for @buscarMaquina.
  ///
  /// In es, this message translates to:
  /// **'Buscar máquina'**
  String get buscarMaquina;

  /// No description provided for @ningunaMaquina.
  ///
  /// In es, this message translates to:
  /// **'Ninguna máquina coincide con la búsqueda.'**
  String get ningunaMaquina;

  /// No description provided for @ultimaUsada.
  ///
  /// In es, this message translates to:
  /// **'Última usada'**
  String get ultimaUsada;

  /// No description provided for @elegirMaquina.
  ///
  /// In es, this message translates to:
  /// **'Elige una máquina'**
  String get elegirMaquina;

  /// No description provided for @puntajeContraUmbral.
  ///
  /// In es, this message translates to:
  /// **'{puntaje} / umbral {umbral}'**
  String puntajeContraUmbral(String puntaje, String umbral);

  /// No description provided for @puntajeSemantica.
  ///
  /// In es, this message translates to:
  /// **'Puntaje {puntaje}, umbral {umbral}'**
  String puntajeSemantica(String puntaje, String umbral);

  /// No description provided for @verDetalle.
  ///
  /// In es, this message translates to:
  /// **'Ver detalle de {elemento}'**
  String verDetalle(String elemento);

  /// No description provided for @ocultarDetalle.
  ///
  /// In es, this message translates to:
  /// **'Ocultar detalle de {elemento}'**
  String ocultarDetalle(String elemento);

  /// No description provided for @correoElectronico.
  ///
  /// In es, this message translates to:
  /// **'Correo electrónico'**
  String get correoElectronico;

  /// No description provided for @iniciarSesion.
  ///
  /// In es, this message translates to:
  /// **'Iniciar sesión'**
  String get iniciarSesion;

  /// No description provided for @problemasParaEntrar.
  ///
  /// In es, this message translates to:
  /// **'¿Problemas para entrar? Contacta a tu administrador.'**
  String get problemasParaEntrar;

  /// No description provided for @correoInvalido.
  ///
  /// In es, this message translates to:
  /// **'Escribe un correo válido, como nombre@empresa.com'**
  String get correoInvalido;

  /// No description provided for @contrasenaVacia.
  ///
  /// In es, this message translates to:
  /// **'Escribe tu contraseña.'**
  String get contrasenaVacia;

  /// No description provided for @credencialesIncorrectas.
  ///
  /// In es, this message translates to:
  /// **'Correo o contraseña incorrectos.'**
  String get credencialesIncorrectas;

  /// No description provided for @cuentaBloqueadaHasta.
  ///
  /// In es, this message translates to:
  /// **'Tu cuenta está bloqueada por un tiempo. Intenta de nuevo a las {hora}.'**
  String cuentaBloqueadaHasta(String hora);

  /// No description provided for @cuentaBloqueada.
  ///
  /// In es, this message translates to:
  /// **'Tu cuenta está bloqueada por un tiempo. Inténtalo más tarde.'**
  String get cuentaBloqueada;

  /// No description provided for @accesoSinConexion.
  ///
  /// In es, this message translates to:
  /// **'No hay conexión. Revisa tu red e inténtalo de nuevo.'**
  String get accesoSinConexion;

  /// No description provided for @accesoFallido.
  ///
  /// In es, this message translates to:
  /// **'No pudimos iniciar sesión. Inténtalo de nuevo.'**
  String get accesoFallido;

  /// No description provided for @actualizadoHace.
  ///
  /// In es, this message translates to:
  /// **'Actualizado hace unos minutos'**
  String get actualizadoHace;

  /// No description provided for @filtroTodos.
  ///
  /// In es, this message translates to:
  /// **'Todos'**
  String get filtroTodos;

  /// No description provided for @filtroAlto.
  ///
  /// In es, this message translates to:
  /// **'Alto'**
  String get filtroAlto;

  /// No description provided for @filtroMedio.
  ///
  /// In es, this message translates to:
  /// **'Medio'**
  String get filtroMedio;

  /// No description provided for @filtroBajo.
  ///
  /// In es, this message translates to:
  /// **'Bajo'**
  String get filtroBajo;

  /// No description provided for @maquinasVacio.
  ///
  /// In es, this message translates to:
  /// **'Aún no hay máquinas registradas. Pide a tu administrador que las agregue.'**
  String get maquinasVacio;

  /// No description provided for @sinAlertaActiva.
  ///
  /// In es, this message translates to:
  /// **'Sin alerta activa'**
  String get sinAlertaActiva;

  /// No description provided for @ultimosParos.
  ///
  /// In es, this message translates to:
  /// **'Últimos paros'**
  String get ultimosParos;

  /// No description provided for @parosVacio.
  ///
  /// In es, this message translates to:
  /// **'Sin paros registrados'**
  String get parosVacio;

  /// No description provided for @paroNoPlanificado.
  ///
  /// In es, this message translates to:
  /// **'No planificado'**
  String get paroNoPlanificado;

  /// No description provided for @paroPlanificado.
  ///
  /// In es, this message translates to:
  /// **'Planificado'**
  String get paroPlanificado;

  /// No description provided for @duracionHoras.
  ///
  /// In es, this message translates to:
  /// **'{horas} h'**
  String duracionHoras(String horas);

  /// No description provided for @causa.
  ///
  /// In es, this message translates to:
  /// **'Causa'**
  String get causa;

  /// No description provided for @inicio.
  ///
  /// In es, this message translates to:
  /// **'Inicio'**
  String get inicio;

  /// No description provided for @fin.
  ///
  /// In es, this message translates to:
  /// **'Fin'**
  String get fin;

  /// No description provided for @duracion.
  ///
  /// In es, this message translates to:
  /// **'Duración'**
  String get duracion;

  /// No description provided for @alertaVacio.
  ///
  /// In es, this message translates to:
  /// **'Esta alerta ya no está disponible.'**
  String get alertaVacio;

  /// No description provided for @alertaCodigo.
  ///
  /// In es, this message translates to:
  /// **'Alerta {codigo}'**
  String alertaCodigo(String codigo);

  /// No description provided for @diagnostico.
  ///
  /// In es, this message translates to:
  /// **'Diagnóstico'**
  String get diagnostico;

  /// No description provided for @evidenciaUsada.
  ///
  /// In es, this message translates to:
  /// **'Evidencia usada'**
  String get evidenciaUsada;

  /// No description provided for @diagnosticoIA.
  ///
  /// In es, this message translates to:
  /// **'Diagnóstico generado por un asistente de IA'**
  String get diagnosticoIA;

  /// No description provided for @repuestoSugerido.
  ///
  /// In es, this message translates to:
  /// **'Repuesto sugerido'**
  String get repuestoSugerido;

  /// No description provided for @repuestoDeCatalogo.
  ///
  /// In es, this message translates to:
  /// **'Repuesto del catálogo'**
  String get repuestoDeCatalogo;

  /// No description provided for @monto.
  ///
  /// In es, this message translates to:
  /// **'Monto'**
  String get monto;

  /// No description provided for @cantidad.
  ///
  /// In es, this message translates to:
  /// **'Cantidad'**
  String get cantidad;

  /// No description provided for @verBorradorDeOrden.
  ///
  /// In es, this message translates to:
  /// **'Ver borrador de orden'**
  String get verBorradorDeOrden;

  /// No description provided for @noHayBorrador.
  ///
  /// In es, this message translates to:
  /// **'No hay borrador de orden para esta alerta.'**
  String get noHayBorrador;

  /// No description provided for @limiteSuperado.
  ///
  /// In es, this message translates to:
  /// **'El monto supera el límite de tu empresa. Gestiona la compra manualmente.'**
  String get limiteSuperado;

  /// No description provided for @alertaEnProceso.
  ///
  /// In es, this message translates to:
  /// **'Analizando la alerta… puede tardar hasta un minuto'**
  String get alertaEnProceso;

  /// No description provided for @alertaSinEvidencia.
  ///
  /// In es, this message translates to:
  /// **'No hay datos suficientes para explicar esta alerta'**
  String get alertaSinEvidencia;

  /// No description provided for @alertaIncompleta.
  ///
  /// In es, this message translates to:
  /// **'El diagnóstico quedó incompleto.'**
  String get alertaIncompleta;

  /// No description provided for @borradoresVacio.
  ///
  /// In es, this message translates to:
  /// **'No hay borradores pendientes'**
  String get borradoresVacio;

  /// No description provided for @filtroPendientes.
  ///
  /// In es, this message translates to:
  /// **'Pendientes'**
  String get filtroPendientes;

  /// No description provided for @filtroAprobados.
  ///
  /// In es, this message translates to:
  /// **'Aprobados'**
  String get filtroAprobados;

  /// No description provided for @filtroRechazados.
  ///
  /// In es, this message translates to:
  /// **'Rechazados'**
  String get filtroRechazados;

  /// No description provided for @propuestoIA.
  ///
  /// In es, this message translates to:
  /// **'Propuesto por el asistente de IA · Aún no se ha comprado nada'**
  String get propuestoIA;

  /// No description provided for @borradorVacio.
  ///
  /// In es, this message translates to:
  /// **'Este borrador ya no está disponible.'**
  String get borradorVacio;

  /// No description provided for @aprobar.
  ///
  /// In es, this message translates to:
  /// **'Aprobar'**
  String get aprobar;

  /// No description provided for @rechazar.
  ///
  /// In es, this message translates to:
  /// **'Rechazar'**
  String get rechazar;

  /// No description provided for @editar.
  ///
  /// In es, this message translates to:
  /// **'Editar'**
  String get editar;

  /// No description provided for @confirmar.
  ///
  /// In es, this message translates to:
  /// **'Confirmar'**
  String get confirmar;

  /// No description provided for @consecuenciaAprobar.
  ///
  /// In es, this message translates to:
  /// **'Esta acción quedará registrada con tu nombre.'**
  String get consecuenciaAprobar;

  /// No description provided for @consecuenciaRechazar.
  ///
  /// In es, this message translates to:
  /// **'Puedes dejar un motivo opcional.'**
  String get consecuenciaRechazar;

  /// No description provided for @motivoRechazo.
  ///
  /// In es, this message translates to:
  /// **'Motivo (opcional)'**
  String get motivoRechazo;

  /// No description provided for @borradorAprobado.
  ///
  /// In es, this message translates to:
  /// **'Borrador aprobado'**
  String get borradorAprobado;

  /// No description provided for @borradorRechazado.
  ///
  /// In es, this message translates to:
  /// **'Borrador rechazado'**
  String get borradorRechazado;

  /// No description provided for @sinConexionDecision.
  ///
  /// In es, this message translates to:
  /// **'Necesitas conexión para aprobar o rechazar.'**
  String get sinConexionDecision;

  /// No description provided for @tableroVacio.
  ///
  /// In es, this message translates to:
  /// **'Sin datos suficientes para este mes'**
  String get tableroVacio;

  /// No description provided for @horasParoNoPlanificado.
  ///
  /// In es, this message translates to:
  /// **'Horas de paro no planificado'**
  String get horasParoNoPlanificado;

  /// No description provided for @precisionAlertas.
  ///
  /// In es, this message translates to:
  /// **'Precisión de alertas'**
  String get precisionAlertas;

  /// No description provided for @mtbf.
  ///
  /// In es, this message translates to:
  /// **'MTBF'**
  String get mtbf;

  /// No description provided for @mttr.
  ///
  /// In es, this message translates to:
  /// **'MTTR'**
  String get mttr;

  /// No description provided for @disponibilidad.
  ///
  /// In es, this message translates to:
  /// **'Disponibilidad'**
  String get disponibilidad;

  /// No description provided for @diasAlertaRepuesto.
  ///
  /// In es, this message translates to:
  /// **'Días entre alerta y repuesto'**
  String get diasAlertaRepuesto;

  /// No description provided for @aprobadosSinEdicion.
  ///
  /// In es, this message translates to:
  /// **'Borradores aprobados sin edición'**
  String get aprobadosSinEdicion;

  /// No description provided for @comparacionAnterior.
  ///
  /// In es, this message translates to:
  /// **'Mes anterior: {valor}'**
  String comparacionAnterior(String valor);

  /// No description provided for @tendenciaMensual.
  ///
  /// In es, this message translates to:
  /// **'Tendencia mensual de horas de paro'**
  String get tendenciaMensual;

  /// No description provided for @todasLasMaquinas.
  ///
  /// In es, this message translates to:
  /// **'Todas'**
  String get todasLasMaquinas;

  /// No description provided for @mesActual.
  ///
  /// In es, this message translates to:
  /// **'Este mes'**
  String get mesActual;

  /// No description provided for @mesAnterior.
  ///
  /// In es, this message translates to:
  /// **'Mes anterior'**
  String get mesAnterior;

  /// No description provided for @horasUnidad.
  ///
  /// In es, this message translates to:
  /// **'h'**
  String get horasUnidad;

  /// No description provided for @porcentajeUnidad.
  ///
  /// In es, this message translates to:
  /// **'%'**
  String get porcentajeUnidad;

  /// No description provided for @diasUnidad.
  ///
  /// In es, this message translates to:
  /// **'días'**
  String get diasUnidad;

  /// No description provided for @informacion.
  ///
  /// In es, this message translates to:
  /// **'Más información'**
  String get informacion;

  /// No description provided for @sinComparacion.
  ///
  /// In es, this message translates to:
  /// **'Sin comparación'**
  String get sinComparacion;

  /// No description provided for @verAlerta.
  ///
  /// In es, this message translates to:
  /// **'Ver alerta'**
  String get verAlerta;

  /// No description provided for @noSePudoCargar.
  ///
  /// In es, this message translates to:
  /// **'No pudimos cargar la información.'**
  String get noSePudoCargar;

  /// No description provided for @motivoOpcional.
  ///
  /// In es, this message translates to:
  /// **'Motivo'**
  String get motivoOpcional;

  /// No description provided for @alertaDe.
  ///
  /// In es, this message translates to:
  /// **'Alerta de {maquina}'**
  String alertaDe(String maquina);

  /// No description provided for @borradorDe.
  ///
  /// In es, this message translates to:
  /// **'Borrador de {maquina}'**
  String borradorDe(String maquina);
}

class _TextosDelegate extends LocalizationsDelegate<Textos> {
  const _TextosDelegate();

  @override
  Future<Textos> load(Locale locale) {
    return SynchronousFuture<Textos>(lookupTextos(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['es'].contains(locale.languageCode);

  @override
  bool shouldReload(_TextosDelegate old) => false;
}

Textos lookupTextos(Locale locale) {
  // Lookup logic when language+country codes are specified.
  switch (locale.languageCode) {
    case 'es':
      {
        switch (locale.countryCode) {
          case 'MX':
            return TextosEsMx();
        }
        break;
      }
  }

  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'es':
      return TextosEs();
  }

  throw FlutterError(
    'Textos.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
