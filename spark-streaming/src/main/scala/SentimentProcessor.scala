import java.sql.DriverManager
import java.util.Properties

import org.apache.hadoop.hbase.client.{ColumnFamilyDescriptorBuilder, ConnectionFactory, Put, TableDescriptorBuilder}
import org.apache.hadoop.hbase.util.Bytes
import org.apache.hadoop.hbase.{HBaseConfiguration, NamespaceDescriptor, TableName}
import org.apache.spark.sql.functions._
import org.apache.spark.sql.streaming.Trigger
import org.apache.spark.sql.types._
import org.apache.spark.sql.{DataFrame, Row, SparkSession}

/**
 * Kafka (topic tweets) -> parse JSON -> clean -> lexicon score -> label -> HBase + PostgreSQL.
 * All settings come from environment variables (see docker-compose.yml / .env).
 */
object SentimentProcessor {

  private def env(k: String, d: String): String = sys.env.getOrElse(k, d)

  val KafkaBootstrap  = env("KAFKA_BOOTSTRAP", "kafka:29092")
  val KafkaTopic      = env("KAFKA_TOPIC", "tweets")
  val StartingOffsets = env("STARTING_OFFSETS", "earliest")
  val TriggerSeconds  = env("TRIGGER_SECONDS", "5").toInt
  val Sink            = env("SINK", "all").toLowerCase // all | console | postgres | hbase
  val PgUrl           = env("PG_URL", "jdbc:postgresql://postgres:5432/sentiment")
  val PgUser          = env("PG_USER", "sentiment")
  val PgPassword      = env("PG_PASSWORD", "")
  val ZkQuorum        = env("HBASE_ZK_QUORUM", "hbase")
  val CheckpointDir   = env("CHECKPOINT_DIR", "/opt/checkpoints/sentiment")

  val HBaseTable  = "sentiment:tweets"
  val HBaseFamily = Bytes.toBytes("d")

  val messageSchema: StructType = new StructType()
    .add("tweet_id", StringType)
    .add("original_label", IntegerType)
    .add("original_date", StringType)
    .add("user", StringType)
    .add("text", StringType)
    .add("produced_at", StringType)

  def main(args: Array[String]): Unit = {
    val spark = SparkSession.builder().appName("RealtimeSentimentPipeline").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    import spark.implicits._

    println(s"[config] kafka=$KafkaBootstrap topic=$KafkaTopic offsets=$StartingOffsets sink=$Sink " +
      s"trigger=${TriggerSeconds}s checkpoint=$CheckpointDir")

    if (Sink == "all" || Sink == "hbase") ensureHBaseTable()

    val cleanUdf = udf((t: String) => SentimentAnalyzer.clean(t))
    val scoreUdf = udf((t: String) => SentimentAnalyzer.compound(t))
    val labelUdf = udf((s: Double) => SentimentAnalyzer.label(s))

    // 1. Read
    val raw = spark.readStream
      .format("kafka")
      .option("kafka.bootstrap.servers", KafkaBootstrap)
      .option("subscribe", KafkaTopic)
      .option("startingOffsets", StartingOffsets)
      .option("failOnDataLoss", "false")
      .option("maxOffsetsPerTrigger", "2000")
      .load()

    // 2. Parse (keep a flag so malformed records can be counted and dropped)
    val parsed = raw
      .select($"value".cast("string").as("json"))
      .select(from_json($"json", messageSchema).as("m"))
      .select($"m.*")

    // 3-5. Clean, score, label, timestamp
    val scored = parsed
      .withColumn("malformed", $"tweet_id".isNull || $"text".isNull)
      .withColumn("clean_text", cleanUdf($"text"))
      .withColumn("sentiment_score", scoreUdf($"clean_text"))
      .withColumn("sentiment_label", labelUdf($"sentiment_score"))
      .withColumn("produced_at", to_timestamp($"produced_at"))
      .withColumn("ingested_at", current_timestamp())
      .select(
        $"tweet_id", $"user".as("user_name"), $"text".as("original_text"), $"clean_text",
        $"sentiment_score", $"sentiment_label", $"original_label".cast("short").as("original_label"),
        $"original_date", $"produced_at", $"ingested_at", $"malformed")

    // 6-8. Sink via foreachBatch with checkpointing
    val query = scored.writeStream
      .queryName("sentiment")
      .trigger(Trigger.ProcessingTime(s"$TriggerSeconds seconds"))
      .option("checkpointLocation", CheckpointDir)
      .foreachBatch { (batch: DataFrame, batchId: Long) => processBatch(batch, batchId) }
      .start()

    println("[ready] Streaming query started - waiting for data from Kafka ...")
    query.awaitTermination()
  }

  def processBatch(batch: DataFrame, batchId: Long): Unit = {
    batch.persist()
    try {
      val malformed = batch.filter(col("malformed")).count()
      val good = batch.filter(!col("malformed")).drop("malformed").dropDuplicates("tweet_id")
      val n = good.count()
      if (malformed > 0) println(s"[batch $batchId] dropped $malformed malformed records")
      if (n == 0) return

      // 7. per-batch aggregate in the log (persistent per-minute aggregate = view sentiment_agg_minute)
      val agg = good.groupBy("sentiment_label")
        .agg(count(lit(1)).as("n"), round(avg("sentiment_score"), 3).as("avg_score"))
        .collect().map(r => s"${r.getString(0)}=${r.getLong(1)}(avg ${r.get(2)})").mkString(", ")
      println(s"[batch $batchId] rows=$n | $agg")

      if (Sink == "console") {
        good.select("tweet_id", "sentiment_label", "sentiment_score", "clean_text")
          .show(10, truncate = 60)
      }
      if (Sink == "all" || Sink == "hbase") writeHBase(good)
      if (Sink == "all" || Sink == "postgres") writePostgres(good)
      println(s"[batch $batchId] written to: $Sink")
    } finally batch.unpersist()
  }

