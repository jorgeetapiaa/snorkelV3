#!/bin/bash

set -e

mkdir -p /app/project
cd /app/project

J8=$(update-java-alternatives -l | grep temurin-8 | awk '{print $3}' | head -n1)
J17=$(update-java-alternatives -l | grep java-1.17.0 | awk '{print $3}' | head -n1)

cat <<XML > toolchains.xml
<?xml version="1.0" encoding="UTF8"?>
<toolchains>
  <toolchain>
    <type>jdk</type>
    <provides><version>1.8</version></provides>
    <configuration><jdkHome>${J8}</jdkHome></configuration>
  </toolchain>
  <toolchain>
    <type>jdk</type>
    <provides><version>17</version></provides>
    <configuration><jdkHome>${J17}</jdkHome></configuration>
  </toolchain>
</toolchains>
XML

cat <<XML > pom.xml
<project xmlns="http://maven.apache.org/POM/4.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.tbench</groupId>
  <artifactId>polyglot-parent</artifactId>
  <version>1.0-SNAPSHOT</version>
  <packaging>pom</packaging>
  <modules>
    <module>legacy-lib</module>
    <module>modern-cli</module>
  </modules>
  <properties>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    <kotlin.version>1.9.22</kotlin.version>
    <lombok.version>1.18.30</lombok.version>
    <mapstruct.version>1.5.5.Final</mapstruct.version>
  </properties>
</project>
XML

mkdir -p legacy-lib/src/main/java/com/tbench/legacy
cat <<XML > legacy-lib/pom.xml
<project xmlns="http://maven.apache.org/POM/4.0.0" xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>com.tbench</groupId>
    <artifactId>polyglot-parent</artifactId>
    <version>1.0-SNAPSHOT</version>
  </parent>
  <artifactId>legacy-lib</artifactId>
  <build>
    <plugins>
      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-compiler-plugin</artifactId>
        <version>3.11.0</version>
        <configuration>
          <source>1.8</source>
          <target>1.8</target>
        </configuration>
      </plugin>
      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-toolchains-plugin</artifactId>
        <version>3.1.0</version>
        <executions>
          <execution>
            <goals><goal>toolchain</goal></goals>
          </execution>
        </executions>
        <configuration>
          <toolchains>
            <jdk><version>1.8</version></jdk>
          </toolchains>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
XML

cat <<JAVA > legacy-lib/src/main/java/com/tbench/legacy/LegacyService.java
package com.tbench.legacy;
public class LegacyService {
    public String getMessage() {
        return "Legacy(v8) says: Hello";
    }
}
JAVA

mkdir -p modern-cli/src/main/java/com/tbench/modern
mkdir -p modern-cli/src/main/kotlin/com/tbench/modern
mkdir -p modern-cli/src/main/resources/META-INF/native-image/com.tbench/modern-cli

