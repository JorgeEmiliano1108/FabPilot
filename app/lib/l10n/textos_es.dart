// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'textos.dart';

// ignore_for_file: type=lint

/// The translations for Spanish Castilian (`es`).
class TextosEs extends Textos {
  TextosEs([String locale = 'es']) : super(locale);

  @override
  String get nombreApp => 'FabPilot';

  @override
  String pantallaEnConstruccion(int sprint) {
    return 'Esta pantalla se construye en el Sprint $sprint.';
  }

  @override
  String get tituloInicioSesion => 'Inicio de sesión';

  @override
  String get tituloMaquinas => 'Máquinas';

  @override
  String get tituloParos => 'Paros';

  @override
  String get tituloAlerta => 'Alerta';

  @override
  String get tituloTablero => 'Tablero';

  @override
  String get tituloNotificaciones => 'Notificaciones';

  @override
  String get abrirMenu => 'Abrir menú';

  @override
  String notificacionesConConteo(int n) {
    return 'Notificaciones, $n sin leer';
  }

  @override
  String get volver => 'Volver';

  @override
  String pendientesDeEnviar(int n) {
    return 'Pendientes de enviar ($n)';
  }

  @override
  String get ayuda => 'Ayuda';

  @override
  String get apariencia => 'Apariencia';

  @override
  String get acercaDe => 'Acerca de';

  @override
  String get cerrarSesion => 'Cerrar sesión';

  @override
  String get ayudaTexto =>
      'Usa la barra inferior para tus tareas principales y el menú para el resto. Cada pantalla explica sus estados de carga, error y sin conexión.';

  @override
  String acercaDeTexto(String version) {
    return 'FabPilot · Mantenimiento predictivo multiagente\nVersión $version';
  }

  @override
  String get temaSistema => 'Sistema';

  @override
  String get temaClaro => 'Claro';

  @override
  String get temaOscuro => 'Oscuro';

  @override
  String get cerrarSesionResumen => 'Se cerrará tu sesión en este dispositivo.';

  @override
  String get cerrarSesionConsecuencia =>
      'Tendrás que volver a iniciar sesión para continuar.';

  @override
  String cerrarSesionConPendientes(num n) {
    String _temp0 = intl.Intl.pluralLogic(
      n,
      locale: localeName,
      other:
          'Quedan $n paros sin enviar en este teléfono. Se conservarán y se enviarán cuando vuelvas a entrar con esta cuenta.',
      one: 'Queda 1 paro sin enviar en este teléfono. Se conservará y se enviará cuando vuelvas a entrar con esta cuenta.',
    );
    return '$_temp0';
  }

  @override
  String get rolR04 => 'Técnico';

  @override
  String get rolR05 => 'Administrador';

  @override
  String get estadoCargando => 'Cargando';

  @override
  String get estadoVacioAccion => 'Actualizar';

  @override
  String get estadoErrorTitulo => 'No pudimos cargar la información.';

  @override
  String get estadoErrorCuerpo =>
      'Algo falló al hablar con el servidor. Inténtalo de nuevo.';

  @override
  String get reintentar => 'Reintentar';

  @override
  String get bannerSinConexion =>
      'Sin conexión. Lo que ves puede estar desactualizado.';

  @override
  String get paroGuardadoLocal =>
      'Sin conexión. Tu paro se guardó en este teléfono y se enviará al reconectar.';

  @override
  String get pendientesDeEnvioTitulo => 'Pendientes de envío';

  @override
  String get enviarAhora => 'Enviar ahora';

  @override
  String enviandoNDeM(int actual, int total) {
    return 'Enviando $actual de $total';
  }

  @override
  String get paroEnviado => 'Paro enviado.';

  @override
  String get colaOfflineNoDisponibleEnWeb =>
      'En web no se guardan paros sin conexión.';

  @override
  String get bannerSinConexionParos =>
      'Sin conexión. Tu paro se guardó en este teléfono y se enviará al reconectar.';

  @override
  String get sesionVencidaTitulo => 'Tu sesión venció';

  @override
  String get sesionVencidaCuerpo =>
      'Por seguridad, escribe de nuevo tu contraseña. Lo que estabas haciendo sigue abierto.';

  @override
  String get contrasena => 'Contraseña';

  @override
  String get continuar => 'Continuar';

  @override
  String enviandoParos(int actual, int total) {
    return 'Enviando $actual de $total';
  }

  @override
  String get estadoPendienteDeEnviar => 'Pendiente de envío';

  @override
  String get estadoSincronizado => 'Sincronizado';

  @override
  String get estadoErrorDeEnvio => 'Error de envío';

  @override
  String get riesgoBajo => 'Bajo';

  @override
  String get riesgoMedio => 'Medio';

