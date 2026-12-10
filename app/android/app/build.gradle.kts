import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

// Firma de release (F-02, RNF-09): `key.properties` y el almacén de claves NO se versionan.
// Sin ellos la compilación de release falla con un mensaje accionable; nunca se usa la clave de depuración.
val archivoDeClaves = rootProject.file("key.properties")
val clavesDeFirma = Properties().apply {
    if (archivoDeClaves.exists()) archivoDeClaves.inputStream().use { load(it) }
}
val clavesRequeridas = listOf("storeFile", "storePassword", "keyAlias", "keyPassword")
val almacenDeClaves = clavesDeFirma.getProperty("storeFile")?.takeIf { it.isNotBlank() }?.let { rootProject.file(it) }
val firmaCompleta =
    archivoDeClaves.exists() &&
        clavesRequeridas.all { !clavesDeFirma.getProperty(it).isNullOrBlank() } &&
        almacenDeClaves?.exists() == true

fun exigirFirmaDeRelease() {
    if (!archivoDeClaves.exists()) {
        throw GradleException(
            "Falta ${archivoDeClaves.path}. Copia app/android/key.properties.example y complétalo (RNF-09); " +
                "el APK release no se firma con la clave de depuración.",
        )
    }
    val faltan = clavesRequeridas.filter { clavesDeFirma.getProperty(it).isNullOrBlank() }
    if (faltan.isNotEmpty()) throw GradleException("key.properties incompleto: faltan ${faltan.joinToString(", ")} (RNF-09).")
    if (almacenDeClaves?.exists() != true) {
        throw GradleException("El almacén de claves ${almacenDeClaves?.path} no existe; revisa storeFile en key.properties (RNF-09).")
    }
}

// Solo se exige la firma cuando la compilación pedida es release: depuración y pruebas siguen funcionando.
if (gradle.startParameter.taskNames.any { it.contains("release", ignoreCase = true) } && !firmaCompleta) {
    exigirFirmaDeRelease()
}
gradle.taskGraph.whenReady {
    if (allTasks.any { it.name.contains("release", ignoreCase = true) } && !firmaCompleta) exigirFirmaDeRelease()
}

android {
    namespace = "mx.fabpilot.mantenimiento_predictivo"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "mx.fabpilot.mantenimiento_predictivo"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        // Explícitos a propósito (auditoría 2026-12-09): el default de Flutter puede cambiar
        // con una actualización del SDK y con él el mínimo soportado, sin que nadie lo decida.
        // Android 7.0 (API 24) es el mínimo real del toolchain; 21-23 no se soportan.
        minSdk = 24
        targetSdk = 36
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        if (firmaCompleta) {
            create("release") {
                storeFile = almacenDeClaves
                storePassword = clavesDeFirma.getProperty("storePassword")
                keyAlias = clavesDeFirma.getProperty("keyAlias")
                keyPassword = clavesDeFirma.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            // La firma se configura solo si `key.properties` y el almacén existen; si no, la compilación
            // de release ya falló arriba. No se hereda la clave de depuración (F-02).
            if (firmaCompleta) signingConfig = signingConfigs.getByName("release")
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}