cat <<XML > modern-cli/pom.xml
<project xmlns="http://maven.apache.org/POM/4.0.0" xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>com.tbench</groupId>
    <artifactId>polyglot-parent</artifactId>
    <version>1.0-SNAPSHOT</version>
  </parent>
  <artifactId>modern-cli</artifactId>

  <dependencies>
    <dependency>
      <groupId>com.tbench</groupId>
      <artifactId>legacy-lib</artifactId>
      <version>1.0-SNAPSHOT</version>
    </dependency>
    <dependency>
      <groupId>org.jetbrains.kotlin</groupId>
      <artifactId>kotlin-stdlib</artifactId>
      <version>\${kotlin.version}</version>
    </dependency>

    <dependency>
      <groupId>org.mapstruct</groupId>
      <artifactId>mapstruct</artifactId>
      <version>\${mapstruct.version}</version>
    </dependency>
    <dependency>
        <groupId>org.apache.commons</groupId>
        <artifactId>commons-lang3</artifactId>
        <version>3.14.0</version>
    </dependency>
  </dependencies>

  <build>
    <resources>
      <resource>
        <directory>src/main/resources</directory>
        <filtering>true</filtering>
        <includes>
          <include>build.properties</include>
        </includes>
      </resource>
      <resource>
        <directory>src/main/resources</directory>
        <filtering>false</filtering>
        <excludes>
          <exclude>build.properties</exclude>
        </excludes>
      </resource>
    </resources>
    <plugins>
      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-toolchains-plugin</artifactId>
        <version>3.1.0</version>
        <executions>
          <execution>
            <goals><goal>toolchain</goal></goals>
          </execution>
        </executions>
        <configuration>
          <toolchains>
            <jdk><version>17</version></jdk>
          </toolchains>
        </configuration>
      </plugin>

      <plugin>
        <groupId>org.jetbrains.kotlin</groupId>
        <artifactId>kotlin-maven-plugin</artifactId>
        <version>\${kotlin.version}</version>
        <configuration>
          <jvmTarget>17</jvmTarget>
        </configuration>
        <executions>
          <execution>
            <id>compile</id>
            <phase>process-sources</phase>
            <goals><goal>compile</goal></goals>
            <configuration>
              <sourceDirs>
                <sourceDir>\${project.basedir}/src/main/kotlin</sourceDir>
                <sourceDir>\${project.basedir}/src/main/java</sourceDir>
              </sourceDirs>
            </configuration>
          </execution>
          <execution>
            <id>test-compile</id>
            <goals><goal>test-compile</goal></goals>
          </execution>
        </executions>
      </plugin>

      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-compiler-plugin</artifactId>
        <version>3.11.0</version>
        <configuration>
          <source>17</source>
          <target>17</target>
          <annotationProcessorPaths>
            <path>
              <groupId>org.mapstruct</groupId>
              <artifactId>mapstruct-processor</artifactId>
              <version>\${mapstruct.version}</version>
            </path>
          </annotationProcessorPaths>
        </configuration>
        <executions>
          <execution>
            <id>default-compile</id>
            <phase>none</phase>
          </execution>
          <execution>
            <id>java-compile</id>
            <phase>compile</phase>
            <goals><goal>compile</goal></goals>
          </execution>
        </executions>
      </plugin>

      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-resources-plugin</artifactId>
        <version>3.3.1</version>
        <configuration>
          <encoding>UTF-8</encoding>
        </configuration>
      </plugin>

      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-jar-plugin</artifactId>
        <version>3.3.0</version>
        <configuration>
          <archive>
            <manifest>
              <addDefaultImplementationEntries>true</addDefaultImplementationEntries>
            </manifest>
            <manifestEntries>
              <Build-Jdk>\${java.version}</Build-Jdk>
              <Build-Timestamp>\${maven.build.timestamp}</Build-Timestamp>
            </manifestEntries>
          </archive>
        </configuration>
      </plugin>

      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-shade-plugin</artifactId>
        <version>3.5.1</version>
        <executions>
          <execution>
            <phase>package</phase>
            <goals><goal>shade</goal></goals>
            <configuration>
              <shadedArtifactAttached>true</shadedArtifactAttached>
              <transformers>
                <transformer implementation="org.apache.maven.plugins.shade.resource.ManifestResourceTransformer">
                  <mainClass>com.tbench.modern.AppKt</mainClass>
                  <manifestEntries>
                    <Implementation-Title>modern-cli</Implementation-Title>
                    <Implementation-Version>\${project.version}</Implementation-Version>
                    <Implementation-Vendor>com.tbench</Implementation-Vendor>
                    <Build-Jdk>\${java.version}</Build-Jdk>
                    <Created-By>Maven Shade Plugin</Created-By>
                  </manifestEntries>
                </transformer>
              </transformers>
              <relocations>
                <relocation>
                  <pattern>org.apache.commons</pattern>
                  <shadedPattern>hidden.commons</shadedPattern>
                </relocation>
              </relocations>
            </configuration>
          </execution>
        </executions>
      </plugin>

      <plugin>
        <groupId>net.nicoulaj.maven.plugins</groupId>
        <artifactId>checksum-maven-plugin</artifactId>
        <version>1.11</version>
        <executions>
          <execution>
            <id>generate-checksums</id>
            <phase>package</phase>
            <goals><goal>artifacts</goal></goals>
            <configuration>
              <algorithms>
                <algorithm>SHA-256</algorithm>
              </algorithms>
              <attachChecksums>true</attachChecksums>
              <csvSummary>false</csvSummary>
            </configuration>
          </execution>
        </executions>
      </plugin>

      <plugin>
        <groupId>org.cyclonedx</groupId>
        <artifactId>cyclonedx-maven-plugin</artifactId>
        <version>2.7.11</version>
        <executions>
          <execution>
            <phase>package</phase>
            <goals><goal>makeAggregateBom</goal></goals>
          </execution>
        </executions>
        <configuration>
          <projectType>application</projectType>
          <schemaVersion>1.4</schemaVersion>
          <outputFormat>json</outputFormat>
          <outputName>bom</outputName>
        </configuration>
      </plugin>
      
      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-source-plugin</artifactId>
        <version>3.3.0</version>
        <executions><execution><goals><goal>jar</goal></goals></execution></executions>
      </plugin>
      <plugin>
        <groupId>org.apache.maven.plugins</groupId>
        <artifactId>maven-javadoc-plugin</artifactId>
        <version>3.6.3</version>
        <executions><execution><goals><goal>jar</goal></goals></execution></executions>
      </plugin>
    </plugins>
  </build>