  @override
  String get riesgoAlto => 'Alto';

  @override
  String get riesgoBajoSemantica => 'Riesgo bajo';

  @override
  String get riesgoMedioSemantica => 'Riesgo medio';

  @override
  String get riesgoAltoSemantica => 'Riesgo alto';

  @override
  String get estadoAbierto => 'Abierto';

  @override
  String get estadoCerrado => 'Cerrado';

  @override
  String get estadoEnProceso => 'En proceso';

  @override
  String get estadoCompleto => 'Completo';

  @override
  String get estadoIncompleto => 'Incompleto';

  @override
  String get estadoSinEvidencia => 'Sin evidencia suficiente';

  @override
  String get estadoBorrador => 'Borrador';

  @override
  String get estadoAprobado => 'Aprobado';

  @override
  String get estadoRechazado => 'Rechazado';

  @override
  String get mostrarContrasena => 'Mostrar contraseña';

  @override
  String get ocultarContrasena => 'Ocultar contraseña';

  @override
  String enProgreso(String accion) {
    return '$accion, en curso';
  }

  @override
  String get sinDatosGuardados => 'No hay datos guardados en este teléfono.';

  @override
  String get cancelar => 'Cancelar';

  @override
  String get maquina => 'Máquina';

  @override
  String get buscarMaquina => 'Buscar máquina';

  @override
  String get ningunaMaquina => 'Ninguna máquina coincide con la búsqueda.';

  @override
  String get todos => 'Todos';

  @override
  String get limpiarFiltros => 'Limpiar filtros';

  @override
  String get ultimaUsada => 'Última usada';

  @override
  String get elegirMaquina => 'Elige una máquina';

  @override
  String puntajeContraUmbral(String puntaje, String umbral) {
    return 'Riesgo $puntaje · avisa desde $umbral';
  }

  @override
  String puntajeSemantica(String puntaje, String umbral) {
    return 'Riesgo $puntaje, avisa desde $umbral';
  }

  @override
  String verDetalle(String elemento) {
    return 'Ver detalle de $elemento';
  }

  @override
  String ocultarDetalle(String elemento) {
    return 'Ocultar detalle de $elemento';
  }

  @override
  String get correoElectronico => 'Correo electrónico';

  @override
  String get iniciarSesion => 'Iniciar sesión';

  @override
  String get problemasParaEntrar => '¿Problemas para entrar?';

  @override
  String get correoInvalido =>
      'Escribe un correo válido, como nombre@empresa.com';

  @override
  String get contrasenaVacia => 'Escribe tu contraseña.';

  @override
  String get credencialesIncorrectas => 'Correo o contraseña incorrectos.';

  @override
  String cuentaBloqueadaHasta(String hora) {
    return 'Tu cuenta está bloqueada por un tiempo. Intenta de nuevo a las $hora.';
  }

  @override
  String get cuentaBloqueada =>
      'Tu cuenta está bloqueada por un tiempo. Inténtalo más tarde.';

  @override
  String get accesoSinConexion =>
      'No hay conexión. Revisa tu red e inténtalo de nuevo.';

  @override
  String get fechaCompraSeRegistraAlAlta =>
      'La fecha de compra se registra al dar de alta la máquina.';

  @override
  String get verMaquina => 'Ver máquina';

  @override
  String get eligeMaquinaParaNota => 'Elige una máquina para guardar la nota.';

  @override
  String get fechaCompraAyuda => 'Ej. 2026-10-25';

  @override
  String get umbralAyuda =>
      'Entre 0 y 1 (ej. 0.70). Opcional: sin él el servidor usa 0.70.';

  @override
  String get servidorDespertando =>
      'El servidor está despertando. Espera un momento e inténtalo de nuevo.';

  @override
  String get servidorNoVerificado =>
      'No pudimos verificar el servidor. Revisa la fecha y hora de tu teléfono.';

  @override
  String get appSinConfigurar =>
      'La app no está configurada para este servidor. Contacta al administrador de la aplicación.';

  @override
  String get accesoFallido => 'No pudimos iniciar sesión. Inténtalo de nuevo.';

  @override
  String get servidorNoDisponible =>
      'El servidor no está disponible en este momento. Inténtalo de nuevo en un minuto.';

  @override
  String get respuestaInesperada =>
      'El servidor respondió algo inesperado. Inténtalo de nuevo o actualiza la app.';

  @override
  String get sesionNoGuardada =>
      'No pudimos guardar tu sesión en este teléfono. Inténtalo de nuevo.';

  @override
  String get diagnosticoDeAcceso => 'Diagnóstico de acceso';

  @override
  String get ayudaParaEntrar => 'Ayuda para entrar';

  @override
  String get ayudaPasoRed => 'Revisa que tengas conexión a internet.';