  // ---------------- PostgreSQL: staging + INSERT ... ON CONFLICT upsert ----------------
  def writePostgres(df: DataFrame): Unit = {
    Class.forName("org.postgresql.Driver")
    val conn = DriverManager.getConnection(PgUrl, PgUser, PgPassword)
    try conn.createStatement().execute("TRUNCATE processed_tweets_staging")
    finally conn.close()

    val props = new Properties()
    props.put("user", PgUser)
    props.put("password", PgPassword)
    props.put("driver", "org.postgresql.Driver")
    df.write.mode("append").jdbc(PgUrl, "processed_tweets_staging", props)

    val upsert =
      """INSERT INTO processed_tweets AS t
        |SELECT DISTINCT ON (tweet_id) tweet_id, user_name, original_text, clean_text, sentiment_score,
        |       sentiment_label, original_label, original_date, produced_at, ingested_at
        |FROM processed_tweets_staging ORDER BY tweet_id, ingested_at DESC
        |ON CONFLICT (tweet_id) DO UPDATE SET
        |  user_name = EXCLUDED.user_name, original_text = EXCLUDED.original_text,
        |  clean_text = EXCLUDED.clean_text, sentiment_score = EXCLUDED.sentiment_score,
        |  sentiment_label = EXCLUDED.sentiment_label, original_label = EXCLUDED.original_label,
        |  original_date = EXCLUDED.original_date, produced_at = EXCLUDED.produced_at,
        |  ingested_at = EXCLUDED.ingested_at""".stripMargin
    val c2 = DriverManager.getConnection(PgUrl, PgUser, PgPassword)
    try {
      c2.setAutoCommit(false)
      c2.createStatement().executeUpdate(upsert)
      c2.createStatement().execute("TRUNCATE processed_tweets_staging")
      c2.commit()
    } finally c2.close()
  }

  // ---------------- HBase: idempotent puts keyed by tweet_id ----------------
  private def hbaseConf() = {
    val conf = HBaseConfiguration.create()
    conf.set("hbase.zookeeper.quorum", ZkQuorum)
    conf.set("hbase.zookeeper.property.clientPort", "2181")
    conf.set("hbase.client.retries.number", "10")
    conf.set("zookeeper.recovery.retry", "3")
    conf
  }

  def ensureHBaseTable(): Unit = {
    val conn = ConnectionFactory.createConnection(hbaseConf())
    try {
      val admin = conn.getAdmin
      if (!admin.listNamespaceDescriptors().exists(_.getName == "sentiment"))
        admin.createNamespace(NamespaceDescriptor.create("sentiment").build())
      val tn = TableName.valueOf(HBaseTable)
      if (!admin.tableExists(tn)) {
        admin.createTable(TableDescriptorBuilder.newBuilder(tn)
          .setColumnFamily(ColumnFamilyDescriptorBuilder.of("d")).build())
        println(s"[hbase] created table $HBaseTable")
      } else println(s"[hbase] table $HBaseTable exists")
    } finally conn.close()
  }

  def writeHBase(df: DataFrame): Unit = {
    val zk = ZkQuorum
    df.foreachPartition { (rows: Iterator[Row]) =>
      if (rows.nonEmpty) {
        val conf = HBaseConfiguration.create()
        conf.set("hbase.zookeeper.quorum", zk)
        conf.set("hbase.zookeeper.property.clientPort", "2181")
        val conn = ConnectionFactory.createConnection(conf)
        val table = conn.getTable(TableName.valueOf(HBaseTable))
        try {
          val fam = Bytes.toBytes("d")
          def s(v: Any): Array[Byte] = Bytes.toBytes(if (v == null) "" else v.toString)
          val puts = new java.util.ArrayList[Put]()
          rows.foreach { r =>
            val p = new Put(Bytes.toBytes(r.getAs[String]("tweet_id")))
            p.addColumn(fam, Bytes.toBytes("text"), s(r.getAs[String]("original_text")))
            p.addColumn(fam, Bytes.toBytes("clean_text"), s(r.getAs[String]("clean_text")))
            p.addColumn(fam, Bytes.toBytes("score"), s(r.getAs[Double]("sentiment_score")))
            p.addColumn(fam, Bytes.toBytes("label"), s(r.getAs[String]("sentiment_label")))
            p.addColumn(fam, Bytes.toBytes("original_label"), s(r.getAs[Any]("original_label")))
            p.addColumn(fam, Bytes.toBytes("user"), s(r.getAs[String]("user_name")))
            p.addColumn(fam, Bytes.toBytes("produced_at"), s(r.getAs[Any]("produced_at")))
            p.addColumn(fam, Bytes.toBytes("ingested_at"), s(r.getAs[Any]("ingested_at")))
            puts.add(p)
            if (puts.size() >= 500) { table.put(puts); puts.clear() }
          }
          if (!puts.isEmpty) table.put(puts)
        } finally { table.close(); conn.close() }
      }
    }
  }
}
