# Real-Time Twitter Sentiment Pipeline

An end-to-end streaming analytics pipeline. It replays 10,000 tweets into **Kafka**, scores each one's sentiment with a **Scala Spark Structured Streaming** job, writes every record to **HBase** (NoSQL) and **PostgreSQL** (SQL), and shows the results in **Power BI**.

> **How to run and demo it:** see [HOW_TO_RUN.md](HOW_TO_RUN.md).

## Architecture

```
 data/tweets.csv (Sentiment140 sample, 10,000 rows)
        |
        v
 Python producer (confluent-kafka)            Windows host
        |  JSON per tweet, key = tweet_id  -> localhost:9092
        v
 Apache Kafka 3.9 (KRaft, topic "tweets", 3 partitions)      Docker
        |  kafka:29092 (inside Docker network "sentiment-net")
        v
 Spark 3.5.2 Structured Streaming, Scala 2.12               Docker (spark-submit + fat jar)
   parse JSON -> clean text -> lexicon score -> label -> ingested_at
        |                                   |
        v                                   v
 HBase 2.1  sentiment:tweets (cf "d")     PostgreSQL 16  processed_tweets + views     Docker
                                            |
                                            v
                                   Power BI Desktop (DirectQuery, auto page refresh)   Windows host
```

| Folder / file | What it is |
|---|---|
| `download_dataset.py` | Downloads Sentiment140 (Hugging Face, falling back to the Stanford ZIP, then a manual CSV), samples 5,000 per class (seed 42), and writes `data/tweets.csv` |
| `producer/producer.py` | Replays the CSV into Kafka (`--rate`, `--limit`) |
| `spark-streaming/` | sbt project: `SentimentProcessor.scala` (stream job), `SentimentAnalyzer.scala` (cleaning + lexicon scoring), unit tests, `lexicon.txt` |
| `docker-compose.yml` | Kafka (KRaft, two listeners), kafka-init (creates the topic), PostgreSQL, HBase, Spark |
| `hbase/init.hbase` | Creates namespace `sentiment` and table `sentiment:tweets` |
| `postgres/init.sql` | Table `processed_tweets`, staging table, views `sentiment_agg_minute`, `sentiment_summary`, `latest_tweets`, `label_comparison` |
| `scripts/` | `start.ps1`, `stop.ps1`, `validate.ps1`, `build-jar.ps1` |
| `tests/validate.sql` | Count, label split, duplicate and trend checks |
| `dashboard/` | Power BI connection file (`.pbids`), DAX measures, theme, step-by-step guide |
| `AGENTS.md` | Decisions and phase checklist with verification evidence |

## Design decisions
- **Simulated live stream**: there's no free X/Twitter API, so a historical dataset is replayed.
- **Spark runs in Docker** (`apache/spark:3.5.2`), so Windows doesn't need winutils or HADOOP_HOME. The fat jar is built with sbt-assembly (Spark is `provided`; the Kafka connector, PostgreSQL JDBC driver and HBase shaded client are bundled).
- **Kafka has two listeners**: `localhost:9092` for the host producer and `kafka:29092` for containers.
- **Sentiment** is a Scala-native, VADER-style lexicon classifier:
  - It handles negation ("not good"), intensifiers ("very"), dampeners, "but" and "!".
  - `compound = s / sqrt(s² + 15)`. The label is positive if ≥ 0.05, negative if ≤ -0.05, otherwise neutral.
- **Idempotent writes**:
  - PostgreSQL: each micro-batch goes to a staging table, then `INSERT ... ON CONFLICT (tweet_id) DO UPDATE`.
  - HBase: puts are keyed by `tweet_id`.
  - Spark checkpoints are kept in `checkpoints/`. Restarts and replays don't create duplicates (verified: 10,020 messages produced → 10,000 rows, 0 duplicates).
- **Timestamps**: `ingested_at` drives the trend chart. The original 2009 date is kept in `original_date`.

## Lexicon licence
`spark-streaming/src/main/resources/lexicon.txt` is the **VADER sentiment lexicon** by C.J. Hutto & E. Gilbert
(https://github.com/cjhutto/vaderSentiment), released under the **MIT License**.

## Limitations (stated honestly)
- The stream is **simulated** by replaying a 2009 dataset. It isn't live X/Twitter data.
- Kafka, HBase, PostgreSQL and Spark each run as a **single node** in Docker. This isn't highly available or production-hardened.
- Sentiment is a **lexicon baseline**, not a trained model:
  - It is English-only and weak with sarcasm and slang.
  - The **neutral class is inferred** from the score.
- Sentiment140 labels are **two-class** and were generated automatically from emoticons. The `label_comparison` view is for reference only; it is **not** an accuracy measure.
- Power BI DirectQuery + automatic page refresh **refreshes every N seconds**. It isn't true streaming.
- Power BI reads PostgreSQL only. HBase isn't connected to the dashboard.
- The HBase image (`harisekhon/hbase:2.1`) is a community image, not an official one.

## Version deviations from the build guide (on this machine)
| Guide | Used | Why |
|---|---|---|
| Python 3.11 | Python 3.13 venv | 3.11 isn't installed. All packages work on 3.13 |
| Host JDK 17 | Portable Temurin JDK 17 in `tools/` (only for building the jar) | The host has JDK 25, which sbt and Scala 2.12 don't support well. Spark itself runs in Docker on its own JDK |
| Hugging Face first | Stanford ZIP used | The Hugging Face parquet API returned 404. The script falls back automatically |
| Antigravity | Claude Code | Built with a different agent |
