-- Runs once, the first time the postgres container starts with an empty volume.

CREATE TABLE IF NOT EXISTS processed_tweets (
    tweet_id        TEXT PRIMARY KEY,
    user_name       TEXT,
    original_text   TEXT,
    clean_text      TEXT,
    sentiment_score DOUBLE PRECISION,
    sentiment_label TEXT CHECK (sentiment_label IN ('positive','negative','neutral')),
    original_label  SMALLINT,
    original_date   TEXT,
    produced_at     TIMESTAMPTZ,
    ingested_at     TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_pt_ingested ON processed_tweets (ingested_at);
CREATE INDEX IF NOT EXISTS idx_pt_label    ON processed_tweets (sentiment_label);

-- Staging table: Spark appends each micro-batch here, then upserts into processed_tweets.
CREATE TABLE IF NOT EXISTS processed_tweets_staging (LIKE processed_tweets INCLUDING DEFAULTS);
ALTER TABLE processed_tweets_staging DROP CONSTRAINT IF EXISTS processed_tweets_staging_pkey;

-- Per-minute aggregate as a view (no double counting on restart).
CREATE OR REPLACE VIEW sentiment_agg_minute AS
SELECT date_trunc('minute', ingested_at) AS window_start,
       sentiment_label,
       COUNT(*)                          AS tweet_count,
       AVG(sentiment_score)              AS avg_score
FROM processed_tweets
GROUP BY 1, 2;

-- Extra helper views for Power BI
CREATE OR REPLACE VIEW sentiment_summary AS
SELECT sentiment_label,
       COUNT(*)             AS tweet_count,
       AVG(sentiment_score) AS avg_score,
       ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct
FROM processed_tweets
GROUP BY sentiment_label;

CREATE OR REPLACE VIEW latest_tweets AS
SELECT tweet_id, user_name, original_text, sentiment_label, sentiment_score, ingested_at
FROM processed_tweets
ORDER BY ingested_at DESC
LIMIT 50;

-- How the lexicon label compares with the original 2-class label (reference only, not accuracy)
CREATE OR REPLACE VIEW label_comparison AS
SELECT CASE original_label WHEN 0 THEN 'negative (orig)' WHEN 4 THEN 'positive (orig)' END AS original_class,
       sentiment_label,
       COUNT(*) AS tweet_count
FROM processed_tweets
GROUP BY 1, 2;
