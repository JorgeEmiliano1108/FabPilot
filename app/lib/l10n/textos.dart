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
  /// **'FabPilot'**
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
  /// **'¿Problemas para entrar? Ver diagnóstico'**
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

  /// No description provided for @servidorDespertando.
  ///
  /// In es, this message translates to:
  /// **'El servidor está despertando. Espera un momento e inténtalo de nuevo.'**
  String get servidorDespertando;

  /// No description provided for @servidorNoVerificado.
  ///
  /// In es, this message translates to:
  /// **'No pudimos verificar el servidor. Revisa la fecha y hora de tu teléfono.'**
  String get servidorNoVerificado;

  /// No description provided for @appSinConfigurar.
  ///
  /// In es, this message translates to:
  /// **'La app no está configurada para este servidor. Contacta a tu administrador.'**
  String get appSinConfigurar;

  /// No description provided for @accesoFallido.
  ///
  /// In es, this message translates to:
  /// **'No pudimos iniciar sesión. Inténtalo de nuevo.'**
  String get accesoFallido;

  /// No description provided for @servidorNoDisponible.
  ///
  /// In es, this message translates to:
  /// **'El servidor no está disponible en este momento. Inténtalo de nuevo en un minuto.'**
  String get servidorNoDisponible;

  /// No description provided for @respuestaInesperada.
  ///
  /// In es, this message translates to:
  /// **'El servidor respondió algo inesperado. Inténtalo de nuevo o actualiza la app.'**
  String get respuestaInesperada;

  /// No description provided for @sesionNoGuardada.
  ///
  /// In es, this message translates to:
  /// **'No pudimos guardar tu sesión en este teléfono. Inténtalo de nuevo.'**
  String get sesionNoGuardada;

  /// No description provided for @diagnosticoDeAcceso.
  ///
  /// In es, this message translates to:
  /// **'Diagnóstico de acceso'**
  String get diagnosticoDeAcceso;

  /// No description provided for @diagnosticoApp.
  ///
  /// In es, this message translates to:
  /// **'App'**
  String get diagnosticoApp;

  /// No description provided for @diagnosticoServidor.
  ///
  /// In es, this message translates to:
  /// **'Servidor'**
  String get diagnosticoServidor;

  /// No description provided for @diagnosticoTelefono.
  ///
  /// In es, this message translates to:
  /// **'Teléfono'**
  String get diagnosticoTelefono;

  /// No description provided for @diagnosticoUltimoError.
  ///
  /// In es, this message translates to:
  /// **'Último error'**
  String get diagnosticoUltimoError;

  /// No description provided for @diagnosticoConexion.
  ///
  /// In es, this message translates to:
  /// **'Conexión'**
  String get diagnosticoConexion;

  /// No description provided for @diagnosticoProbar.
  ///
  /// In es, this message translates to:
  /// **'Probar conexión'**
  String get diagnosticoProbar;

  /// No description provided for @diagnosticoCopiar.
  ///
  /// In es, this message translates to:
  /// **'Copiar detalles'**
  String get diagnosticoCopiar;

  /// No description provided for @diagnosticoCopiado.
  ///
  /// In es, this message translates to:
  /// **'Detalles copiados.'**
  String get diagnosticoCopiado;

  /// No description provided for @diagnosticoSinError.
  ///
  /// In es, this message translates to:
  /// **'Sin errores registrados.'**
  String get diagnosticoSinError;

  /// No description provided for @diagnosticoSinProbar.
  ///
  /// In es, this message translates to:
  /// **'Sin probar.'**
  String get diagnosticoSinProbar;

  /// No description provided for @diagnosticoProbando.
  ///
  /// In es, this message translates to:
  /// **'Probando…'**
  String get diagnosticoProbando;

  /// No description provided for @diagnosticoConexionOk.
  ///
  /// In es, this message translates to:
  /// **'El servidor respondió en {ms} ms.'**
  String diagnosticoConexionOk(String ms);

  /// No description provided for @diagnosticoSinConfigurar.
  ///
  /// In es, this message translates to:
  /// **'Sin configurar'**
  String get diagnosticoSinConfigurar;

  /// No description provided for @diagnosticoAyuda.
  ///
  /// In es, this message translates to:
  /// **'Si esto no te ayuda, contacta a tu administrador.'**
  String get diagnosticoAyuda;

  /// No description provided for @cerrar.
  ///
  /// In es, this message translates to:
  /// **'Cerrar'**
  String get cerrar;

  /// No description provided for @tituloComponentes.
  ///
  /// In es, this message translates to:
  /// **'Componentes'**
  String get tituloComponentes;

  /// No description provided for @tituloBitacora.
  ///
  /// In es, this message translates to:
  /// **'Bitácora técnica'**
  String get tituloBitacora;

  /// No description provided for @tituloHistorial.
  ///
  /// In es, this message translates to:
  /// **'Historial de la máquina'**
  String get tituloHistorial;

  /// No description provided for @tituloInforme.
  ///
  /// In es, this message translates to:
  /// **'Informe técnico'**
  String get tituloInforme;

  /// No description provided for @tituloComponenteCompacto.
  ///
  /// In es, this message translates to:
  /// **'Componente'**
  String get tituloComponenteCompacto;

  /// No description provided for @tituloBitacoraCompacto.
  ///
  /// In es, this message translates to:
  /// **'Bitácora'**
  String get tituloBitacoraCompacto;

  /// No description provided for @tituloHistorialCompacto.
  ///
  /// In es, this message translates to:
  /// **'Historial'**
  String get tituloHistorialCompacto;

  /// No description provided for @tituloInformeCompacto.
  ///
  /// In es, this message translates to:
  /// **'Informe'**
  String get tituloInformeCompacto;

  /// No description provided for @sinMaquinas.
  ///
  /// In es, this message translates to:
  /// **'No hay máquinas registradas en tu PYME.'**
  String get sinMaquinas;

  /// No description provided for @sinAlertas.
  ///
  /// In es, this message translates to:
  /// **'No hay alertas para mostrar.'**
  String get sinAlertas;

  /// No description provided for @sinBorradores.
  ///
  /// In es, this message translates to:
  /// **'No hay borradores pendientes.'**
  String get sinBorradores;

  /// No description provided for @sinParos.
  ///
  /// In es, this message translates to:
  /// **'No hay paros registrados para esta máquina.'**
  String get sinParos;

  /// No description provided for @sinComponentes.
  ///
  /// In es, this message translates to:
  /// **'No hay componentes en el catálogo de tu PYME.'**
  String get sinComponentes;

  /// No description provided for @sinBitacora.
  ///
  /// In es, this message translates to:
  /// **'Sin entradas registradas.'**
  String get sinBitacora;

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

  /// No description provided for @descargarInforme.
  ///
  /// In es, this message translates to:
  /// **'Descargar informe'**
  String get descargarInforme;

  /// No description provided for @registrarParo.
  ///
  /// In es, this message translates to:
  /// **'Registrar paro de línea'**
  String get registrarParo;

  /// No description provided for @cerrarParo.
  ///
  /// In es, this message translates to:
  /// **'Cerrar paro'**
  String get cerrarParo;

  /// No description provided for @crearComponente.
  ///
  /// In es, this message translates to:
  /// **'Nuevo componente'**
  String get crearComponente;

  /// No description provided for @desactivarComponente.
  ///
  /// In es, this message translates to:
  /// **'Desactivar'**
  String get desactivarComponente;

  /// No description provided for @escribirBitacora.
  ///
  /// In es, this message translates to:
  /// **'Escribir en bitácora'**
  String get escribirBitacora;

  /// No description provided for @guardado.
  ///
  /// In es, this message translates to:
  /// **'Guardado.'**
  String get guardado;

  /// No description provided for @marca.
  ///
  /// In es, this message translates to:
  /// **'Marca'**
  String get marca;

  /// No description provided for @modelo.
  ///
  /// In es, this message translates to:
  /// **'Modelo'**
  String get modelo;

  /// No description provided for @nivelRiesgo.
  ///
  /// In es, this message translates to:
  /// **'Nivel de riesgo'**
  String get nivelRiesgo;

  /// No description provided for @sinEvidenciaDetalle.
  ///
  /// In es, this message translates to:
  /// **'El Asistente de IA no encontró suficiente evidencia para explicar esta alerta.'**
  String get sinEvidenciaDetalle;

  /// No description provided for @evidenciaVacia.
  ///
  /// In es, this message translates to:
  /// **'Sin evidencia citada.'**
  String get evidenciaVacia;

  /// No description provided for @causa.
  ///
  /// In es, this message translates to:
  /// **'Causa'**
  String get causa;

  /// No description provided for @tipo.
  ///
  /// In es, this message translates to:
  /// **'Tipo'**
  String get tipo;

  /// No description provided for @planificado.
  ///
  /// In es, this message translates to:
  /// **'Planificado'**
  String get planificado;

  /// No description provided for @noPlanificado.
  ///
  /// In es, this message translates to:
  /// **'No planificado'**
  String get noPlanificado;

  /// No description provided for @nombreComponente.
  ///
  /// In es, this message translates to:
  /// **'Nombre del componente'**
  String get nombreComponente;

  /// No description provided for @fuente.
  ///
  /// In es, this message translates to:
  /// **'Fuente'**
  String get fuente;

  /// No description provided for @accion.
  ///
  /// In es, this message translates to:
  /// **'Acción'**
  String get accion;

  /// No description provided for @sinInforme.
  ///
  /// In es, this message translates to:
  /// **'Elige una máquina y descarga el informe técnico.'**
  String get sinInforme;

  /// No description provided for @tituloPanel.
  ///
  /// In es, this message translates to:
  /// **'Panel operativo'**
  String get tituloPanel;

  /// No description provided for @evidenciaCitada.
  ///
  /// In es, this message translates to:
  /// **'Evidencia citada'**
  String get evidenciaCitada;

  /// No description provided for @evidenciaCitadaDetalle.
  ///
  /// In es, this message translates to:
  /// **'Identificador citado por el Asistente de IA.'**
  String get evidenciaCitadaDetalle;

  /// No description provided for @sinNotificaciones.
  ///
  /// In es, this message translates to:
  /// **'No tienes notificaciones.'**
  String get sinNotificaciones;

  /// No description provided for @marcarLeida.
  ///
  /// In es, this message translates to:
  /// **'Marcar como leída'**
  String get marcarLeida;

  /// No description provided for @notificacionLeida.
  ///
  /// In es, this message translates to:
  /// **'Leída'**
  String get notificacionLeida;

  /// No description provided for @registrarMaquina.
  ///
  /// In es, this message translates to:
  /// **'Registrar máquina'**
  String get registrarMaquina;

  /// No description provided for @nombre.
  ///
  /// In es, this message translates to:
  /// **'Nombre'**
  String get nombre;

  /// No description provided for @numeroSerie.
  ///
  /// In es, this message translates to:
  /// **'Número de serie'**
  String get numeroSerie;

  /// No description provided for @fechaCompra.
  ///
  /// In es, this message translates to:
  /// **'Fecha de compra'**
  String get fechaCompra;

  /// No description provided for @umbral.
  ///
  /// In es, this message translates to:
  /// **'Umbral'**
  String get umbral;

  /// No description provided for @notaTecnica.
  ///
  /// In es, this message translates to:
  /// **'Nota técnica'**
  String get notaTecnica;

  /// No description provided for @guardarNota.
  ///
  /// In es, this message translates to:
  /// **'Guardar nota'**
  String get guardarNota;

  /// No description provided for @maximoCaracteres.
  ///
  /// In es, this message translates to:
  /// **'Máximo {n} caracteres'**
  String maximoCaracteres(int n);

  /// No description provided for @campoRequerido.
  ///
  /// In es, this message translates to:
  /// **'Escribe {campo}.'**
  String campoRequerido(String campo);

  /// No description provided for @fechaInvalida.
  ///
  /// In es, this message translates to:
  /// **'Escribe la fecha como AAAA-MM-DD.'**
  String get fechaInvalida;

  /// No description provided for @umbralInvalido.
  ///
  /// In es, this message translates to:
  /// **'El umbral debe estar entre 0 y 1.'**
  String get umbralInvalido;

  /// No description provided for @errorGuardar.
  ///
  /// In es, this message translates to:
  /// **'No pudimos guardar. Inténtalo de nuevo.'**
  String get errorGuardar;

  /// No description provided for @cerrarParoTitulo.
  ///
  /// In es, this message translates to:
  /// **'Cerrar paro'**
  String get cerrarParoTitulo;

  /// No description provided for @horaFin.
  ///
  /// In es, this message translates to:
  /// **'Hora de fin'**
  String get horaFin;

  /// No description provided for @finPosteriorInicio.
  ///
  /// In es, this message translates to:
  /// **'La hora de fin debe ser posterior a la de inicio.'**
  String get finPosteriorInicio;

  /// No description provided for @cerrarParoConsecuencia.
  ///
  /// In es, this message translates to:
  /// **'El paro quedará cerrado y la acción se registrará en la bitácora.'**
  String get cerrarParoConsecuencia;

  /// No description provided for @paroYaCerrado.
  ///
  /// In es, this message translates to:
  /// **'Este paro ya está cerrado.'**
  String get paroYaCerrado;

  /// No description provided for @errorCerrarParo.
  ///
  /// In es, this message translates to:
  /// **'No pudimos cerrar el paro. Inténtalo de nuevo.'**
  String get errorCerrarParo;

  /// No description provided for @confirmarAprobacionTitulo.
  ///
  /// In es, this message translates to:
  /// **'Confirmar aprobación'**
  String get confirmarAprobacionTitulo;

  /// No description provided for @confirmarRechazoTitulo.
  ///
  /// In es, this message translates to:
  /// **'Confirmar rechazo'**
  String get confirmarRechazoTitulo;

  /// No description provided for @confirmarAprobar.
  ///
  /// In es, this message translates to:
  /// **'Aprobar orden'**
  String get confirmarAprobar;

  /// No description provided for @confirmarRechazar.
  ///
  /// In es, this message translates to:
  /// **'Rechazar borrador'**
  String get confirmarRechazar;

  /// No description provided for @confirmarAprobacionConsecuencia.
  ///
  /// In es, this message translates to:
  /// **'La orden quedará aprobada con tu nombre. Esta acción no se puede deshacer.'**
  String get confirmarAprobacionConsecuencia;

  /// No description provided for @confirmarRechazoConsecuencia.
  ///
  /// In es, this message translates to:
  /// **'El borrador quedará rechazado y la decisión se registrará en la bitácora.'**
  String get confirmarRechazoConsecuencia;

  /// No description provided for @motivoRechazo.
  ///
  /// In es, this message translates to:
  /// **'Motivo del rechazo (opcional)'**
  String get motivoRechazo;

  /// No description provided for @sinDato.
  ///
  /// In es, this message translates to:
  /// **'Sin dato'**
  String get sinDato;

  /// No description provided for @riesgoSinDatoSemantica.
  ///
  /// In es, this message translates to:
  /// **'Nivel de riesgo sin dato'**
  String get riesgoSinDatoSemantica;

  /// No description provided for @enProceso.
  ///
  /// In es, this message translates to:
  /// **'En proceso'**
  String get enProceso;

  /// No description provided for @diagnosticoPendiente.
  ///
  /// In es, this message translates to:
  /// **'El diagnóstico aún no está listo.'**
  String get diagnosticoPendiente;

  /// No description provided for @diagnosticoEtapaLeyendo.
  ///
  /// In es, this message translates to:
  /// **'Leyendo datos y paros…'**
  String get diagnosticoEtapaLeyendo;

  /// No description provided for @diagnosticoEtapaRedactando.
  ///
  /// In es, this message translates to:
  /// **'Redactando la causa probable…'**
  String get diagnosticoEtapaRedactando;

  /// No description provided for @diagnosticoEtapaGuardando.
  ///
  /// In es, this message translates to:
  /// **'Guardando el diagnóstico…'**
  String get diagnosticoEtapaGuardando;

  /// No description provided for @manualesParaRevisar.
  ///
  /// In es, this message translates to:
  /// **'Manuales para revisar'**
  String get manualesParaRevisar;

  /// No description provided for @verManual.
  ///
  /// In es, this message translates to:
  /// **'Ver manual'**
  String get verManual;

  /// No description provided for @sinManualesParaRevisar.
  ///
  /// In es, this message translates to:
  /// **'No hay manuales pendientes de revisión.'**
  String get sinManualesParaRevisar;

  /// No description provided for @ingestaTitulo.
  ///
  /// In es, this message translates to:
  /// **'Buscar manual en la web'**
  String get ingestaTitulo;

  /// No description provided for @ingestaAyuda.
  ///
  /// In es, this message translates to:
  /// **'Solo fuentes permitidas. Revisa el contenido antes de aprobarlo.'**
  String get ingestaAyuda;

  /// No description provided for @ingestaUrl.
  ///
  /// In es, this message translates to:
  /// **'URL del manual'**
  String get ingestaUrl;

  /// No description provided for @ingestaMarca.
  ///
  /// In es, this message translates to:
  /// **'Marca'**
  String get ingestaMarca;

  /// No description provided for @ingestaModelo.
  ///
  /// In es, this message translates to:
  /// **'Modelo'**
  String get ingestaModelo;

  /// No description provided for @ingestaBoton.
  ///
  /// In es, this message translates to:
  /// **'Solicitar manual'**
  String get ingestaBoton;

  /// No description provided for @ingestaSolicitada.
  ///
  /// In es, this message translates to:
  /// **'La fuente quedó en cola. Revisa el resultado en esta bandeja.'**
  String get ingestaSolicitada;

  /// No description provided for @ingestasParaRevisar.
  ///
  /// In es, this message translates to:
  /// **'Fuentes solicitadas'**
  String get ingestasParaRevisar;

  /// No description provided for @verIngesta.
  ///
  /// In es, this message translates to:
  /// **'Ver contenido extraído'**
  String get verIngesta;

  /// No description provided for @verTareas.
  ///
  /// In es, this message translates to:
  /// **'Ver tareas detectadas'**
  String get verTareas;

  /// No description provided for @consultarBorrador.
  ///
  /// In es, this message translates to:
  /// **'Consultar borrador'**
  String get consultarBorrador;

  /// No description provided for @guardarTareas.
  ///
  /// In es, this message translates to:
  /// **'Guardar revisión'**
  String get guardarTareas;

  /// No description provided for @preguntaBorrador.
  ///
  /// In es, this message translates to:
  /// **'Pregunta sobre el borrador'**
  String get preguntaBorrador;

  /// No description provided for @consultar.
  ///
  /// In es, this message translates to:
  /// **'Consultar'**
  String get consultar;

  /// No description provided for @respuestaNoAprobada.
  ///
  /// In es, this message translates to:
  /// **'Contenido no aprobado. No se puede citar como Manual.'**
  String get respuestaNoAprobada;

  /// No description provided for @sinRespuestaBorrador.
  ///
  /// In es, this message translates to:
  /// **'No encontré esa información en el borrador.'**
  String get sinRespuestaBorrador;

  /// No description provided for @verPlan.
  ///
  /// In es, this message translates to:
  /// **'Ver plan de mantenimiento'**
  String get verPlan;

  /// No description provided for @planDeMantenimiento.
  ///
  /// In es, this message translates to:
  /// **'Plan de mantenimiento'**
  String get planDeMantenimiento;

  /// No description provided for @fechaCompraApp.
  ///
  /// In es, this message translates to:
  /// **'Fecha de compra'**
  String get fechaCompraApp;

  /// No description provided for @nivelDeRiesgo.
  ///
  /// In es, this message translates to:
  /// **'Nivel de riesgo'**
  String get nivelDeRiesgo;

  /// No description provided for @estadoAlDia.
  ///
  /// In es, this message translates to:
  /// **'Al día'**
  String get estadoAlDia;

  /// No description provided for @estadoProximo.
  ///
  /// In es, this message translates to:
  /// **'Próximo'**
  String get estadoProximo;

  /// No description provided for @estadoVencido.
  ///
  /// In es, this message translates to:
  /// **'Vencido'**
  String get estadoVencido;

  /// No description provided for @estadoSinFecha.
  ///
  /// In es, this message translates to:
  /// **'Sin fecha de compra'**
  String get estadoSinFecha;

  /// No description provided for @estadoSinConocimiento.
  ///
  /// In es, this message translates to:
  /// **'Sin conocimiento aprobado'**
  String get estadoSinConocimiento;

  /// No description provided for @estadoSinHorometro.
  ///
  /// In es, this message translates to:
  /// **'Sin contador de horas'**
  String get estadoSinHorometro;

  /// No description provided for @fuenteCita.
  ///
  /// In es, this message translates to:
  /// **'Fuente'**
  String get fuenteCita;

  /// No description provided for @preguntarAlAsistente.
  ///
  /// In es, this message translates to:
  /// **'Preguntar al Asistente'**
  String get preguntarAlAsistente;

  /// No description provided for @chatTitulo.
  ///
  /// In es, this message translates to:
  /// **'Conversación con el Asistente'**
  String get chatTitulo;

  /// No description provided for @chatTu.
  ///
  /// In es, this message translates to:
  /// **'Tú'**
  String get chatTu;

  /// No description provided for @chatAsistente.
  ///
  /// In es, this message translates to:
  /// **'Asistente de IA'**
  String get chatAsistente;

  /// No description provided for @chatEnProceso.
  ///
  /// In es, this message translates to:
  /// **'En proceso'**
  String get chatEnProceso;

  /// No description provided for @chatSinEvidencia.
  ///
  /// In es, this message translates to:
  /// **'Sin evidencia suficiente'**
  String get chatSinEvidencia;

  /// No description provided for @chatEnviar.
  ///
  /// In es, this message translates to:
  /// **'Enviar pregunta'**
  String get chatEnviar;

  /// No description provided for @chatPregunta.
  ///
  /// In es, this message translates to:
  /// **'Escribe tu pregunta'**
  String get chatPregunta;

  /// No description provided for @chatAviso.
  ///
  /// In es, this message translates to:
  /// **'El Asistente solo explica: no aprueba, no crea Borradores ni paga.'**
  String get chatAviso;

  /// No description provided for @chatCerrar.
  ///
  /// In es, this message translates to:
  /// **'Cerrar conversación'**
  String get chatCerrar;

  /// No description provided for @feedbackUtilidad.
  ///
  /// In es, this message translates to:
  /// **'¿Te sirvió el diagnóstico?'**
  String get feedbackUtilidad;

  /// No description provided for @feedbackSi.
  ///
  /// In es, this message translates to:
  /// **'Sí'**
  String get feedbackSi;

  /// No description provided for @feedbackNo.
  ///
  /// In es, this message translates to:
  /// **'No'**
  String get feedbackNo;

  /// No description provided for @feedbackRepuesto.
  ///
  /// In es, this message translates to:
  /// **'¿Era correcto el repuesto?'**
  String get feedbackRepuesto;

  /// No description provided for @feedbackGracias.
  ///
  /// In es, this message translates to:
  /// **'Gracias. Tu opinión quedó registrada.'**
  String get feedbackGracias;

  /// No description provided for @pagarPrueba.
  ///
  /// In es, this message translates to:
  /// **'Pagar en modo de prueba'**
  String get pagarPrueba;

  /// No description provided for @modoPruebaAviso.
  ///
  /// In es, this message translates to:
  /// **'Modo de prueba: no se hará ningún cargo.'**
  String get modoPruebaAviso;

  /// No description provided for @confirmarPagoTitulo.
  ///
  /// In es, this message translates to:
  /// **'Confirmar pago de prueba'**
  String get confirmarPagoTitulo;

  /// No description provided for @abrirCheckout.
  ///
  /// In es, this message translates to:
  /// **'Abrir checkout'**
  String get abrirCheckout;

  /// No description provided for @pagoPreparado.
  ///
  /// In es, this message translates to:
  /// **'La página de pago de prueba está lista.'**
  String get pagoPreparado;

  /// No description provided for @tituloAdministrar.
  ///
  /// In es, this message translates to:
  /// **'Administrar'**
  String get tituloAdministrar;

  /// No description provided for @editar.
  ///
  /// In es, this message translates to:
  /// **'Editar'**
  String get editar;

  /// No description provided for @tituloRepuestos.
  ///
  /// In es, this message translates to:
  /// **'Repuestos'**
  String get tituloRepuestos;

  /// No description provided for @estadoComponentes.
  ///
  /// In es, this message translates to:
  /// **'Estado de los componentes'**
  String get estadoComponentes;

  /// No description provided for @bitacoraPlataforma.
  ///
  /// In es, this message translates to:
  /// **'Bitácora de la plataforma'**
  String get bitacoraPlataforma;

  /// No description provided for @altas.
  ///
  /// In es, this message translates to:
  /// **'Altas'**
  String get altas;

  /// No description provided for @nuevaPyme.
  ///
  /// In es, this message translates to:
  /// **'Nueva PYME'**
  String get nuevaPyme;

  /// No description provided for @nuevoUsuario.
  ///
  /// In es, this message translates to:
  /// **'Nuevo usuario'**
  String get nuevoUsuario;

  /// No description provided for @nuevaMaquina.
  ///
  /// In es, this message translates to:
  /// **'Nueva máquina'**
  String get nuevaMaquina;

  /// No description provided for @interfazTecnico.
  ///
  /// In es, this message translates to:
  /// **'Interfaz técnico'**
  String get interfazTecnico;

  /// No description provided for @volverAlPanel.
  ///
  /// In es, this message translates to:
  /// **'Volver al panel'**
  String get volverAlPanel;

  /// No description provided for @datosDeEjemplo.
  ///
  /// In es, this message translates to:
  /// **'Vista de ejemplo. No son datos reales.'**
  String get datosDeEjemplo;

  /// No description provided for @operativo.
  ///
  /// In es, this message translates to:
  /// **'Operativo'**
  String get operativo;

  /// No description provided for @degradado.
  ///
  /// In es, this message translates to:
  /// **'Degradado'**
  String get degradado;

  /// No description provided for @caido.
  ///
  /// In es, this message translates to:
  /// **'Caído'**
  String get caido;

  /// No description provided for @estadoComponentesCompacto.
  ///
  /// In es, this message translates to:
  /// **'Componentes'**
  String get estadoComponentesCompacto;

  /// No description provided for @eventos.
  ///
  /// In es, this message translates to:
  /// **'Eventos'**
  String get eventos;

  /// No description provided for @comprobar.
  ///
  /// In es, this message translates to:
  /// **'Comprobar'**
  String get comprobar;

  /// No description provided for @sinEventos.
  ///
  /// In es, this message translates to:
  /// **'Sin eventos recientes'**
  String get sinEventos;

  /// No description provided for @estadoSinDatos.
  ///
  /// In es, this message translates to:
  /// **'Sin datos recientes'**
  String get estadoSinDatos;

  /// No description provided for @trazasAsistente.
  ///
  /// In es, this message translates to:
  /// **'Trazas del Asistente'**
  String get trazasAsistente;

  /// No description provided for @sinTrazas.
  ///
  /// In es, this message translates to:
  /// **'Sin ejecuciones registradas'**
  String get sinTrazas;

  /// No description provided for @ejecuciones.
  ///
  /// In es, this message translates to:
  /// **'Ejecuciones'**
  String get ejecuciones;

  /// No description provided for @fichaDelModelo.
  ///
  /// In es, this message translates to:
  /// **'Ficha del modelo'**
  String get fichaDelModelo;

  /// No description provided for @usoPrevisto.
  ///
  /// In es, this message translates to:
  /// **'Uso previsto'**
  String get usoPrevisto;

  /// No description provided for @mantenimientoRecomendado.
  ///
  /// In es, this message translates to:
  /// **'Mantenimiento recomendado'**
  String get mantenimientoRecomendado;

  /// No description provided for @sinFichaAprobada.
  ///
  /// In es, this message translates to:
  /// **'Aún no hay una ficha aprobada para esta máquina.'**
  String get sinFichaAprobada;

  /// No description provided for @tarea.
  ///
  /// In es, this message translates to:
  /// **'Tarea'**
  String get tarea;

  /// No description provided for @cadaCuanto.
  ///
  /// In es, this message translates to:
  /// **'Cada cuánto'**
  String get cadaCuanto;

  /// No description provided for @proxima.
  ///
  /// In es, this message translates to:
  /// **'Próxima'**
  String get proxima;

  /// No description provided for @verComo.
  ///
  /// In es, this message translates to:
  /// **'Cómo'**
  String get verComo;

  /// No description provided for @conocimientoAprobado.
  ///
  /// In es, this message translates to:
  /// **'Revisado por el Administrador · Fuente citada'**
  String get conocimientoAprobado;

  /// No description provided for @tableroHorasParo.
  ///
  /// In es, this message translates to:
  /// **'Horas de paro no planificado'**
  String get tableroHorasParo;

  /// No description provided for @tableroDisponibilidad.
  ///
  /// In es, this message translates to:
  /// **'Disponibilidad'**
  String get tableroDisponibilidad;

  /// No description provided for @tableroMtbf.
  ///
  /// In es, this message translates to:
  /// **'MTBF'**
  String get tableroMtbf;

  /// No description provided for @tableroMttr.
  ///
  /// In es, this message translates to:
  /// **'MTTR'**
  String get tableroMttr;

  /// No description provided for @tableroPrecision.
  ///
  /// In es, this message translates to:
  /// **'Precisión de alertas'**
  String get tableroPrecision;

  /// No description provided for @tableroSinDatos.
  ///
  /// In es, this message translates to:
  /// **'Sin datos para este mes'**
  String get tableroSinDatos;

  /// No description provided for @tableroError.
  ///
  /// In es, this message translates to:
  /// **'No se pudo cargar el tablero. Reintenta.'**
  String get tableroError;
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
