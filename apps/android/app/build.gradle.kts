plugins {
    alias(libs.plugins.android.application)
}

// Optional machine-local output path for builds from a long or shared source path.
val foodplanAppBuildDirectory = providers.gradleProperty("foodplanAppBuildDirectory")

if (foodplanAppBuildDirectory.isPresent) {
    layout.buildDirectory.set(file(foodplanAppBuildDirectory.get()))
}

android {
    namespace = "com.kv6014.group4.foodplan"
    compileSdk {
        version = release(36)
    }

    defaultConfig {
        applicationId = "com.kv6014.group4.foodplan"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildTypes {
        release {
            optimization {
                enable = true
                packageScope = setOf("androidx.**", "kotlin.**", "kotlinx.**")
            }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
}

dependencies {
    implementation(libs.activity.ktx)
    implementation(libs.appcompat)
    implementation(libs.constraintlayout)
    implementation(libs.material)
    implementation(libs.webkit)
    implementation(libs.text.recognition)
    testImplementation(libs.junit)
    androidTestImplementation(libs.espresso.core)
    androidTestImplementation(libs.ext.junit)
}