  @override
  String get ayudaPasoCredenciales =>
      'Escribe el correo y la contraseña de tu PYME.';

  @override
  String get ayudaPasoAdministrador =>
      'Si sigue fallando, contacta al administrador de la aplicación.';

  @override
  String get diagnosticoApp => 'App';

  @override
  String get diagnosticoServidor => 'Servidor';

  @override
  String get diagnosticoTelefono => 'Teléfono';

  @override
  String get diagnosticoUltimoError => 'Último error';

  @override
  String get diagnosticoConexion => 'Conexión';

  @override
  String get diagnosticoProbar => 'Probar conexión';

  @override
  String get diagnosticoCopiar => 'Copiar informe para soporte';

  @override
  String get diagnosticoCopiado => 'Informe copiado.';

  @override
  String get diagnosticoPrivacidad =>
      'El informe no incluye tu correo ni tu contraseña.';

  @override
  String get diagnosticoSinError => 'Sin errores registrados.';

  @override
  String get diagnosticoSinProbar => 'Sin probar.';

  @override
  String get diagnosticoProbando => 'Probando…';

  @override
  String diagnosticoConexionOk(String ms) {
    return 'El servidor respondió en $ms ms.';
  }

  @override
  String get diagnosticoConexionResponde => 'El servidor respondió.';

  @override
  String get diagnosticoSinConfigurar => 'Sin configurar';

  @override
  String get cerrar => 'Cerrar';

  @override
  String get tituloComponentes => 'Componentes';

  @override
  String get tituloBitacora => 'Bitácora técnica';

  @override
  String get tituloHistorial => 'Historial de la máquina';

  @override
  String get tituloInforme => 'Informe técnico';

  @override
  String get tituloComponenteCompacto => 'Componente';

  @override
  String get tituloBitacoraCompacto => 'Bitácora';

  @override
  String get sinMaquinas => 'No hay máquinas registradas en tu PYME.';

  @override
  String get sinAlertas => 'No hay alertas para mostrar.';

  @override
  String get hubResumen => 'Resumen';

  @override
  String get hubAlertas => 'Alertas';

  @override
  String get hoy => 'Hoy';

  @override
  String get hubTodoEnOrden => 'Todo en orden';

  @override
  String get hubTodoEnOrdenDetalle => 'Sin alertas ni paros abiertos.';

  @override
  String get hubRiesgoExplicacion =>
      'El puntaje mide qué tan anómalo es el comportamiento reciente; no es una probabilidad de falla.';

  @override
  String get hubSinPuntaje =>
      'Aún no hay una evaluación de riesgo para esta máquina.';

  @override
  String get hubMaquinaNoEncontrada => 'Esta máquina ya no está en tu PYME.';

  @override
  String get hubVerSeccion => 'Ver todo';

  @override
  String get hubVolverAlResumen => 'Volver al resumen';

  @override
  String get hubParoAbierto => 'Paro abierto';

  @override
  String get hubIrAParos => 'Ver paros';

  @override
  String get hoyLoPrimero => 'Lo primero';

  @override
  String get hoyDespues => 'Después';

  @override
  String get hoyRevisarAlerta => 'Revisar alerta';

  @override
  String get hoyVerPlan => 'Ver plan';

  @override
  String hoyVerTodo(int total) {
    return 'Ver todo ($total)';
  }

  @override
  String hoyPorEnviar(int total) {
    return 'Paros por enviar: $total';
  }

  @override
  String get hoyRequiereDecision => 'Requiere tu decisión';

  @override
  String get hoyEnOperacion => 'En operación';

  @override
  String get hoyEnAnalisis => 'En análisis';

  @override
  String get hoyCargaParcial => 'Algunas secciones no se actualizaron.';

  @override
  String get hoyBorradoresPendientes => 'Borradores pendientes';

  @override
  String get hoyParosAbiertos => 'Paros abiertos';

  @override
  String get hoyMantenimiento => 'Mantenimiento por fecha de compra';

  @override
  String get maquinaMuda => 'Máquina muda';

  @override
  String get ultimaLectura => 'Última lectura';

  @override
  String haceMinutos(int minutos) {
    return 'hace $minutos min';
  }

  @override
  String haceHoras(int horas) {
    return 'hace $horas h';
  }

  @override
  String haceDias(int dias) {
    return 'hace $dias d';
  }

  @override
  String get sinRechazos => 'Sin rechazos hoy';

  @override
  String rechazoDelDia(int porcentaje, String motivo) {
    return '$porcentaje % rechazado · $motivo';
  }

  @override
  String get modoBasico => 'Modo Básico';

  @override
  String get modoPredictivo => 'Modo Predictivo';

  @override
  String get estadoMantenimiento => 'Mantenimiento';

