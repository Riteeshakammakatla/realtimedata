ThisBuild / scalaVersion := "2.12.18"
ThisBuild / version      := "1.0.0"

name := "sentiment-pipeline"

val sparkVersion = "3.5.2"

libraryDependencies ++= Seq(
  "org.apache.spark" %% "spark-sql"            % sparkVersion % "provided",
  "org.apache.spark" %% "spark-sql-kafka-0-10" % sparkVersion,
  "org.postgresql"    % "postgresql"           % "42.7.4",
  "org.apache.hbase"  % "hbase-shaded-client"  % "2.5.10",
  "org.scalatest"    %% "scalatest"            % "3.2.19" % Test
)

assembly / assemblyJarName := "sentiment-pipeline.jar"
assembly / test := {}

assembly / assemblyMergeStrategy := {
  case PathList("META-INF", "services", _ @ _*)              => MergeStrategy.concat
  case PathList("META-INF", xs @ _*) if xs.lastOption.exists(_.toLowerCase.endsWith(".sf")) => MergeStrategy.discard
  case PathList("META-INF", xs @ _*) if xs.lastOption.exists(_.toLowerCase.endsWith(".dsa")) => MergeStrategy.discard
  case PathList("META-INF", xs @ _*) if xs.lastOption.exists(_.toLowerCase.endsWith(".rsa")) => MergeStrategy.discard
  case PathList("META-INF", "MANIFEST.MF")                    => MergeStrategy.discard
  case x if x.endsWith("module-info.class")                   => MergeStrategy.discard
  case "reference.conf"                                       => MergeStrategy.concat
  case _                                                      => MergeStrategy.first
}

// Spark 3.5 on JDK 17 for local tests
Test / fork := true
Test / javaOptions ++= Seq("--add-opens=java.base/sun.nio.ch=ALL-UNNAMED")
