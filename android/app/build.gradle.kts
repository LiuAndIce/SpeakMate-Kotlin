plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val releaseStore = System.getenv("SPEAKMATE_KEYSTORE")
val releaseStorePassword = System.getenv("SPEAKMATE_STORE_PASSWORD")
val releaseKeyAlias = System.getenv("SPEAKMATE_KEY_ALIAS")
val releaseKeyPassword = System.getenv("SPEAKMATE_KEY_PASSWORD")

android {
    namespace = "edu.course.speakmate"
    compileSdk = 34
    defaultConfig {
        applicationId = "edu.course.speakmate"
        minSdk = 26
        targetSdk = 34
        versionCode = 2
        versionName = "1.1.0"
        testInstrumentationRunner = "android.test.InstrumentationTestRunner"
    }
    signingConfigs {
        if (listOf(releaseStore, releaseStorePassword, releaseKeyAlias, releaseKeyPassword).all { !it.isNullOrBlank() }) {
            create("privateRelease") {
                storeFile = file(requireNotNull(releaseStore))
                storePassword = releaseStorePassword
                keyAlias = releaseKeyAlias
                keyPassword = releaseKeyPassword
            }
        }
    }
    buildTypes {
        getByName("release") {
            if (signingConfigs.names.contains("privateRelease")) signingConfig = signingConfigs.getByName("privateRelease")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies { testImplementation("junit:junit:4.13.2") }