  @override
  String get modoBasicoBanner =>
      'Modo Básico: Mantenimiento por fecha de compra. Conecta sensores para activar la IA predictiva.';

  @override
  String get intervaloPorDefecto => 'Intervalo por defecto';

  @override
  String get revisar => 'Revisar';

  @override
  String get verTodos => 'Ver todos';

  @override
  String yaHayParoAbierto(String maquina) {
    return 'Ya hay un paro abierto en $maquina. Ciérralo antes de registrar otro.';
  }

  @override
  String datosGuardadosHaceMinutos(int n) {
    return 'Mostrando datos de hace $n min.';
  }

  @override
  String datosGuardadosHaceHoras(int n) {
    return 'Mostrando datos de hace $n h.';
  }

  @override
  String get sesionVencidaBanner =>
      'Sesión vencida. Puedes leer, pero no guardar cambios.';

  @override
  String get reanudarSesion => 'Reanudar sesión';

  @override
  String get contrasenaIncorrecta =>
      'Contraseña incorrecta. Inténtalo de nuevo.';

  @override
  String get sinParos => 'No hay paros registrados para esta máquina.';

  @override
  String get sinComponentes => 'No hay componentes en el catálogo de tu PYME.';

  @override
  String get sinBitacora => 'Sin entradas registradas.';

  @override
  String get logs => 'Logs';

  @override
  String get buscarEnLogs => 'Buscar en logs';

  @override
  String get todosLosNiveles => 'Todos';

  @override
  String get nivelInfo => 'Info';

  @override
  String get nivelAviso => 'Aviso';

  @override
  String get nivelError => 'Error';

  @override
  String get nivelCritico => 'Crítico';

  @override
  String get sinLogs => 'No hay logs para mostrar.';

  @override
  String get detalleDelLog => 'Detalle del log';

  @override
  String get solicitud => 'Solicitud';

  @override
  String get actualizar => 'Actualizar';

  @override
  String get nivel => 'Nivel';

  @override
  String get componente => 'Componente';

  @override
  String get evento => 'Evento';

  @override
  String get mensaje => 'Mensaje';

  @override
  String get fecha => 'Fecha';

  @override
  String get aprobar => 'Aprobar';

  @override
  String get rechazar => 'Rechazar';

  @override
  String get origenSugerenciaIA => 'Sugerencia del asistente';

  @override
  String get origenNoEjecutada => 'No ejecutada';

  @override
  String get origenDatoRegistrado => 'Registrado';

  @override
  String origenRegistradoPor(String actor) {
    return 'Registrado por $actor';
  }

  @override
  String get origenDecisionHumana => 'Decisión humana';

  @override
  String origenDecididoPor(String actor) {
    return 'Decidido por $actor';
  }

  @override
  String get origenSistema => 'Generado por el sistema';

  @override
  String get propuestaEnviando => 'Enviando la decisión…';

  @override
  String get descargarInforme => 'Descargar informe';

  @override
  String get registrarParo => 'Registrar paro de línea';

  @override
  String get nuevoParo => 'Nuevo paro';

  @override
  String get maquinaDelUltimoParo =>
      'La del último paro. Cámbiala si no es esta.';

  @override
  String get cerrarParo => 'Cerrar paro';

  @override
  String get confirmarParo => 'Confirmar paro';

  @override
  String get estadoPorRevisar => 'Por revisar';

  @override
  String get crearComponente => 'Nuevo componente';

  @override
  String get desactivarComponente => 'Desactivar';

  @override
  String desactivarComponenteTitulo(String nombre) {
    return '¿Desactivar $nombre?';
  }

  @override
  String get desactivarComponenteConsecuencia =>
      'Dejará de aparecer en las propuestas. Su historial y sus paros se conservan.';

  @override
  String get escribirBitacora => 'Escribir en bitácora';

  @override
  String get guardado => 'Guardado.';

  @override
  String get notaGuardadaSinActualizar =>
      'Nota guardada. No pudimos actualizar el informe.';

  @override
  String get todasLasEntradas => 'Todas';

  @override
  String get tipoNotaTecnica => 'Nota técnica';

  @override
  String get tipoCierreParo => 'Cierre de paro';

  @override
  String get tipoCorreccionParo => 'Corrección de paro';

  @override
  String get tipoDecisionBorrador => 'Decisión de borrador';

  @override
  String get tipoAgente => 'Agente';

  @override
  String get tipoSistema => 'Sistema';

  @override
  String get autor => 'Autor';

  @override
  String get marca => 'Marca';

  @override
  String get modelo => 'Modelo';

  @override
  String get nivelRiesgo => 'Nivel de riesgo';

  @override
  String get sinEvidenciaDetalle =>
      'El Asistente de IA no encontró suficiente evidencia para explicar esta alerta.';

