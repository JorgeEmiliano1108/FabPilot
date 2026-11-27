import java.io.File
import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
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
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        // El keystore de desarrollo vive FUERA del repositorio. Si no se configura,
        // la compilación normal sigue funcionando con la firma debug.
        val propiedades = System.getenv("FABPILOT_KEY_PROPERTIES")
        if (propiedades != null) {
            val klave = Properties()
            klave.load(File(propiedades).inputStream())
            create("devRelease") {
                storeFile = file(klave["storeFile"] as String)
                storePassword = klave["storePassword"] as String
                keyAlias = klave["keyAlias"] as String
                keyPassword = klave["keyPassword"] as String
            }
        }
    }

    buildTypes {
        release {
            signingConfig = if (signingConfigs.findByName("devRelease") != null)
                signingConfigs.getByName("devRelease") else signingConfigs.getByName("debug")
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
