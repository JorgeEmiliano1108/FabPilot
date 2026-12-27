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

  /// No description provided for @ayudaTexto.
  ///
  /// In es, this message translates to:
  /// **'Usa la barra inferior para tus tareas principales y el menú para el resto. Cada pantalla explica sus estados de carga, error y sin conexión.'**
  String get ayudaTexto;

  /// No description provided for @acercaDeTexto.
  ///
  /// In es, this message translates to:
  /// **'FabPilot · Mantenimiento predictivo multiagente\nVersión {version}'**
  String acercaDeTexto(String version);

  /// No description provided for @temaSistema.
  ///
  /// In es, this message translates to:
  /// **'Sistema'**
  String get temaSistema;

  /// No description provided for @temaClaro.
  ///
  /// In es, this message translates to:
  /// **'Claro'**
  String get temaClaro;

  /// No description provided for @temaOscuro.
  ///
  /// In es, this message translates to:
  /// **'Oscuro'**
  String get temaOscuro;

  /// No description provided for @cerrarSesionResumen.
  ///
  /// In es, this message translates to:
  /// **'Se cerrará tu sesión en este dispositivo.'**
  String get cerrarSesionResumen;

  /// No description provided for @cerrarSesionConsecuencia.
  ///
  /// In es, this message translates to:
  /// **'Tendrás que volver a iniciar sesión para continuar.'**
  String get cerrarSesionConsecuencia;

  /// No description provided for @cerrarSesionConPendientes.
  ///
  /// In es, this message translates to:
  /// **'{n, plural, =1{Queda 1 paro sin enviar en este teléfono. Se conservará y se enviará cuando vuelvas a entrar con esta cuenta.} other{Quedan {n} paros sin enviar en este teléfono. Se conservarán y se enviarán cuando vuelvas a entrar con esta cuenta.}}'**
  String cerrarSesionConPendientes(num n);

  /// No description provided for @rolR04.
  ///
  /// In es, this message translates to:
  /// **'Técnico'**
  String get rolR04;

  /// No description provided for @rolR05.
  ///
  /// In es, this message translates to:
  /// **'Administrador'**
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
  /// **'Sin conexión. Lo que ves puede estar desactualizado.'**
  String get bannerSinConexion;

  /// No description provided for @paroGuardadoLocal.
  ///
  /// In es, this message translates to:
  /// **'Sin conexión. Tu paro se guardó en este teléfono y se enviará al reconectar.'**
  String get paroGuardadoLocal;

  /// No description provided for @pendientesDeEnvioTitulo.
  ///
  /// In es, this message translates to:
  /// **'Pendientes de envío'**
  String get pendientesDeEnvioTitulo;

  /// No description provided for @enviarAhora.
  ///
  /// In es, this message translates to:
  /// **'Enviar ahora'**
  String get enviarAhora;

  /// No description provided for @enviandoNDeM.
  ///
  /// In es, this message translates to:
  /// **'Enviando {actual} de {total}'**
  String enviandoNDeM(int actual, int total);

  /// No description provided for @paroEnviado.
  ///
  /// In es, this message translates to:
  /// **'Paro enviado.'**
  String get paroEnviado;

  /// No description provided for @colaOfflineNoDisponibleEnWeb.
  ///
  /// In es, this message translates to:
  /// **'En web no se guardan paros sin conexión.'**
  String get colaOfflineNoDisponibleEnWeb;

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

  /// No description provided for @todos.
  ///
  /// In es, this message translates to:
  /// **'Todos'**
  String get todos;

  /// No description provided for @limpiarFiltros.
  ///
  /// In es, this message translates to:
  /// **'Limpiar filtros'**
  String get limpiarFiltros;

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
  /// **'Riesgo {puntaje} · avisa desde {umbral}'**
  String puntajeContraUmbral(String puntaje, String umbral);

  /// No description provided for @puntajeSemantica.
  ///
  /// In es, this message translates to:
  /// **'Riesgo {puntaje}, avisa desde {umbral}'**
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
  /// **'¿Problemas para entrar?'**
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

  /// No description provided for @fechaCompraSeRegistraAlAlta.
  ///
  /// In es, this message translates to:
  /// **'La fecha de compra se registra al dar de alta la máquina.'**
  String get fechaCompraSeRegistraAlAlta;

  /// No description provided for @verMaquina.
  ///
  /// In es, this message translates to:
  /// **'Ver máquina'**
  String get verMaquina;

  /// No description provided for @eligeMaquinaParaNota.
  ///
  /// In es, this message translates to:
  /// **'Elige una máquina para guardar la nota.'**
  String get eligeMaquinaParaNota;

  /// No description provided for @fechaCompraAyuda.
  ///
  /// In es, this message translates to:
  /// **'Ej. 2026-10-25'**
  String get fechaCompraAyuda;

  /// No description provided for @umbralAyuda.
  ///
  /// In es, this message translates to:
  /// **'Entre 0 y 1 (ej. 0.70). Opcional: sin él el servidor usa 0.70.'**
  String get umbralAyuda;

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
  /// **'La app no está configurada para este servidor. Contacta al administrador de la aplicación.'**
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

  /// No description provided for @ayudaParaEntrar.
  ///
  /// In es, this message translates to:
  /// **'Ayuda para entrar'**
  String get ayudaParaEntrar;

  /// No description provided for @ayudaPasoRed.
  ///
  /// In es, this message translates to:
  /// **'Revisa que tengas conexión a internet.'**
  String get ayudaPasoRed;

  /// No description provided for @ayudaPasoCredenciales.
  ///
  /// In es, this message translates to:
  /// **'Escribe el correo y la contraseña de tu PYME.'**
  String get ayudaPasoCredenciales;

  /// No description provided for @ayudaPasoAdministrador.
  ///
  /// In es, this message translates to:
  /// **'Si sigue fallando, contacta al administrador de la aplicación.'**
  String get ayudaPasoAdministrador;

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
  /// **'Copiar informe para soporte'**
  String get diagnosticoCopiar;

  /// No description provided for @diagnosticoCopiado.
  ///
  /// In es, this message translates to:
  /// **'Informe copiado.'**
  String get diagnosticoCopiado;

  /// No description provided for @diagnosticoPrivacidad.
  ///
  /// In es, this message translates to:
  /// **'El informe no incluye tu correo ni tu contraseña.'**
  String get diagnosticoPrivacidad;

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

  /// No description provided for @diagnosticoConexionResponde.
  ///
  /// In es, this message translates to:
  /// **'El servidor respondió.'**
  String get diagnosticoConexionResponde;

  /// No description provided for @diagnosticoSinConfigurar.
  ///
  /// In es, this message translates to:
  /// **'Sin configurar'**
  String get diagnosticoSinConfigurar;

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

  /// No description provided for @hubResumen.
  ///
  /// In es, this message translates to:
  /// **'Resumen'**
  String get hubResumen;

  /// No description provided for @hubAlertas.
  ///
  /// In es, this message translates to:
  /// **'Alertas'**
  String get hubAlertas;

  /// No description provided for @hoy.
  ///
  /// In es, this message translates to:
  /// **'Hoy'**
  String get hoy;

  /// No description provided for @hubTodoEnOrden.
  ///
  /// In es, this message translates to:
  /// **'Todo en orden'**
  String get hubTodoEnOrden;

  /// No description provided for @hubTodoEnOrdenDetalle.
  ///
  /// In es, this message translates to:
  /// **'Sin alertas ni paros abiertos.'**
  String get hubTodoEnOrdenDetalle;

  /// No description provided for @hubRiesgoExplicacion.
  ///
  /// In es, this message translates to:
  /// **'El puntaje mide qué tan anómalo es el comportamiento reciente; no es una probabilidad de falla.'**
  String get hubRiesgoExplicacion;

  /// No description provided for @hubSinPuntaje.
  ///
  /// In es, this message translates to:
  /// **'Aún no hay una evaluación de riesgo para esta máquina.'**
  String get hubSinPuntaje;

  /// No description provided for @hubMaquinaNoEncontrada.
  ///
  /// In es, this message translates to:
  /// **'Esta máquina ya no está en tu PYME.'**
  String get hubMaquinaNoEncontrada;

  /// No description provided for @hubVerSeccion.
  ///
  /// In es, this message translates to:
  /// **'Ver todo'**
  String get hubVerSeccion;

  /// No description provided for @hubVolverAlResumen.
  ///
  /// In es, this message translates to:
  /// **'Volver al resumen'**
  String get hubVolverAlResumen;

  /// No description provided for @hubParoAbierto.
  ///
  /// In es, this message translates to:
  /// **'Paro abierto'**
  String get hubParoAbierto;

  /// No description provided for @hubIrAParos.
  ///
  /// In es, this message translates to:
  /// **'Ver paros'**
  String get hubIrAParos;

  /// No description provided for @hoyLoPrimero.
  ///
  /// In es, this message translates to:
  /// **'Lo primero'**
  String get hoyLoPrimero;

  /// No description provided for @hoyDespues.
  ///
  /// In es, this message translates to:
  /// **'Después'**
  String get hoyDespues;

  /// No description provided for @hoyRevisarAlerta.
  ///
  /// In es, this message translates to:
  /// **'Revisar alerta'**
  String get hoyRevisarAlerta;

  /// No description provided for @hoyVerPlan.
  ///
  /// In es, this message translates to:
  /// **'Ver plan'**
  String get hoyVerPlan;

  /// No description provided for @hoyVerTodo.
  ///
  /// In es, this message translates to:
  /// **'Ver todo ({total})'**
  String hoyVerTodo(int total);

  /// No description provided for @hoyPorEnviar.
  ///
  /// In es, this message translates to:
  /// **'Paros por enviar: {total}'**
  String hoyPorEnviar(int total);

  /// No description provided for @hoyRequiereDecision.
  ///
  /// In es, this message translates to:
  /// **'Requiere tu decisión'**
  String get hoyRequiereDecision;

  /// No description provided for @hoyEnOperacion.
  ///
  /// In es, this message translates to:
  /// **'En operación'**
  String get hoyEnOperacion;

  /// No description provided for @hoyEnAnalisis.
  ///
  /// In es, this message translates to:
  /// **'En análisis'**
  String get hoyEnAnalisis;

  /// No description provided for @hoyCargaParcial.
  ///
  /// In es, this message translates to:
  /// **'Algunas secciones no se actualizaron.'**
  String get hoyCargaParcial;

  /// No description provided for @hoyBorradoresPendientes.
  ///
  /// In es, this message translates to:
  /// **'Borradores pendientes'**
  String get hoyBorradoresPendientes;

  /// No description provided for @hoyParosAbiertos.
  ///
  /// In es, this message translates to:
  /// **'Paros abiertos'**
  String get hoyParosAbiertos;

  /// No description provided for @hoyMantenimiento.
  ///
  /// In es, this message translates to:
  /// **'Mantenimiento por fecha de compra'**
  String get hoyMantenimiento;

  /// No description provided for @maquinaMuda.
  ///
  /// In es, this message translates to:
  /// **'Máquina muda'**
  String get maquinaMuda;

  /// No description provided for @ultimaLectura.
  ///
  /// In es, this message translates to:
  /// **'Última lectura'**
  String get ultimaLectura;

  /// No description provided for @haceMinutos.
  ///
  /// In es, this message translates to:
  /// **'hace {minutos} min'**
  String haceMinutos(int minutos);

  /// No description provided for @haceHoras.
  ///
  /// In es, this message translates to:
  /// **'hace {horas} h'**
  String haceHoras(int horas);

  /// No description provided for @haceDias.
  ///
  /// In es, this message translates to:
  /// **'hace {dias} d'**
  String haceDias(int dias);

  /// No description provided for @sinRechazos.
  ///
  /// In es, this message translates to:
  /// **'Sin rechazos hoy'**
  String get sinRechazos;

  /// No description provided for @rechazoDelDia.
  ///
  /// In es, this message translates to:
  /// **'{porcentaje} % rechazado · {motivo}'**
  String rechazoDelDia(int porcentaje, String motivo);

  /// No description provided for @modoBasico.
  ///
  /// In es, this message translates to:
  /// **'Modo Básico'**
  String get modoBasico;

  /// No description provided for @modoPredictivo.
  ///
  /// In es, this message translates to:
  /// **'Modo Predictivo'**
  String get modoPredictivo;

  /// No description provided for @estadoMantenimiento.
  ///
  /// In es, this message translates to:
  /// **'Mantenimiento'**
  String get estadoMantenimiento;

  /// No description provided for @modoBasicoBanner.
  ///
  /// In es, this message translates to:
  /// **'Modo Básico: Mantenimiento por fecha de compra. Conecta sensores para activar la IA predictiva.'**
  String get modoBasicoBanner;

  /// No description provided for @intervaloPorDefecto.
  ///
  /// In es, this message translates to:
  /// **'Intervalo por defecto'**
  String get intervaloPorDefecto;

  /// No description provided for @revisar.
  ///
  /// In es, this message translates to:
  /// **'Revisar'**
  String get revisar;

  /// No description provided for @verTodos.
  ///
  /// In es, this message translates to:
  /// **'Ver todos'**
  String get verTodos;

  /// No description provided for @yaHayParoAbierto.
  ///
  /// In es, this message translates to:
  /// **'Ya hay un paro abierto en {maquina}. Ciérralo antes de registrar otro.'**
  String yaHayParoAbierto(String maquina);

  /// No description provided for @datosGuardadosHaceMinutos.
  ///
  /// In es, this message translates to:
  /// **'Mostrando datos de hace {n} min.'**
  String datosGuardadosHaceMinutos(int n);

  /// No description provided for @datosGuardadosHaceHoras.
  ///
  /// In es, this message translates to:
  /// **'Mostrando datos de hace {n} h.'**
  String datosGuardadosHaceHoras(int n);

  /// No description provided for @sesionVencidaBanner.
  ///
  /// In es, this message translates to:
  /// **'Sesión vencida. Puedes leer, pero no guardar cambios.'**
  String get sesionVencidaBanner;

  /// No description provided for @reanudarSesion.
  ///
  /// In es, this message translates to:
  /// **'Reanudar sesión'**
  String get reanudarSesion;

  /// No description provided for @contrasenaIncorrecta.
  ///
  /// In es, this message translates to:
  /// **'Contraseña incorrecta. Inténtalo de nuevo.'**
  String get contrasenaIncorrecta;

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

  /// No description provided for @logs.
  ///
  /// In es, this message translates to:
  /// **'Logs'**
  String get logs;

  /// No description provided for @buscarEnLogs.
  ///
  /// In es, this message translates to:
  /// **'Buscar en logs'**
  String get buscarEnLogs;

  /// No description provided for @todosLosNiveles.
  ///
  /// In es, this message translates to:
  /// **'Todos'**
  String get todosLosNiveles;

  /// No description provided for @nivelInfo.
  ///
  /// In es, this message translates to:
  /// **'Info'**
  String get nivelInfo;

  /// No description provided for @nivelAviso.
  ///
  /// In es, this message translates to:
  /// **'Aviso'**
  String get nivelAviso;

  /// No description provided for @nivelError.
  ///
  /// In es, this message translates to:
  /// **'Error'**
  String get nivelError;

  /// No description provided for @nivelCritico.
  ///
  /// In es, this message translates to:
  /// **'Crítico'**
  String get nivelCritico;

  /// No description provided for @sinLogs.
  ///
  /// In es, this message translates to:
  /// **'No hay logs para mostrar.'**
  String get sinLogs;

  /// No description provided for @detalleDelLog.
  ///
  /// In es, this message translates to:
  /// **'Detalle del log'**
  String get detalleDelLog;

  /// No description provided for @solicitud.
  ///
  /// In es, this message translates to:
  /// **'Solicitud'**
  String get solicitud;

  /// No description provided for @actualizar.
  ///
  /// In es, this message translates to:
  /// **'Actualizar'**
  String get actualizar;

  /// No description provided for @nivel.
  ///
  /// In es, this message translates to:
  /// **'Nivel'**
  String get nivel;

  /// No description provided for @componente.
  ///
  /// In es, this message translates to:
  /// **'Componente'**
  String get componente;

  /// No description provided for @evento.
  ///
  /// In es, this message translates to:
  /// **'Evento'**
  String get evento;

  /// No description provided for @mensaje.
  ///
  /// In es, this message translates to:
  /// **'Mensaje'**
  String get mensaje;

  /// No description provided for @fecha.
  ///
  /// In es, this message translates to:
  /// **'Fecha'**
  String get fecha;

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

  /// No description provided for @origenSugerenciaIA.
  ///
  /// In es, this message translates to:
  /// **'Sugerencia del asistente'**
  String get origenSugerenciaIA;

  /// No description provided for @origenNoEjecutada.
  ///
  /// In es, this message translates to:
  /// **'No ejecutada'**
  String get origenNoEjecutada;

  /// No description provided for @origenDatoRegistrado.
  ///
  /// In es, this message translates to:
  /// **'Registrado'**
  String get origenDatoRegistrado;

  /// No description provided for @origenRegistradoPor.
  ///
  /// In es, this message translates to:
  /// **'Registrado por {actor}'**
  String origenRegistradoPor(String actor);

  /// No description provided for @origenDecisionHumana.
  ///
  /// In es, this message translates to:
  /// **'Decisión humana'**
  String get origenDecisionHumana;

  /// No description provided for @origenDecididoPor.
  ///
  /// In es, this message translates to:
  /// **'Decidido por {actor}'**
  String origenDecididoPor(String actor);

  /// No description provided for @origenSistema.
  ///
  /// In es, this message translates to:
  /// **'Generado por el sistema'**
  String get origenSistema;

  /// No description provided for @propuestaEnviando.
  ///
  /// In es, this message translates to:
  /// **'Enviando la decisión…'**
  String get propuestaEnviando;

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

  /// No description provided for @nuevoParo.
  ///
  /// In es, this message translates to:
  /// **'Nuevo paro'**
  String get nuevoParo;

  /// No description provided for @maquinaDelUltimoParo.
  ///
  /// In es, this message translates to:
  /// **'La del último paro. Cámbiala si no es esta.'**
  String get maquinaDelUltimoParo;

  /// No description provided for @cerrarParo.
  ///
  /// In es, this message translates to:
  /// **'Cerrar paro'**
  String get cerrarParo;

  /// No description provided for @confirmarParo.
  ///
  /// In es, this message translates to:
  /// **'Confirmar paro'**
  String get confirmarParo;

  /// No description provided for @estadoPorRevisar.
  ///
  /// In es, this message translates to:
  /// **'Por revisar'**
  String get estadoPorRevisar;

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

  /// No description provided for @desactivarComponenteTitulo.
  ///
  /// In es, this message translates to:
  /// **'¿Desactivar {nombre}?'**
  String desactivarComponenteTitulo(String nombre);

  /// No description provided for @desactivarComponenteConsecuencia.
  ///
  /// In es, this message translates to:
  /// **'Dejará de aparecer en las propuestas. Su historial y sus paros se conservan.'**
  String get desactivarComponenteConsecuencia;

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

  /// No description provided for @notaGuardadaSinActualizar.
  ///
  /// In es, this message translates to:
  /// **'Nota guardada. No pudimos actualizar el informe.'**
  String get notaGuardadaSinActualizar;

  /// No description provided for @todasLasEntradas.
  ///
  /// In es, this message translates to:
  /// **'Todas'**
  String get todasLasEntradas;

  /// No description provided for @tipoNotaTecnica.
  ///
  /// In es, this message translates to:
  /// **'Nota técnica'**
  String get tipoNotaTecnica;

  /// No description provided for @tipoCierreParo.
  ///
  /// In es, this message translates to:
  /// **'Cierre de paro'**
  String get tipoCierreParo;

  /// No description provided for @tipoCorreccionParo.
  ///
  /// In es, this message translates to:
  /// **'Corrección de paro'**
  String get tipoCorreccionParo;

  /// No description provided for @tipoDecisionBorrador.
  ///
  /// In es, this message translates to:
  /// **'Decisión de borrador'**
  String get tipoDecisionBorrador;

  /// No description provided for @tipoAgente.
  ///
  /// In es, this message translates to:
  /// **'Agente'**
  String get tipoAgente;

  /// No description provided for @tipoSistema.
  ///
  /// In es, this message translates to:
  /// **'Sistema'**
  String get tipoSistema;

  /// No description provided for @autor.
  ///
  /// In es, this message translates to:
  /// **'Autor'**
  String get autor;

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

  /// No description provided for @causaObligatoria.
  ///
  /// In es, this message translates to:
  /// **'Escribe la causa del paro.'**
  String get causaObligatoria;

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
  /// **'¿Qué hiciste?'**
  String get accion;

  /// No description provided for @bitacoraElegirMaquina.
  ///
  /// In es, this message translates to:
  /// **'Elige una máquina para escribir.'**
  String get bitacoraElegirMaquina;

  /// No description provided for @tipoAviso.
  ///
  /// In es, this message translates to:
  /// **'Aviso'**
  String get tipoAviso;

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

  /// No description provided for @evidenciaTituloParo.
  ///
  /// In es, this message translates to:
  /// **'Paro {referencia}'**
  String evidenciaTituloParo(String referencia);

  /// No description provided for @evidenciaTituloManual.
  ///
  /// In es, this message translates to:
  /// **'Manual {referencia}'**
  String evidenciaTituloManual(String referencia);

  /// No description provided for @evidenciaSoloLectura.
  ///
  /// In es, this message translates to:
  /// **'Dato original de solo lectura.'**
  String get evidenciaSoloLectura;

  /// No description provided for @evidenciaManualAprobado.
  ///
  /// In es, this message translates to:
  /// **'Manual aprobado por un Técnico · solo lectura.'**
  String get evidenciaManualAprobado;

  /// No description provided for @horaInicio.
  ///
  /// In es, this message translates to:
  /// **'Hora de inicio'**
  String get horaInicio;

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

  /// No description provided for @marcarTodas.
  ///
  /// In es, this message translates to:
  /// **'Marcar todo como leído'**
  String get marcarTodas;

  /// No description provided for @verAlerta.
  ///
  /// In es, this message translates to:
  /// **'Ver alerta'**
  String get verAlerta;

  /// No description provided for @sinParosRegistrados.
  ///
  /// In es, this message translates to:
  /// **'No hay paros registrados.'**
  String get sinParosRegistrados;

  /// No description provided for @notificacionDeAlerta.
  ///
  /// In es, this message translates to:
  /// **'Alerta'**
  String get notificacionDeAlerta;

  /// No description provided for @notificacionDeMantenimiento.
  ///
  /// In es, this message translates to:
  /// **'Mantenimiento'**
  String get notificacionDeMantenimiento;

  /// No description provided for @notificacionDeBorrador.
  ///
  /// In es, this message translates to:
  /// **'Borrador de compra'**
  String get notificacionDeBorrador;

  /// No description provided for @maquinaDetenida.
  ///
  /// In es, this message translates to:
  /// **'Detenida'**
  String get maquinaDetenida;

  /// No description provided for @maquinaConAlerta.
  ///
  /// In es, this message translates to:
  /// **'Con alerta'**
  String get maquinaConAlerta;

  /// No description provided for @porQueSePropone.
  ///
  /// In es, this message translates to:
  /// **'Por qué se propone'**
  String get porQueSePropone;

  /// No description provided for @cargandoCausa.
  ///
  /// In es, this message translates to:
  /// **'Cargando la causa…'**
  String get cargandoCausa;

  /// No description provided for @causaNoDisponible.
  ///
  /// In es, this message translates to:
  /// **'No pudimos cargar la causa.'**
  String get causaNoDisponible;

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

  /// No description provided for @diagnosticoAnalizando.
  ///
  /// In es, this message translates to:
  /// **'Analizando la alerta… puede tardar hasta un minuto.'**
  String get diagnosticoAnalizando;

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

  /// No description provided for @chatDiagnostico.
  ///
  /// In es, this message translates to:
  /// **'Diagnóstico'**
  String get chatDiagnostico;

  /// No description provided for @chatEvidencias.
  ///
  /// In es, this message translates to:
  /// **'Evidencias: {n}'**
  String chatEvidencias(int n);

  /// No description provided for @chatPreguntaPorQue.
  ///
  /// In es, this message translates to:
  /// **'Pregunta por qué el Asistente llegó a este diagnóstico.'**
  String get chatPreguntaPorQue;

  /// No description provided for @chatSinRespuesta.
  ///
  /// In es, this message translates to:
  /// **'El Asistente tardó demasiado. Inténtalo de nuevo.'**
  String get chatSinRespuesta;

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

  /// No description provided for @feedbackGracias.
  ///
  /// In es, this message translates to:
  /// **'Gracias. Tu opinión quedó registrada.'**
  String get feedbackGracias;

  /// No description provided for @abrirCheckout.
  ///
  /// In es, this message translates to:
  /// **'Abrir checkout'**
  String get abrirCheckout;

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

  /// No description provided for @guardar.
  ///
  /// In es, this message translates to:
  /// **'Guardar'**
  String get guardar;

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

  /// No description provided for @rol.
  ///
  /// In es, this message translates to:
  /// **'Rol'**
  String get rol;

  /// No description provided for @empresa.
  ///
  /// In es, this message translates to:
  /// **'Empresa'**
  String get empresa;

  /// No description provided for @eligeEmpresa.
  ///
  /// In es, this message translates to:
  /// **'Elige una empresa'**
  String get eligeEmpresa;

  /// No description provided for @eligeEmpresaParaContinuar.
  ///
  /// In es, this message translates to:
  /// **'Elige una empresa para continuar.'**
  String get eligeEmpresaParaContinuar;

  /// No description provided for @errorCargarEmpresas.
  ///
  /// In es, this message translates to:
  /// **'No pudimos cargar las empresas. Vuelve a abrir esta sección.'**
  String get errorCargarEmpresas;

  /// No description provided for @umbralEntreCeroYUno.
  ///
  /// In es, this message translates to:
  /// **'Entre 0 y 1 (ej. 0.70).'**
  String get umbralEntreCeroYUno;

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
  /// **'Revisado por un Técnico · Fuente citada'**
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

  /// No description provided for @mostrandoDeTotal.
  ///
  /// In es, this message translates to:
  /// **'Mostrando {mostrados} de {total}'**
  String mostrandoDeTotal(int mostrados, int total);

  /// No description provided for @cargarMas.
  ///
  /// In es, this message translates to:
  /// **'Cargar más'**
  String get cargarMas;

  /// No description provided for @tituloBuzon.
  ///
  /// In es, this message translates to:
  /// **'Buzón de recomendaciones'**
  String get tituloBuzon;

  /// No description provided for @buzon.
  ///
  /// In es, this message translates to:
  /// **'Buzón'**
  String get buzon;

  /// No description provided for @buzonIntroduccion.
  ///
  /// In es, this message translates to:
  /// **'¿Qué mejorarías de FabPilot? Cuéntanos qué te estorba o qué te falta.'**
  String get buzonIntroduccion;

  /// No description provided for @tuRecomendacion.
  ///
  /// In es, this message translates to:
  /// **'Tu recomendación'**
  String get tuRecomendacion;

  /// No description provided for @buzonAviso.
  ///
  /// In es, this message translates to:
  /// **'La leerá el administrador de la aplicación, junto con el nombre de tu empresa y tu rol. No escribas datos personales ni de clientes.'**
  String get buzonAviso;

  /// No description provided for @enviar.
  ///
  /// In es, this message translates to:
  /// **'Enviar'**
  String get enviar;

  /// No description provided for @recomendacionVacia.
  ///
  /// In es, this message translates to:
  /// **'Escribe tu recomendación antes de enviarla.'**
  String get recomendacionVacia;

  /// No description provided for @recomendacionEnviada.
  ///
  /// In es, this message translates to:
  /// **'Gracias. Tu recomendación llegó.'**
  String get recomendacionEnviada;

  /// No description provided for @recomendacionNoEnviada.
  ///
  /// In es, this message translates to:
  /// **'No pudimos enviarla. Tu texto sigue aquí; inténtalo cuando tengas conexión.'**
  String get recomendacionNoEnviada;

  /// No description provided for @buzonVacio.
  ///
  /// In es, this message translates to:
  /// **'Todavía no hay recomendaciones.'**
  String get buzonVacio;

  /// No description provided for @errorCargar.
  ///
  /// In es, this message translates to:
  /// **'No pudimos cargar más. Inténtalo de nuevo.'**
  String get errorCargar;

  /// No description provided for @usuarios.
  ///
  /// In es, this message translates to:
  /// **'Usuarios'**
  String get usuarios;

  /// No description provided for @sinUsuarios.
  ///
  /// In es, this message translates to:
  /// **'Sin usuarios'**
  String get sinUsuarios;

  /// No description provided for @cuentaDesactivada.
  ///
  /// In es, this message translates to:
  /// **'Desactivada'**
  String get cuentaDesactivada;

  /// No description provided for @desactivarCuenta.
  ///
  /// In es, this message translates to:
  /// **'Desactivar cuenta'**
  String get desactivarCuenta;

  /// No description provided for @reactivarCuenta.
  ///
  /// In es, this message translates to:
  /// **'Reactivar cuenta'**
  String get reactivarCuenta;

  /// No description provided for @desactivar.
  ///
  /// In es, this message translates to:
  /// **'Desactivar'**
  String get desactivar;

  /// No description provided for @reactivar.
  ///
  /// In es, this message translates to:
  /// **'Reactivar'**
  String get reactivar;

  /// No description provided for @desactivarCuentaConsecuencia.
  ///
  /// In es, this message translates to:
  /// **'La persona perderá el acceso de inmediato. Podrás reactivar la cuenta después.'**
  String get desactivarCuentaConsecuencia;

  /// No description provided for @reactivarCuentaConsecuencia.
  ///
  /// In es, this message translates to:
  /// **'La persona podrá volver a iniciar sesión con su contraseña.'**
  String get reactivarCuentaConsecuencia;

  /// No description provided for @restablecerClave.
  ///
  /// In es, this message translates to:
  /// **'Restablecer contraseña'**
  String get restablecerClave;

  /// No description provided for @restablecer.
  ///
  /// In es, this message translates to:
  /// **'Restablecer'**
  String get restablecer;

  /// No description provided for @claveTemporal.
  ///
  /// In es, this message translates to:
  /// **'Contraseña temporal'**
  String get claveTemporal;

  /// No description provided for @restablecerClaveConsecuencia.
  ///
  /// In es, this message translates to:
  /// **'La contraseña actual dejará de servir y se cerrarán sus sesiones. Entrégale la nueva en persona.'**
  String get restablecerClaveConsecuencia;

  /// No description provided for @claveRestablecida.
  ///
  /// In es, this message translates to:
  /// **'Contraseña restablecida'**
  String get claveRestablecida;

  /// No description provided for @tituloMantenimiento.
  ///
  /// In es, this message translates to:
  /// **'Mantenimiento'**
  String get tituloMantenimiento;

  /// No description provided for @tituloMantenimientoCompacto.
  ///
  /// In es, this message translates to:
  /// **'Revisiones'**
  String get tituloMantenimientoCompacto;

  /// No description provided for @proximaRevision.
  ///
  /// In es, this message translates to:
  /// **'Próxima revisión: {fecha}'**
  String proximaRevision(String fecha);

  /// No description provided for @costoDelParo.
  ///
  /// In es, this message translates to:
  /// **'Si se detiene, cuesta cerca de \${monto} MXN ({horas} h).'**
  String costoDelParo(String monto, String horas);

  /// No description provided for @faltaFechaDeCompra.
  ///
  /// In es, this message translates to:
  /// **'Anota la fecha de compra para calcular cuándo revisarla.'**
  String get faltaFechaDeCompra;

  /// No description provided for @faltaCosto.
  ///
  /// In es, this message translates to:
  /// **'Anota el costo por hora de paro para estimar cuánto cuesta.'**
  String get faltaCosto;

  /// No description provided for @faltanParos.
  ///
  /// In es, this message translates to:
  /// **'Aún no hay paros sin planear cerrados para saber cuánto dura uno.'**
  String get faltanParos;

  /// No description provided for @baseFallas.
  ///
  /// In es, this message translates to:
  /// **'Según el tiempo entre sus fallas.'**
  String get baseFallas;

  /// No description provided for @baseFicha.
  ///
  /// In es, this message translates to:
  /// **'Según su manual aprobado.'**
  String get baseFicha;

  /// No description provided for @baseIntervalo.
  ///
  /// In es, this message translates to:
  /// **'Calculada desde la compra o la última revisión; no predice una falla.'**
  String get baseIntervalo;

  /// No description provided for @anotarDatos.
  ///
  /// In es, this message translates to:
  /// **'Anotar datos'**
  String get anotarDatos;

  /// No description provided for @tableroCostoParos.
  ///
  /// In es, this message translates to:
  /// **'Costo de los paros sin planear'**
  String get tableroCostoParos;

  /// No description provided for @tableroParosSinCosto.
  ///
  /// In es, this message translates to:
  /// **'{n, plural, =1{1 paro es de una máquina sin costo por hora anotado.} other{{n} paros son de máquinas sin costo por hora anotado.}}'**
  String tableroParosSinCosto(int n);

  /// No description provided for @verParosDeLaMaquina.
  ///
  /// In es, this message translates to:
  /// **'Ver paros de esta máquina'**
  String get verParosDeLaMaquina;

  /// No description provided for @escribirNota.
  ///
  /// In es, this message translates to:
  /// **'Escribir nota técnica'**
  String get escribirNota;

  /// No description provided for @registrarRevision.
  ///
  /// In es, this message translates to:
  /// **'Registrar revisión'**
  String get registrarRevision;

  /// No description provided for @costoPorHora.
  ///
  /// In es, this message translates to:
  /// **'Costo por hora de paro (MXN)'**
  String get costoPorHora;

  /// No description provided for @costoPorHoraAyuda.
  ///
  /// In es, this message translates to:
  /// **'Opcional. Lo que se pierde si esta máquina se detiene una hora.'**
  String get costoPorHoraAyuda;

  /// No description provided for @costoInvalido.
  ///
  /// In es, this message translates to:
  /// **'Escribe un número, sin signos.'**
  String get costoInvalido;

  /// No description provided for @licenciaDePyme.
  ///
  /// In es, this message translates to:
  /// **'Licencia de una PYME'**
  String get licenciaDePyme;

  /// No description provided for @limiteDeMaquinas.
  ///
  /// In es, this message translates to:
  /// **'Límite de máquinas'**
  String get limiteDeMaquinas;

  /// No description provided for @licenciaVence.
  ///
  /// In es, this message translates to:
  /// **'Vence (opcional)'**
  String get licenciaVence;

  /// No description provided for @licenciaVenceAyuda.
  ///
  /// In es, this message translates to:
  /// **'Vacío: no vence. Ej. 2027-12-31'**
  String get licenciaVenceAyuda;

  /// No description provided for @limiteInvalido.
  ///
  /// In es, this message translates to:
  /// **'Escribe un número entero de 0 a 10000.'**
  String get limiteInvalido;

  /// No description provided for @usoDeLicencia.
  ///
  /// In es, this message translates to:
  /// **'Usa {usadas} de {limite} máquinas.'**
  String usoDeLicencia(int usadas, int limite);

  /// No description provided for @cambiarContrasena.
  ///
  /// In es, this message translates to:
  /// **'Cambiar mi contraseña'**
  String get cambiarContrasena;

  /// No description provided for @contrasenaActual.
  ///
  /// In es, this message translates to:
  /// **'Contraseña actual'**
  String get contrasenaActual;

  /// No description provided for @contrasenaNueva.
  ///
  /// In es, this message translates to:
  /// **'Contraseña nueva'**
  String get contrasenaNueva;

  /// No description provided for @contrasenaRepetida.
  ///
  /// In es, this message translates to:
  /// **'Repite la contraseña nueva'**
  String get contrasenaRepetida;

  /// No description provided for @cambiaLaTemporal.
  ///
  /// In es, this message translates to:
  /// **'Tu contraseña es temporal. Cámbiala para continuar.'**
  String get cambiaLaTemporal;

  /// No description provided for @escribeContrasenaActual.
  ///
  /// In es, this message translates to:
  /// **'Escribe tu contraseña actual.'**
  String get escribeContrasenaActual;

  /// No description provided for @contrasenaCorta.
  ///
  /// In es, this message translates to:
  /// **'Usa 12 caracteres o más.'**
  String get contrasenaCorta;

  /// No description provided for @contrasenasNoCoinciden.
  ///
  /// In es, this message translates to:
  /// **'Las dos contraseñas nuevas no coinciden.'**
  String get contrasenasNoCoinciden;

  /// No description provided for @contrasenaRechazada.
  ///
  /// In es, this message translates to:
  /// **'No se aceptó. Revisa la contraseña actual; la nueva debe ser distinta, no común y no parecida a tu correo.'**
  String get contrasenaRechazada;

  /// No description provided for @contrasenaCambiada.
  ///
  /// In es, this message translates to:
  /// **'Contraseña cambiada.'**
  String get contrasenaCambiada;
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