  @override
  String get evidenciaVacia => 'Sin evidencia citada.';

  @override
  String get causa => 'Causa';

  @override
  String get causaObligatoria => 'Escribe la causa del paro.';

  @override
  String get tipo => 'Tipo';

  @override
  String get planificado => 'Planificado';

  @override
  String get noPlanificado => 'No planificado';

  @override
  String get nombreComponente => 'Nombre del componente';

  @override
  String get fuente => 'Fuente';

  @override
  String get accion => '¿Qué hiciste?';

  @override
  String get bitacoraElegirMaquina => 'Elige una máquina para escribir.';

  @override
  String get tipoAviso => 'Aviso';

  @override
  String get sinInforme => 'Elige una máquina y descarga el informe técnico.';

  @override
  String get tituloPanel => 'Panel operativo';

  @override
  String get evidenciaCitada => 'Evidencia citada';

  @override
  String get evidenciaCitadaDetalle =>
      'Identificador citado por el Asistente de IA.';

  @override
  String evidenciaTituloParo(String referencia) {
    return 'Paro $referencia';
  }

  @override
  String evidenciaTituloManual(String referencia) {
    return 'Manual $referencia';
  }

  @override
  String get evidenciaSoloLectura => 'Dato original de solo lectura.';

  @override
  String get evidenciaManualAprobado =>
      'Manual aprobado por un Técnico · solo lectura.';

  @override
  String get horaInicio => 'Hora de inicio';

  @override
  String get sinNotificaciones => 'No tienes notificaciones.';

  @override
  String get marcarLeida => 'Marcar como leída';

  @override
  String get marcarTodas => 'Marcar todo como leído';

  @override
  String get verAlerta => 'Ver alerta';

  @override
  String get sinParosRegistrados => 'No hay paros registrados.';

  @override
  String get notificacionDeAlerta => 'Alerta';

  @override
  String get notificacionDeMantenimiento => 'Mantenimiento';

  @override
  String get notificacionDeBorrador => 'Borrador de compra';

  @override
  String get maquinaDetenida => 'Detenida';

  @override
  String get maquinaConAlerta => 'Con alerta';

  @override
  String get porQueSePropone => 'Por qué se propone';

  @override
  String get cargandoCausa => 'Cargando la causa…';

  @override
  String get causaNoDisponible => 'No pudimos cargar la causa.';

  @override
  String get notificacionLeida => 'Leída';

  @override
  String get registrarMaquina => 'Registrar máquina';

  @override
  String get nombre => 'Nombre';

  @override
  String get numeroSerie => 'Número de serie';

  @override
  String get fechaCompra => 'Fecha de compra';

  @override
  String get umbral => 'Umbral';

  @override
  String get notaTecnica => 'Nota técnica';

  @override
  String get guardarNota => 'Guardar nota';

  @override
  String maximoCaracteres(int n) {
    return 'Máximo $n caracteres';
  }

  @override
  String campoRequerido(String campo) {
    return 'Escribe $campo.';
  }

  @override
  String get fechaInvalida => 'Escribe la fecha como AAAA-MM-DD.';

  @override
  String get umbralInvalido => 'El umbral debe estar entre 0 y 1.';

  @override
  String get errorGuardar => 'No pudimos guardar. Inténtalo de nuevo.';

  @override
  String get cerrarParoTitulo => 'Cerrar paro';

  @override
  String get horaFin => 'Hora de fin';

  @override
  String get finPosteriorInicio =>
      'La hora de fin debe ser posterior a la de inicio.';

  @override
  String get cerrarParoConsecuencia =>
      'El paro quedará cerrado y la acción se registrará en la bitácora.';

  @override
  String get paroYaCerrado => 'Este paro ya está cerrado.';

  @override
  String get errorCerrarParo =>
      'No pudimos cerrar el paro. Inténtalo de nuevo.';

  @override
  String get motivoRechazo => 'Motivo del rechazo (opcional)';

  @override
  String get sinDato => 'Sin dato';

  @override
  String get riesgoSinDatoSemantica => 'Nivel de riesgo sin dato';

  @override
  String get enProceso => 'En proceso';

  @override
  String get diagnosticoPendiente => 'El diagnóstico aún no está listo.';

  @override
  String get diagnosticoAnalizando =>
      'Analizando la alerta… puede tardar hasta un minuto.';

  @override
  String get diagnosticoEtapaLeyendo => 'Leyendo datos y paros…';

  @override
  String get diagnosticoEtapaRedactando => 'Redactando la causa probable…';

  @override
  String get diagnosticoEtapaGuardando => 'Guardando el diagnóstico…';

  @override
  String get manualesParaRevisar => 'Manuales para revisar';

  @override
  String get verManual => 'Ver manual';

