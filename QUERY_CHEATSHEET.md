# Query Cheat Sheet (for the viva / demo)

The pipeline must be running first: `.\scripts\start.ps1`
Run everything from PowerShell in `C:\code\realtimetwitteranalysis`.

---

## 1. PostgreSQL (SQL database)

### Open the SQL prompt
```powershell
docker compose exec postgres psql -U sentiment -d sentiment
```
The prompt changes to `sentiment=#`. Type a query **ending with `;`** and press Enter.

| psql command | What it does |
|---|---|
| `\dt` | list tables |
| `\dv` | list views |
| `\d processed_tweets` | show the columns of the table |
| `\q` | quit back to PowerShell |
| `q` | if a long result shows `--More--` or `(END)`, press q to get the prompt back |

### Basic queries
```sql
-- total tweets (expect 10000)
SELECT COUNT(*) FROM processed_tweets;

-- count per sentiment (positive 4680 / negative 2663 / neutral 2657)
SELECT sentiment_label, COUNT(*) FROM processed_tweets GROUP BY sentiment_label;

-- average score (0.139)
SELECT ROUND(AVG(sentiment_score)::numeric, 3) FROM processed_tweets;

-- see 5 rows
SELECT tweet_id, sentiment_label, sentiment_score, original_text FROM processed_tweets LIMIT 5;
```

### Searching
```sql
-- one tweet by id
SELECT * FROM processed_tweets WHERE tweet_id = '1693237412';

-- tweets containing a word
SELECT sentiment_label, ROUND(sentiment_score::numeric,3) AS score, LEFT(original_text,60) AS text
FROM processed_tweets WHERE original_text ILIKE '%love%' LIMIT 10;

-- only negative tweets
SELECT LEFT(original_text,70) FROM processed_tweets WHERE sentiment_label = 'negative' LIMIT 10;

-- most positive tweets
SELECT ROUND(sentiment_score::numeric,3) AS score, LEFT(original_text,60) AS text
FROM processed_tweets ORDER BY sentiment_score DESC LIMIT 5;

-- most negative tweets
SELECT ROUND(sentiment_score::numeric,3) AS score, LEFT(original_text,60) AS text
FROM processed_tweets ORDER BY sentiment_score ASC LIMIT 5;

-- tweets of one user
SELECT user_name, sentiment_label, LEFT(original_text,60) FROM processed_tweets WHERE user_name = 'brampitoyo';
```

### Aggregates and the views
```sql
-- summary per label with percentage
SELECT * FROM sentiment_summary;

-- tweets per minute (data behind the trend chart)
SELECT * FROM sentiment_agg_minute ORDER BY window_start, sentiment_label;

-- latest processed tweets
SELECT * FROM latest_tweets LIMIT 10;

-- original dataset label vs our label (agreement, not accuracy)
SELECT * FROM label_comparison ORDER BY 1, 2;
```

### Proof queries (correctness)
```sql
-- duplicates (expect 0)
SELECT COUNT(*) - COUNT(DISTINCT tweet_id) AS duplicates FROM processed_tweets;

-- neutral range check: min and max score per label
SELECT sentiment_label, MIN(sentiment_score), MAX(sentiment_score) FROM processed_tweets GROUP BY 1;

-- latency: seconds from producer to Spark (avg ≈ 2.7 s at 100 msg/s)
SELECT ROUND(AVG(EXTRACT(EPOCH FROM ingested_at - produced_at))::numeric, 2) AS avg_latency_s
FROM processed_tweets;

-- agreement % on non-neutral predictions (71.7)
SELECT ROUND(100.0 * SUM(CASE WHEN (original_label=4 AND sentiment_label='positive')
                               OR (original_label=0 AND sentiment_label='negative') THEN 1 ELSE 0 END)
       / COUNT(*), 1) AS agreement_pct
FROM processed_tweets WHERE sentiment_label <> 'neutral';
```

### Run one query without opening the prompt
```powershell
docker compose exec postgres psql -U sentiment -d sentiment -c "SELECT * FROM sentiment_summary;"
```

---

## 2. HBase (NoSQL database)

### Open the HBase shell
```powershell
docker compose exec hbase /hbase/bin/hbase shell
```
Wait for the `hbase:001:0>` prompt (about 5–10 s). Type `exit` to quit.

| Command | What it does |
|---|---|
| `list` | list tables (shows `sentiment:tweets`) |
| `describe 'sentiment:tweets'` | table structure (column family `d`) |
| `count 'sentiment:tweets'` | number of rows (expect 10000) |
| `scan 'sentiment:tweets', {LIMIT => 3}` | first 3 rows |
| `get 'sentiment:tweets', '1693237412'` | one tweet by its row key |
| `get 'sentiment:tweets', '1693237412', 'd:label'` | only the label of that tweet |
| `scan 'sentiment:tweets', {COLUMNS => ['d:label','d:score'], LIMIT => 5}` | only some columns |
| `status` | HBase server status |

HBase has no SQL: you look rows up **by key** (`get`) or read in key order (`scan`). That's why the dashboard uses PostgreSQL.

---

## 3. Kafka

```powershell
# show the topic and its 3 partitions
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:29092 --describe --topic tweets

# read 3 raw messages from Kafka
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server kafka:29092 --topic tweets --from-beginning --max-messages 3

# number of messages in each partition
docker compose exec kafka /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server kafka:29092 --topic tweets
```

---

## 4. If the professor gives you a NEW tweet to test

Send your own tweet through the whole pipeline:
```powershell
.\venv\Scripts\Activate.ps1
python -c "from confluent_kafka import Producer; import json,datetime; p=Producer({'bootstrap.servers':'localhost:9092'}); m={'tweet_id':'demo1','original_label':4,'original_date':'demo','user':'professor','text':'I am not happy with this phone','produced_at':datetime.datetime.utcnow().isoformat()+'Z'}; p.produce('tweets',key='demo1',value=json.dumps(m)); p.flush(); print('sent')"
```
Wait ~5 seconds, then:
```powershell
docker compose exec postgres psql -U sentiment -d sentiment -c "SELECT tweet_id, sentiment_label, sentiment_score, clean_text FROM processed_tweets WHERE tweet_id='demo1';"
```
Change the `text` and use a new `tweet_id` (demo2, demo3, …) for each new test. Using the **same** id again updates the row instead of adding one, which demonstrates the upsert.

Tested: "I am not happy with this phone" came out **negative (−0.46)**, because negation flips "happy".

Each test tweet adds a row, so totals become 10,001, 10,002, … To remove a test tweet afterwards:
```powershell
docker compose exec postgres psql -U sentiment -d sentiment -c "DELETE FROM processed_tweets WHERE tweet_id='demo1';"
docker compose exec hbase bash -c "echo \"deleteall 'sentiment:tweets', 'demo1'\" | /hbase/bin/hbase shell -n"
```
