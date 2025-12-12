You are working as a build engineer on a legacy enterprise system that needs modernization. The codebase has a mix of old Java 8 libraries that can't be upgraded yet, alongside newer Kotlin-based services running on Java 17.

Your job is to create a working multi-module Maven project in `/app/project` that properly compiles, packages, and verifies this mixed codebase.

The project has two modules: a legacy library written in Java 8, and a modern CLI application written in Kotlin that depends on the legacy library. The modern module uses MapStruct for object mapping between layers, with plain Java POJOs for the data classes.

Here's what the project structure should look like:

```
/app/project/
├── toolchains.xml
├── pom.xml (parent, version 1.0-SNAPSHOT)
├── legacy-lib/
│   ├── pom.xml
│   └── src/main/java/com/tbench/legacy/LegacyService.java
└── modern-cli/
    ├── pom.xml
    ├── src/main/java/com/tbench/modern/
    │   ├── SourceData.java (POJO with constructor, getters, setters)
    │   ├── TargetDTO.java (POJO with getters, setters, toString returning "DTO[msg]")
    │   └── MyMapper.java (MapStruct mapper interface)
    ├── src/main/kotlin/com/tbench/modern/App.kt
    └── src/main/resources/
        ├── build.properties (filtered resource with build metadata)
        └── META-INF/native-image/com.tbench/modern-cli/
            ├── reflect-config.json
            └── resource-config.json
```

For the toolchains setup, Maven needs to use JDK 8 when compiling the legacy module and JDK 17 for the modern module. The environment has both Temurin JDK 8 and OpenJDK 17 installed. You'll need to create `/app/project/toolchains.xml` that points to both JDK installations and configure each module's `/app/project/*/pom.xml` to select the appropriate toolchain version.

The challenging part is getting MapStruct annotation processing to work alongside Kotlin. MapStruct is an annotation processor that generates code at compile time, but Kotlin has its own compilation step that runs separately from Java. You need to configure the kotlin-maven-plugin to run BEFORE the maven-compiler-plugin, and ensure the maven-compiler-plugin has the MapStruct processor configured. The Kotlin compiler needs jvmTarget=17 to generate Java 17 compatible bytecode.

For packaging, the modern-cli module should produce a shaded uber-JAR using the maven-shade-plugin. This JAR bundles all dependencies together so it can run standalone. However, you need to relocate the org.apache.commons package (you should add commons-lang3 as a dependency) to hidden.commons inside the shaded JAR. This is a common practice to avoid classpath conflicts when the JAR is used as a library in other projects. The shaded JAR should be an attached artifact with the 'shaded' classifier.

The shaded JAR needs to be executable and include specific manifest entries. Configure the manifest with:
- `Main-Class` pointing to the Kotlin main class
- `Implementation-Title` set to `modern-cli`
- `Implementation-Version` set to `1.0-SNAPSHOT`
- `Implementation-Vendor` set to `com.tbench`
- `Build-Jdk` with the JDK version used for building
- `Created-By` entry indicating the build tool

The modern-cli module must also include a `build.properties` file in its resources that gets filtered during the build. This file should contain:
- `build.version` set to the project version (should be `1.0-SNAPSHOT` after filtering, not the placeholder)
- `build.timestamp` set to the Maven build timestamp
- `build.artifact` set to the artifact ID (`modern-cli`)

Configure Maven resource filtering to replace these placeholders. The filtering should only apply to build.properties, not to JSON config files which would break their syntax.

Generate SHA-256 checksums for the shaded JAR during the build using the checksum-maven-plugin. The checksum file should be at `/app/project/modern-cli/target/modern-cli-1.0-SNAPSHOT-shaded.jar.sha256`.

You also need to generate a Software Bill of Materials in CycloneDX format. This is becoming a compliance requirement for many organizations. The SBOM should be generated during the build and output to `/app/project/modern-cli/target/bom.json`. Use the cyclonedx-maven-plugin for this.

For observability and future native compilation support, include GraalVM native-image configuration hints in the modern-cli module. Create the configuration files under META-INF/native-image/com.tbench/modern-cli/ in the resources directory. At minimum, include a reflect-config.json that registers the SourceData and TargetDTO classes for reflection, and a resource-config.json file that includes the build.properties pattern.

The build should also produce sources and javadoc JARs for the modern-cli module.

When the build completes successfully with `mvn verify --toolchains /app/project/toolchains.xml` from within `/app/project`, you should find these artifacts:

- `/app/project/legacy-lib/target/legacy-lib-1.0-SNAPSHOT.jar`
- `/app/project/modern-cli/target/modern-cli-1.0-SNAPSHOT.jar`
- `/app/project/modern-cli/target/modern-cli-1.0-SNAPSHOT-shaded.jar`
- `/app/project/modern-cli/target/modern-cli-1.0-SNAPSHOT-shaded.jar.sha256`
- `/app/project/modern-cli/target/modern-cli-1.0-SNAPSHOT-sources.jar`
- `/app/project/modern-cli/target/modern-cli-1.0-SNAPSHOT-javadoc.jar`
- `/app/project/modern-cli/target/bom.json`

The shaded JAR should print this exact output when executed:

Legacy(v8) says: Hello | Modern(v17) mapped: DTO[Legacy(v8) says: Hello]

The output shows that the legacy Java 8 module properly provides its message, and the modern Kotlin code successfully maps it through MapStruct to a DTO object.