  @override
  String get sinManualesParaRevisar =>
      'No hay manuales pendientes de revisión.';

  @override
  String get ingestaTitulo => 'Buscar manual en la web';

  @override
  String get ingestaAyuda =>
      'Solo fuentes permitidas. Revisa el contenido antes de aprobarlo.';

  @override
  String get ingestaUrl => 'URL del manual';

  @override
  String get ingestaMarca => 'Marca';

  @override
  String get ingestaModelo => 'Modelo';

  @override
  String get ingestaBoton => 'Solicitar manual';

  @override
  String get ingestaSolicitada =>
      'La fuente quedó en cola. Revisa el resultado en esta bandeja.';

  @override
  String get ingestasParaRevisar => 'Fuentes solicitadas';

  @override
  String get verIngesta => 'Ver contenido extraído';

  @override
  String get verTareas => 'Ver tareas detectadas';

  @override
  String get consultarBorrador => 'Consultar borrador';

  @override
  String get guardarTareas => 'Guardar revisión';

  @override
  String get preguntaBorrador => 'Pregunta sobre el borrador';

  @override
  String get consultar => 'Consultar';

  @override
  String get respuestaNoAprobada =>
      'Contenido no aprobado. No se puede citar como Manual.';

  @override
  String get sinRespuestaBorrador =>
      'No encontré esa información en el borrador.';

  @override
  String get verPlan => 'Ver plan de mantenimiento';

  @override
  String get planDeMantenimiento => 'Plan de mantenimiento';

  @override
  String get fechaCompraApp => 'Fecha de compra';

  @override
  String get nivelDeRiesgo => 'Nivel de riesgo';

  @override
  String get estadoAlDia => 'Al día';

  @override
  String get estadoProximo => 'Próximo';

  @override
  String get estadoVencido => 'Vencido';

  @override
  String get estadoSinFecha => 'Sin fecha de compra';

  @override
  String get estadoSinConocimiento => 'Sin conocimiento aprobado';

  @override
  String get estadoSinHorometro => 'Sin contador de horas';

  @override
  String get fuenteCita => 'Fuente';

  @override
  String get preguntarAlAsistente => 'Preguntar al Asistente';

  @override
  String get chatTitulo => 'Conversación con el Asistente';

  @override
  String get chatTu => 'Tú';

  @override
  String get chatAsistente => 'Asistente de IA';

  @override
  String get chatEnProceso => 'En proceso';

  @override
  String get chatSinEvidencia => 'Sin evidencia suficiente';

  @override
  String get chatEnviar => 'Enviar pregunta';

  @override
  String get chatPregunta => 'Escribe tu pregunta';

  @override
  String get chatAviso =>
      'El Asistente solo explica: no aprueba, no crea Borradores ni paga.';

  @override
  String get chatCerrar => 'Cerrar conversación';

  @override
  String get chatDiagnostico => 'Diagnóstico';

  @override
  String chatEvidencias(int n) {
    return 'Evidencias: $n';
  }

  @override
  String get chatPreguntaPorQue =>
      'Pregunta por qué el Asistente llegó a este diagnóstico.';

  @override
  String get chatSinRespuesta =>
      'El Asistente tardó demasiado. Inténtalo de nuevo.';

  @override
  String get feedbackUtilidad => '¿Te sirvió el diagnóstico?';

  @override
  String get feedbackSi => 'Sí';

  @override
  String get feedbackNo => 'No';

  @override
  String get feedbackGracias => 'Gracias. Tu opinión quedó registrada.';

  @override
  String get abrirCheckout => 'Abrir checkout';

  @override
  String get tituloAdministrar => 'Administrar';

  @override
  String get editar => 'Editar';

  @override
  String get guardar => 'Guardar';

  @override
  String get estadoComponentes => 'Estado de los componentes';

  @override
  String get bitacoraPlataforma => 'Bitácora de la plataforma';

  @override
  String get altas => 'Altas';

  @override
  String get rol => 'Rol';

  @override
  String get empresa => 'Empresa';

  @override
  String get eligeEmpresa => 'Elige una empresa';

  @override
  String get eligeEmpresaParaContinuar => 'Elige una empresa para continuar.';

  @override
  String get errorCargarEmpresas =>
      'No pudimos cargar las empresas. Vuelve a abrir esta sección.';

  @override
  String get umbralEntreCeroYUno => 'Entre 0 y 1 (ej. 0.70).';

  @override
  String get nuevaPyme => 'Nueva PYME';

  @override
  String get nuevoUsuario => 'Nuevo usuario';

  @override
  String get nuevaMaquina => 'Nueva máquina';

  @override
  String get interfazTecnico => 'Interfaz técnico';

  @override
  String get volverAlPanel => 'Volver al panel';

