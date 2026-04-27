ThisBuild / scalaVersion := "3.4.2"
ThisBuild / organization := "com.harbor.fuel"
ThisBuild / version      := "0.1.0"

lazy val root = (project in file("."))
  .settings(
    name := "wildland-fuel-assessor",
    Compile / scalaSource := baseDirectory.value / "src" / "main" / "scala",
    libraryDependencies ++= Seq(
      "io.jhdf"            % "jhdf"           % "0.9.1",
      "com.lihaoyi"       %% "upickle"        % "3.3.1",
      "com.lihaoyi"       %% "os-lib"         % "0.10.3"
    ),
    fork := true,
    Compile / run / javaOptions ++= Seq(
      "-Xmx2g",
      "--add-opens", "java.base/java.nio=ALL-UNNAMED"
    )
  )
