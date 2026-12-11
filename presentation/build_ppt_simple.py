"""
Simple, clean, minimal version of the project presentation (white background, Calibri, bullets + a
few figures from the report).  Output: presentation/Project_Presentation.pptx
"""
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(os.path.dirname(HERE), "report", "figures")
OUT = os.path.join(HERE, "Project_Presentation.pptx")

FONT = "Calibri"
TITLE_C = RGBColor(0x1F, 0x38, 0x64)   # dark blue
TEXT_C = RGBColor(0x26, 0x26, 0x26)
GREY = RGBColor(0x76, 0x76, 0x76)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W = 13.333


def add_text(slide, x, y, w, h, paras, size=20, color=TEXT_C, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras if isinstance(paras, list) else [paras]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs = para if isinstance(para, tuple) else (para,)
        for r_ in runs:
            t, o = (r_, {}) if isinstance(r_, str) else r_
            r = p.add_run(); r.text = t
            r.font.name = FONT; r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold); r.font.italic = o.get("italic", False)
            r.font.color.rgb = o.get("color", color)
    return tb


def bullets(slide, x, y, w, h, items, size=20, gap=8):
    """items: str, (bold, rest) tuple, or ('-', text) for a sub-bullet."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        sub = isinstance(it, tuple) and it[0] == "-"
        level_size = size - 3 if sub else size
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.65 if sub else 0.3))))
        pPr.set("indent", str(int(-Inches(0.25))))
        bu = etree.SubElement(pPr, qn("a:buFont")); bu.set("typeface", "Arial")
        ch = etree.SubElement(pPr, qn("a:buChar")); ch.set("char", "–" if sub else "•")
        p.space_after = Pt(gap if not sub else gap / 2)
        if sub:
            parts = [(it[1], False)]
        elif isinstance(it, tuple):
            parts = [(it[0], True), (it[1], False)]
        else:
            parts = [(it, False)]
        for t, b in parts:
            r = p.add_run(); r.text = t
            r.font.name = FONT; r.font.size = Pt(level_size); r.font.bold = b
            r.font.color.rgb = TEXT_C
    return tb


def slide(n, title):
    s = prs.slides.add_slide(BLANK)
    add_text(s, 0.6, 0.35, 12.1, 0.8, title, size=32, color=TITLE_C, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.62), Inches(1.2), Inches(12.1), Inches(0.025))
    ln.fill.solid(); ln.fill.fore_color.rgb = TITLE_C; ln.line.fill.background(); ln.shadow.inherit = False
    add_text(s, 12.1, 7.0, 0.8, 0.35, str(n), size=12, color=GREY, align=PP_ALIGN.RIGHT)
    return s


def picture(s, name, x, y, w=None, h=None):
    return s.shapes.add_picture(os.path.join(FIG, name), Inches(x), Inches(y),
                                Inches(w) if w else None, Inches(h) if h else None)


def caption(s, x, y, w, t):
    add_text(s, x, y, w, 0.4, t, size=13, color=GREY, align=PP_ALIGN.CENTER)


def table(s, x, y, w, rows, col_w, size=15, row_h=0.42):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                           Inches(row_h * len(rows))).table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = TITLE_C if i == 0 else (RGBColor(0xF2, 0xF4, 0xF7) if i % 2 == 0
                                                            else RGBColor(0xFF, 0xFF, 0xFF))
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            r = p.add_run(); r.text = v
            r.font.name = FONT; r.font.size = Pt(size)
            r.font.bold = (i == 0)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else TEXT_C
    return t


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t


# ------------------------------------------------------------- 1. Title
s = prs.slides.add_slide(BLANK)
picture(s, "srm_logo.png", W / 2 - 0.6, 0.45, w=1.2)
add_text(s, 1.0, 1.85, W - 2.0, 1.4,
         [("Real-Time Twitter Sentiment Analysis Pipeline",),
          (("using Apache Kafka, Spark Structured Streaming, HBase and Power BI", {"size": 22, "bold": False,
                                                                               "color": TEXT_C}),)],
         size=36, color=TITLE_C, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 1.0, 3.75, W - 2.0, 1.4,
         [(("Submitted by", {"size": 16, "color": GREY}),),
          "Sathwika Konatam", "Riteesha Kammakatla", "RamyaShree Chitikela"],
         size=20, align=PP_ALIGN.CENTER)
add_text(s, 1.0, 5.25, W - 2.0, 0.8,
         [(("Under the guidance of", {"size": 16, "color": GREY}),), (("Sriramulu Bojjagani", {"bold": True}),)],
         size=20, align=PP_ALIGN.CENTER)
add_text(s, 1.0, 6.3, W - 2.0, 0.8,
         ["Department of Computer Science and Engineering", "SRM University AP, Andhra Pradesh"],
         size=16, color=GREY, align=PP_ALIGN.CENTER)
notes(s, "Good morning. Our project is a real-time Twitter sentiment analysis pipeline built with big data "
         "tools: Kafka for ingestion, Spark Structured Streaming in Scala for processing, HBase and PostgreSQL "
         "for storage, and Power BI for the live dashboard. The focus is on the data engineering: how tweets "
         "flow through the system, get processed, are stored safely and are shown within seconds.")

# ------------------------------------------------------------- 2. Introduction
s = slide(2, "Introduction and Problem Statement")
bullets(s, 0.6, 1.5, 12.1, 4.0, [
    "Social media produces a continuous stream of short, informal opinions",
    "Reading thousands of tweets manually is slow and impractical",
    "Sentiment has to be classified automatically as messages arrive",
    "The real challenge is engineering: ingest, process, store and visualise every message with minimal "
    "delay, without losing or duplicating data",
], size=22, gap=14)
add_text(s, 0.6, 4.6, 12.1, 1.2,
         [(("Objective: ", {"bold": True, "color": TITLE_C}),
           "build an end-to-end, near-real-time sentiment analytics pipeline using big data technologies.")],
         size=22)
notes(s, "Opinions on social media arrive continuously and far faster than anyone can read them, so sentiment "
         "has to be classified automatically. The harder part is engineering: every message must be ingested, "
         "processed, stored and visualised within seconds, without being lost or counted twice. Our objective "
         "was to build that complete pipeline.")

# ------------------------------------------------------------- 3. Architecture
s = slide(3, "System Architecture")
pic = picture(s, "fig1_architecture.png", 0.9, 1.4, h=4.75)
caption(s, 0.6, 6.2, 8.0, "Data flow of the pipeline")
bullets(s, 9.35, 1.55, 3.6, 5.2, [
    ("Producer: ", "replays tweets"),
    ("Kafka: ", "buffers messages"),
    ("Spark: ", "cleans, scores, labels"),
    ("HBase: ", "NoSQL record store"),
    ("PostgreSQL: ", "analytics + views"),
    ("Power BI: ", "live dashboard, refresh every 5 s"),
], size=17, gap=10)
notes(s, "A Python producer replays 10,000 Sentiment140 tweets as JSON messages into Kafka, topic 'tweets', "
         "with three partitions in KRaft mode. Spark Structured Streaming in Scala reads Kafka every five "
         "seconds, cleans each tweet, scores it and assigns a label, and then writes every record to two stores: "
         "HBase as the NoSQL store keyed by tweet_id, and PostgreSQL as the analytics database. Power BI reads "
         "PostgreSQL in DirectQuery mode and refreshes every five seconds. Kafka, Spark, HBase and PostgreSQL "
         "run in Docker containers on one network.")

# ------------------------------------------------------------- 4. Dataset & ingestion
s = slide(4, "Dataset and Data Ingestion")
add_text(s, 0.6, 1.45, 5.9, 0.5, "Dataset", size=22, color=TITLE_C, bold=True)
bullets(s, 0.6, 2.0, 5.9, 3.5, [
    "Stanford Sentiment140, about 1.6 million tweets",
    "Balanced sample of 10,000 tweets",
    ("-", "5,000 originally negative, 5,000 originally positive"),
    ("-", "fixed random seed = 42"),
    "Original labels come from emoticons (0 / 4)",
], size=19, gap=8)
add_text(s, 6.9, 1.45, 5.9, 0.5, "Ingestion", size=22, color=TITLE_C, bold=True)
bullets(s, 6.9, 2.0, 5.9, 3.5, [
    "Python producer sends one JSON message per tweet",
    "Message key = tweet_id",
    "Kafka topic: tweets",
    ("-", "3 partitions, KRaft mode"),
    "Configurable sending rate",
], size=19, gap=8)
add_text(s, 0.6, 5.0, 12.1, 1.0,
         [(("Note: ", {"bold": True}), "free live X/Twitter access was not available, so historical tweets are "
                                       "replayed to simulate a live stream.")], size=18, color=TEXT_C)
notes(s, "We used the Stanford Sentiment140 dataset of about 1.6 million tweets and took a balanced sample of "
         "10,000: 5,000 negative and 5,000 positive, with a fixed seed of 42. Since free live X access isn't "
         "available, a Python producer replays these tweets as a simulated stream. Each tweet is one JSON "
         "message keyed by tweet_id and goes into the Kafka topic 'tweets', which has three partitions and runs "
         "in KRaft mode.")

# ------------------------------------------------------------- 5. Kafka & Spark
s = slide(5, "Apache Kafka and Spark Structured Streaming")
add_text(s, 0.6, 1.45, 5.9, 0.5, "Apache Kafka", size=22, color=TITLE_C, bold=True)
bullets(s, 0.6, 2.0, 5.9, 2.6, [
    "Distributed message broker",
    "Receives and buffers tweet messages",
    "Partitioned topic for parallel reading",
    "Decouples the producer from Spark",
], size=19, gap=6)
add_text(s, 6.9, 1.45, 5.9, 0.5, "Spark Structured Streaming", size=22, color=TITLE_C, bold=True)
bullets(s, 6.9, 2.0, 5.9, 2.6, [
    "Reads from Kafka in 5-second micro-batches",
    "Parses JSON, cleans text",
    "Calculates score and assigns label",
    "Writes each batch to HBase and PostgreSQL",
], size=19, gap=6)
picture(s, "fig2_processing.png", 0.9, 4.75, w=11.5)
notes(s, "Kafka sits between the producer and Spark. It stores messages durably in a partitioned topic, so "
         "the producer and the processing engine are independent of each other. Spark Structured Streaming "
         "reads the topic every five seconds as a micro-batch. For each batch it parses the JSON, cleans the "
         "text, calculates the sentiment score, assigns the label, adds a timestamp and writes the batch to "
         "both HBase and PostgreSQL using foreachBatch.")

# ------------------------------------------------------------- 6. Sentiment method
s = slide(6, "Sentiment Analysis Method")
bullets(s, 0.6, 1.5, 6.3, 5.0, [
    ("Text cleaning: ", "lowercase, remove URLs and @mentions, drop '#', normalise spaces"),
    ("Word scores ", "from the VADER lexicon (7,520 words)"),
    ("Negation: ", "\"not good\" flips the score"),
    ("Intensifiers / dampeners: ", "\"very\", \"slightly\""),
    ("\"but\": ", "the part after 'but' counts more"),
    ("Exclamation marks ", "add emphasis"),
], size=19, gap=10)
add_text(s, 7.3, 1.6, 5.4, 0.5, "Compound score", size=22, color=TITLE_C, bold=True)
add_text(s, 7.3, 2.15, 5.4, 0.7, "c = s / √(s² + 15)", size=28, align=PP_ALIGN.LEFT)
add_text(s, 7.3, 2.85, 5.4, 0.5, "s = sum of word scores, c is between −1 and +1", size=16, color=GREY)
table(s, 7.3, 3.6, 5.4, [["Label", "Condition"],
                         ["Positive", "c ≥ 0.05"],
                         ["Negative", "c ≤ −0.05"],
                         ["Neutral", "between −0.05 and 0.05"]], [2.0, 3.4], size=16, row_h=0.45)
add_text(s, 7.3, 5.6, 5.4, 0.8, "Rule-based, lexicon-driven classifier (not a trained ML model)",
         size=15, color=GREY)
notes(s, "We wrote a rule-based classifier in Scala, modelled on VADER; there is no trained model. The text is "
         "first cleaned. Then each word gets a score from the VADER lexicon of 7,520 words. Negation flips the "
         "score, words like 'very' make it stronger, the part after 'but' counts more, and exclamation marks add "
         "emphasis. The sum is normalised with this formula to a compound score between minus one and plus one. "
         "At or above 0.05 is positive, at or below minus 0.05 is negative, and anything in between is neutral.")

# ------------------------------------------------------------- 7. Storage
s = slide(7, "Storage Layer: HBase and PostgreSQL")
add_text(s, 0.6, 1.45, 5.9, 0.5, "Apache HBase (NoSQL)", size=22, color=TITLE_C, bold=True)
bullets(s, 0.6, 2.0, 5.9, 3.3, [
    "Column-family database",
    "Table sentiment:tweets",
    "Row key = tweet_id",
    "A replayed tweet overwrites its row, so no duplicates",
    "Operational store of every record",
], size=19, gap=8)
add_text(s, 6.9, 1.45, 5.9, 0.5, "PostgreSQL (analytics)", size=22, color=TITLE_C, bold=True)
bullets(s, 6.9, 2.0, 5.9, 3.3, [
    "Table processed_tweets",
    "Batch → staging table → upsert",
    "INSERT … ON CONFLICT (tweet_id) prevents duplicates",
    "Views: sentiment_agg_minute, sentiment_summary, latest_tweets",
    "Used by Power BI",
], size=19, gap=8)
add_text(s, 0.6, 5.65, 12.1, 0.9,
         [(("Why two databases? ", {"bold": True}),
           "HBase stores the records for fast look-ups by key; PostgreSQL makes aggregation and reporting easy "
           "and Power BI can query it directly.")], size=18)
notes(s, "We use two databases for two roles. HBase is a NoSQL column-family store; each tweet is stored with "
         "tweet_id as the row key, so if the same tweet comes again it just overwrites the row. PostgreSQL is the "
         "analytics database: each batch goes into a staging table and is merged with INSERT ON CONFLICT, so "
         "there is exactly one row per tweet. Views such as sentiment_agg_minute give per-minute aggregates, and "
         "Power BI reads PostgreSQL directly, which it can't do with HBase.")

# ------------------------------------------------------------- 8. Fault tolerance & deployment
s = slide(8, "Deployment and Fault Tolerance")
add_text(s, 0.6, 1.45, 5.9, 0.5, "Deployment", size=22, color=TITLE_C, bold=True)
bullets(s, 0.6, 2.0, 5.9, 4.0, [
    "Docker Compose runs Kafka, Spark, HBase and PostgreSQL",
    "All containers on one Docker network",
    "Health checks on Kafka, HBase and PostgreSQL",
    "PowerShell scripts: start.ps1, stop.ps1, validate.ps1",
], size=19, gap=10)
add_text(s, 6.9, 1.45, 5.9, 0.5, "Fault tolerance", size=22, color=TITLE_C, bold=True)
bullets(s, 6.9, 2.0, 5.9, 4.0, [
    "Spark checkpoints store the Kafka offsets",
    "After a restart the job resumes from the last offset",
    "A batch processed again writes the same keys",
    ("-", "HBase overwrites, PostgreSQL upserts"),
    "Result: no duplicate records",
], size=19, gap=10)
add_text(s, 0.6, 5.75, 12.1, 0.9,
         [(("Tested: ", {"bold": True}), "10,020 messages (20 replayed) gave 10,000 rows, and a Spark restart "
                                         "created 0 duplicates.")], size=18)
notes(s, "Everything runs with Docker Compose on one network, with health checks so services start in the right "
         "order, and PowerShell scripts for start, stop and validation. For fault tolerance, Spark saves the "
         "Kafka offsets in a checkpoint after every batch, so after a restart it continues from where it "
         "stopped. If a batch is processed again, the writes use the same keys, so HBase overwrites and "
         "PostgreSQL upserts. We tested this: 10,020 messages including 20 replays gave exactly 10,000 rows, and "
         "restarting Spark created no duplicates.")

# ------------------------------------------------------------- 9. Dashboard
s = slide(9, "Power BI Dashboard")
pic = picture(s, "fig8_dashboard.png", 0.6, 1.45, w=8.4)
bullets(s, 9.3, 1.5, 3.6, 5.3, [
    "Connected to PostgreSQL with DirectQuery",
    "Page refreshes every 5 seconds",
    "KPI cards for tweet counts",
    "Donut: sentiment split",
    "Line chart: tweets per minute",
    "Gauge: average score (−1 to +1)",
    "Table: latest tweets",
], size=17, gap=8)
notes(s, "This is our Power BI dashboard. It uses DirectQuery on PostgreSQL, so it always shows the current "
         "data, and the page refreshes every five seconds. The cards show total, positive, negative and neutral "
         "counts and the average score; the donut shows the split, the line chart the tweets per minute, the "
         "gauge the average score, and the table the latest tweets.")

# ------------------------------------------------------------- 10. Results
s = slide(10, "Results")
picture(s, "fig3_labels.png", 0.6, 1.5, w=6.6)
table(s, 7.6, 1.6, 5.1, [["Label", "Tweets", "Share"],
                         ["Positive", "4,680", "46.8%"],
                         ["Negative", "2,663", "26.6%"],
                         ["Neutral", "2,657", "26.6%"],
                         ["Total", "10,000", "100%"]], [2.0, 1.6, 1.5], size=16, row_h=0.45)
bullets(s, 7.6, 4.1, 5.1, 2.8, [
    "Average compound score: 0.139",
    "Polarity agreed with the original labels in 71.7% of tweets with a non-neutral prediction",
    ("-", "this is agreement with 2-class labels, not 3-class accuracy"),
], size=17, gap=8)
notes(s, "Out of 10,000 tweets, 4,680 were labelled positive, 2,663 negative and 2,657 neutral, and the average "
         "score was 0.139. Many short tweets have no lexicon words and score zero, which is why the neutral "
         "share is large. On tweets with a non-neutral prediction, our label matched the original dataset label "
         "71.7% of the time. That is agreement with the original two-class labels, not a three-class accuracy, "
         "because the dataset has no neutral class.")

# ------------------------------------------------------------- 11. Performance & limitations
s = slide(11, "Performance and Limitations")
table(s, 0.6, 1.55, 6.6, [["Metric", "Value"],
                          ["Producer rate", "100 messages/s"],
                          ["Throughput", "≈ 92 tweets/s"],
                          ["Mean end-to-end latency", "2.70 s"],
                          ["Mean micro-batch size", "459 rows"],
                          ["10,000-message burst", "6 micro-batches"],
                          ["Duplicates after replay/restart", "0"],
                          ["Records in HBase / PostgreSQL", "10,000 / 10,000"]], [3.9, 2.7], size=16, row_h=0.5)
add_text(s, 7.7, 1.45, 5.0, 0.5, "Limitations", size=22, color=TITLE_C, bold=True)
bullets(s, 7.7, 2.0, 5.0, 4.6, [
    "Replay of a historical dataset, not a live X/Twitter feed",
    "English-only lexicon classifier",
    "Sarcasm and context are hard to detect",
    "Runs on a single machine",
    "No multi-language support",
], size=18, gap=10)
notes(s, "With the producer at 100 messages per second, Spark processed about 92 tweets per second, with a "
         "mean latency of 2.70 seconds from sending to storing and about 459 rows per micro-batch. A burst of "
         "10,000 messages was cleared in six micro-batches, and both databases had exactly 10,000 records with "
         "no duplicates. The main limitations are that the data is replayed, the classifier is an English "
         "lexicon that cannot detect sarcasm, everything runs on one machine, and there is no multi-language "
         "support.")

# ------------------------------------------------------------- 12. Conclusion
s = slide(12, "Conclusion and Future Work")
add_text(s, 0.6, 1.45, 5.9, 0.5, "Conclusion", size=22, color=TITLE_C, bold=True)
bullets(s, 0.6, 2.0, 5.9, 3.6, [
    "Built a working end-to-end near-real-time pipeline",
    "10,000 tweets processed with the same count in both databases and no duplicates",
    "About 92 tweets/s with 2.70 s latency",
    "Safe to restart because of checkpoints and idempotent writes",
], size=18, gap=10)
add_text(s, 6.9, 1.45, 5.9, 0.5, "Future work", size=22, color=TITLE_C, bold=True)
bullets(s, 6.9, 2.0, 5.9, 3.6, [
    "Live X/Twitter API",
    "Machine-learning or transformer models",
    "Multilingual sentiment",
    "Multi-node Kafka, Spark and HBase",
    "Topic and named-entity extraction",
    "Monitoring, security and cloud deployment",
], size=18, gap=8)
add_text(s, 0.6, 5.85, 12.1, 0.9, [(("Thank You", {"bold": True, "color": TITLE_C}), "     Questions?")],
         size=30, align=PP_ALIGN.CENTER)
notes(s, "To conclude, we built and tested a complete near-real-time pipeline: Kafka, Spark, HBase, PostgreSQL "
         "and Power BI. It processed all 10,000 tweets with matching counts and no duplicates, at about 92 tweets "
         "per second and 2.7 seconds latency, and it recovers safely from restarts. In future we would like to "
         "use a live X API, machine-learning models, more languages, a multi-node setup, topic extraction, and "
         "proper monitoring and security. Thank you, we are happy to take questions.")

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