  @override
  String get datosDeEjemplo => 'Vista de ejemplo. No son datos reales.';

  @override
  String get operativo => 'Operativo';

  @override
  String get degradado => 'Degradado';

  @override
  String get caido => 'Caído';

  @override
  String get estadoComponentesCompacto => 'Componentes';

  @override
  String get eventos => 'Eventos';

  @override
  String get comprobar => 'Comprobar';

  @override
  String get sinEventos => 'Sin eventos recientes';

  @override
  String get estadoSinDatos => 'Sin datos recientes';

  @override
  String get trazasAsistente => 'Trazas del Asistente';

  @override
  String get sinTrazas => 'Sin ejecuciones registradas';

  @override
  String get ejecuciones => 'Ejecuciones';

  @override
  String get fichaDelModelo => 'Ficha del modelo';

  @override
  String get usoPrevisto => 'Uso previsto';

  @override
  String get mantenimientoRecomendado => 'Mantenimiento recomendado';

  @override
  String get sinFichaAprobada =>
      'Aún no hay una ficha aprobada para esta máquina.';

  @override
  String get tarea => 'Tarea';

  @override
  String get cadaCuanto => 'Cada cuánto';

  @override
  String get proxima => 'Próxima';

  @override
  String get verComo => 'Cómo';

  @override
  String get conocimientoAprobado => 'Revisado por un Técnico · Fuente citada';

  @override
  String get tableroHorasParo => 'Horas de paro no planificado';

  @override
  String get tableroDisponibilidad => 'Disponibilidad';

  @override
  String get tableroMtbf => 'MTBF';

  @override
  String get tableroMttr => 'MTTR';

  @override
  String get tableroPrecision => 'Precisión de alertas';

  @override
  String get tableroSinDatos => 'Sin datos para este mes';

  @override
  String get tableroError => 'No se pudo cargar el tablero. Reintenta.';

  @override
  String mostrandoDeTotal(int mostrados, int total) {
    return 'Mostrando $mostrados de $total';
  }

  @override
  String get cargarMas => 'Cargar más';

  @override
  String get tituloBuzon => 'Buzón de recomendaciones';

  @override
  String get buzon => 'Buzón';

  @override
  String get buzonIntroduccion =>
      '¿Qué mejorarías de FabPilot? Cuéntanos qué te estorba o qué te falta.';

  @override
  String get tuRecomendacion => 'Tu recomendación';

  @override
  String get buzonAviso =>
      'La leerá el administrador de la aplicación, junto con el nombre de tu empresa y tu rol. No escribas datos personales ni de clientes.';

  @override
  String get enviar => 'Enviar';

  @override
  String get recomendacionVacia =>
      'Escribe tu recomendación antes de enviarla.';

  @override
  String get recomendacionEnviada => 'Gracias. Tu recomendación llegó.';

  @override
  String get recomendacionNoEnviada =>
      'No pudimos enviarla. Tu texto sigue aquí; inténtalo cuando tengas conexión.';

  @override
  String get buzonVacio => 'Todavía no hay recomendaciones.';

  @override
  String get errorCargar => 'No pudimos cargar más. Inténtalo de nuevo.';

  @override
  String get usuarios => 'Usuarios';

  @override
  String get sinUsuarios => 'Sin usuarios';

  @override
  String get cuentaDesactivada => 'Desactivada';

  @override
  String get desactivarCuenta => 'Desactivar cuenta';

  @override
  String get reactivarCuenta => 'Reactivar cuenta';

  @override
  String get desactivar => 'Desactivar';

  @override
  String get reactivar => 'Reactivar';

  @override
  String get desactivarCuentaConsecuencia =>
      'La persona perderá el acceso de inmediato. Podrás reactivar la cuenta después.';

  @override
  String get reactivarCuentaConsecuencia =>
      'La persona podrá volver a iniciar sesión con su contraseña.';

  @override
  String get restablecerClave => 'Restablecer contraseña';

  @override
  String get restablecer => 'Restablecer';

  @override
  String get claveTemporal => 'Contraseña temporal';

  @override
  String get restablecerClaveConsecuencia =>
      'La contraseña actual dejará de servir y se cerrarán sus sesiones. Entrégale la nueva en persona.';

  @override
  String get claveRestablecida => 'Contraseña restablecida';

  @override
  String get tituloMantenimiento => 'Mantenimiento';

  @override
  String get tituloMantenimientoCompacto => 'Revisiones';

  @override
  String proximaRevision(String fecha) {
    return 'Próxima revisión: $fecha';
  }

  @override
  String costoDelParo(String monto, String horas) {
    return 'Si se detiene, cuesta cerca de \$$monto MXN ($horas h).';
  }