</project>
XML

cat <<JAVA > modern-cli/src/main/java/com/tbench/modern/SourceData.java
package com.tbench.modern;

public class SourceData {
    private String message;

    public SourceData() {}

    public SourceData(String message) {
        this.message = message;
    }

    public String getMessage() {
        return message;
    }

    public void setMessage(String message) {
        this.message = message;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        SourceData that = (SourceData) o;
        return message != null ? message.equals(that.message) : that.message == null;
    }

    @Override
    public int hashCode() {
        return message != null ? message.hashCode() : 0;
    }

    @Override
    public String toString() {
        return "SourceData(message=" + message + ")";
    }
}
JAVA

cat <<JAVA > modern-cli/src/main/java/com/tbench/modern/TargetDTO.java
package com.tbench.modern;

public class TargetDTO {
    private String msg;

    public TargetDTO() {}

    public String getMsg() {
        return msg;
    }

    public void setMsg(String msg) {
        this.msg = msg;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        TargetDTO targetDTO = (TargetDTO) o;
        return msg != null ? msg.equals(targetDTO.msg) : targetDTO.msg == null;
    }

    @Override
    public int hashCode() {
        return msg != null ? msg.hashCode() : 0;
    }

    @Override
    public String toString() {
        return "DTO[" + msg + "]";
    }
}
JAVA

cat <<JAVA > modern-cli/src/main/java/com/tbench/modern/MyMapper.java
package com.tbench.modern;
import org.mapstruct.Mapper;
import org.mapstruct.Mapping;
import org.mapstruct.factory.Mappers;

@Mapper
public interface MyMapper {
    MyMapper INSTANCE = Mappers.getMapper(MyMapper.class);

    @Mapping(source = "message", target = "msg")
    TargetDTO toDto(SourceData source);
}
JAVA

cat <<KOTLIN > modern-cli/src/main/kotlin/com/tbench/modern/App.kt
package com.tbench.modern
import com.tbench.legacy.LegacyService
import org.apache.commons.lang3.StringUtils

fun main() {
    val legacy = LegacyService()
    val rawMsg = legacy.message
    
    val source = SourceData(rawMsg)
    val dto = MyMapper.INSTANCE.toDto(source)
    
    val upper = StringUtils.upperCase("dto")
    
    println("\${rawMsg} | Modern(v17) mapped: \${upper}[\${dto.msg}]")
}
KOTLIN

cat <<JSON > modern-cli/src/main/resources/META-INF/native-image/com.tbench/modern-cli/reflect-config.json
[
  {
    "name": "com.tbench.modern.SourceData",
    "allDeclaredConstructors": true,
    "allPublicConstructors": true,
    "allDeclaredMethods": true,
    "allPublicMethods": true,
    "allDeclaredFields": true,
    "allPublicFields": true
  },
  {
    "name": "com.tbench.modern.TargetDTO",
    "allDeclaredConstructors": true,
    "allPublicConstructors": true,
    "allDeclaredMethods": true,
    "allPublicMethods": true,
    "allDeclaredFields": true,
    "allPublicFields": true
  }
]
JSON

cat <<PROPS > modern-cli/src/main/resources/build.properties
build.version=\${project.version}
build.timestamp=\${maven.build.timestamp}
build.artifact=\${project.artifactId}
PROPS

cat <<JSON > modern-cli/src/main/resources/META-INF/native-image/com.tbench/modern-cli/resource-config.json
{
  "resources": {
    "includes": [
      {"pattern": "build\\\\.properties"}
    ]
  },
  "bundles": []
}
JSON

mvn clean install --toolchains toolchains.xml
