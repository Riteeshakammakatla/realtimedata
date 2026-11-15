\echo '== Total rows (expect 10000 after a full replay) =='
SELECT COUNT(*) AS total FROM processed_tweets;

\echo '== Label split (expect positive, negative, neutral) =='
SELECT sentiment_label, COUNT(*) AS n, ROUND(AVG(sentiment_score)::numeric, 3) AS avg_score
FROM processed_tweets GROUP BY 1 ORDER BY 1;

\echo '== Duplicates (expect 0, also after a restart) =='
SELECT COUNT(*) - COUNT(DISTINCT tweet_id) AS duplicates FROM processed_tweets;

\echo '== Trend data (latest per-minute rows) =='
SELECT * FROM sentiment_agg_minute ORDER BY window_start DESC, sentiment_label LIMIT 10;

\echo '== Original 2-class label vs lexicon label (reference only) =='
SELECT * FROM label_comparison ORDER BY 1, 2;

\echo '== Sample records =='
SELECT tweet_id, sentiment_label, ROUND(sentiment_score::numeric, 3) AS score, LEFT(original_text, 60) AS text
FROM processed_tweets ORDER BY ingested_at DESC LIMIT 5;