  @override
  String get faltaFechaDeCompra =>
      'Anota la fecha de compra para calcular cuándo revisarla.';

  @override
  String get faltaCosto =>
      'Anota el costo por hora de paro para estimar cuánto cuesta.';

  @override
  String get faltanParos =>
      'Aún no hay paros sin planear cerrados para saber cuánto dura uno.';

  @override
  String get baseFallas => 'Según el tiempo entre sus fallas.';

  @override
  String get baseFicha => 'Según su manual aprobado.';

  @override
  String get baseIntervalo =>
      'Calculada desde la compra o la última revisión; no predice una falla.';

  @override
  String get anotarDatos => 'Anotar datos';

  @override
  String get tableroCostoParos => 'Costo de los paros sin planear';

  @override
  String tableroParosSinCosto(int n) {
    String _temp0 = intl.Intl.pluralLogic(
      n,
      locale: localeName,
      other: '$n paros son de máquinas sin costo por hora anotado.',
      one: '1 paro es de una máquina sin costo por hora anotado.',
    );
    return '$_temp0';
  }

  @override
  String get verParosDeLaMaquina => 'Ver paros de esta máquina';

  @override
  String get escribirNota => 'Escribir nota técnica';

  @override
  String get registrarRevision => 'Registrar revisión';

  @override
  String get costoPorHora => 'Costo por hora de paro (MXN)';

  @override
  String get costoPorHoraAyuda =>
      'Opcional. Lo que se pierde si esta máquina se detiene una hora.';

  @override
  String get costoInvalido => 'Escribe un número, sin signos.';

  @override
  String get licenciaDePyme => 'Licencia de una PYME';

  @override
  String get limiteDeMaquinas => 'Límite de máquinas';

  @override
  String get licenciaVence => 'Vence (opcional)';

  @override
  String get licenciaVenceAyuda => 'Vacío: no vence. Ej. 2027-12-31';

  @override
  String get limiteInvalido => 'Escribe un número entero de 0 a 10000.';

  @override
  String usoDeLicencia(int usadas, int limite) {
    return 'Usa $usadas de $limite máquinas.';
  }

  @override
  String get cambiarContrasena => 'Cambiar mi contraseña';

  @override
  String get contrasenaActual => 'Contraseña actual';

  @override
  String get contrasenaNueva => 'Contraseña nueva';

  @override
  String get contrasenaRepetida => 'Repite la contraseña nueva';

  @override
  String get cambiaLaTemporal =>
      'Tu contraseña es temporal. Cámbiala para continuar.';

  @override
  String get escribeContrasenaActual => 'Escribe tu contraseña actual.';

  @override
  String get contrasenaCorta => 'Usa 12 caracteres o más.';

  @override
  String get contrasenasNoCoinciden =>
      'Las dos contraseñas nuevas no coinciden.';

  @override
  String get contrasenaRechazada =>
      'No se aceptó. Revisa la contraseña actual; la nueva debe ser distinta, no común y no parecida a tu correo.';

  @override
  String get contrasenaCambiada => 'Contraseña cambiada.';
}

/// The translations for Spanish Castilian, as used in Mexico (`es_MX`).
class TextosEsMx extends TextosEs {
  TextosEsMx() : super('es_MX');

  @override
  String get sinBitacora => 'Sin entradas registradas.';

  @override
  String get guardado => 'Guardado.';

  @override
  String get tituloPanel => 'Panel operativo';

  @override
  String get tituloAdministrar => 'Administrar';

  @override
  String get editar => 'Editar';

  @override
  String get estadoComponentes => 'Estado de los componentes';

  @override
  String get bitacoraPlataforma => 'Bitácora de la plataforma';

  @override
  String get altas => 'Altas';

  @override
  String get nuevaPyme => 'Nueva PYME';

  @override
  String get nuevoUsuario => 'Nuevo usuario';

  @override
  String get nuevaMaquina => 'Nueva máquina';

  @override
  String get interfazTecnico => 'Interfaz técnico';

  @override
  String get volverAlPanel => 'Volver al panel';

  @override
  String get datosDeEjemplo => 'Vista de ejemplo. No son datos reales.';

  @override
  String get operativo => 'Operativo';

  @override
  String get degradado => 'Degradado';

  @override
  String get caido => 'Caído';

  @override
  String get estadoComponentesCompacto => 'Componentes';

  @override
  String get eventos => 'Eventos';

  @override
  String get comprobar => 'Comprobar';

  @override
  String get sinEventos => 'Sin eventos recientes';

  @override
  String get estadoSinDatos => 'Sin datos recientes';

  @override
  String get trazasAsistente => 'Trazas del Asistente';

  @override
  String get sinTrazas => 'Sin ejecuciones registradas';

  @override
  String get ejecuciones => 'Ejecuciones';
}
