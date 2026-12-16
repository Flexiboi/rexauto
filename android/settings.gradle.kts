pluginManagement {
    repositories {
        // Google-hosted mirror of Maven Central avoids transient 429 responses
        // from repo.maven.apache.org on hosted CI runners.
        maven("https://maven-central.storage-download.googleapis.com/maven2/")
        // Region mirror for local builds only (enable with -PaliyunMirror=1).
        if (providers.gradleProperty("aliyunMirror").isPresent) {
            maven("https://maven.aliyun.com/repository/google")
            maven("https://maven.aliyun.com/repository/public")
        }
        google {
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
                includeGroupByRegex("androidx.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        // Keep this before Maven Central: Gradle stops on Central's HTTP 429
        // rather than reliably trying the next repository for the same module.
        maven("https://maven-central.storage-download.googleapis.com/maven2/")
        if (providers.gradleProperty("aliyunMirror").isPresent) {
            maven("https://maven.aliyun.com/repository/google")
            maven("https://maven.aliyun.com/repository/public")
        }
        google()
        mavenCentral()
    }
}

rootProject.name = "rexauto-android"
include(":app")
