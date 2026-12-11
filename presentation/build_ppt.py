"""
Builds the 12-slide project presentation (16:9, editable shapes and native charts):
    presentation/Sentiment_Pipeline_Presentation.pptx
All numbers come from the project report (report/Course_Project_Report.docx).
"""
import os

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, "report", "figures")
OUT = os.path.join(HERE, "Sentiment_Pipeline_Presentation.pptx")

# palette: dark navy / blue / teal
BG, BG2, CARD, CARD2 = "0A1A30", "0F2442", "142D52", "1A3A66"
BLUE, TEAL, TEAL2, SKY = "2F80ED", "14B8A6", "5EEAD4", "60A5FA"
WHITE, TXT, MUTED, LINE = "FFFFFF", "DCE6F2", "93A8C3", "2B4A75"
POS, NEG, NEU, AMBER = "2E9E5B", "E05252", "8A94A6", "F2B544"
FONT, FONT_B = "Segoe UI", "Segoe UI Semibold"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SHORT_TITLE = "Real-Time Twitter Sentiment Analysis Pipeline"


def rgb(h): return RGBColor.from_string(h)


# ------------------------------------------------------------------ primitives
def background(slide, color=BG):
    f = slide.background.fill
    f.solid(); f.fore_color.rgb = rgb(color)


def box(slide, x, y, w, h, fill=CARD, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08,
        dash=False, line_w=1.0):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = rgb(line); s.line.width = Pt(line_w)
        if dash:
            s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.text_frame.text = ""
    return s


def write(shape_or_tf, paras, size=14, color=TXT, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
          font=FONT, spacing=None, margins=(0.08, 0.04)):
    """paras: str | list of str | list of list-of-runs; run = str or (text, {opts})."""
    tf = shape_or_tf.text_frame if hasattr(shape_or_tf, "text_frame") else shape_or_tf
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margins[0])
    tf.margin_top = tf.margin_bottom = Inches(margins[1])
    if isinstance(paras, str):
        paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        runs = para if isinstance(para, list) else [para]
        for run in runs:
            text, o = (run, {}) if isinstance(run, str) else run
            r = p.add_run(); r.text = text
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.italic = o.get("italic", False)
            r.font.name = o.get("font", FONT_B if o.get("bold", bold) else font)
            r.font.color.rgb = rgb(o.get("color", color))
    return tf


def text(slide, x, y, w, h, paras, **kw):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    write(tb, paras, **kw)
    return tb


def bullets(slide, x, y, w, h, items, size=14, color=TXT, mark="▸", mark_color=TEAL, spacing=6):
    paras = []
    for it in items:
        runs = [(f"{mark}  ", {"color": mark_color, "bold": True, "size": size})]
        if isinstance(it, tuple):           # (bold lead, rest)
            runs += [(it[0], {"bold": True, "color": WHITE}), (it[1], {})]
        else:
            runs.append(it)
        paras.append(runs)
    return text(slide, x, y, w, h, paras, size=size, color=color, spacing=spacing)


def arrow(slide, x1, y1, x2, y2, color=TEAL2, width=2.0, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle"); tail.set("w", "med"); tail.set("len", "med")
    return c


def node(slide, x, y, w, h, title, sub=None, fill=CARD2, accent=TEAL, tsize=14, ssize=10.5):
    b = box(slide, x, y, w, h, fill=fill, line=accent, line_w=1.25)
    paras = [[(title, {"bold": True, "color": WHITE, "size": tsize})]]
    if sub:
        paras.append([(sub, {"color": TXT, "size": ssize})])
    write(b, paras, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    return b


def card(slide, x, y, w, h, title, items=None, accent=TEAL, size=13, fill=CARD, title_size=16, spacing=5):
    box(slide, x, y, w, h, fill=fill)
    box(slide, x, y + 0.12, 0.06, h - 0.24, fill=accent, shape=MSO_SHAPE.RECTANGLE)
    text(slide, x + 0.2, y + 0.1, w - 0.3, 0.45, [[(title, {"bold": True, "color": WHITE, "size": title_size})]])
    if items:
        bullets(slide, x + 0.2, y + 0.58, w - 0.35, h - 0.65, items, size=size, mark_color=accent,
                spacing=spacing)


def stat(slide, x, y, w, h, value, label, color=TEAL2, vsize=26, lsize=11, fill=CARD):
    b = box(slide, x, y, w, h, fill=fill)
    write(b, [[(value, {"bold": True, "color": color, "size": vsize})],
              [(label, {"color": MUTED, "size": lsize})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    return b


def header(slide, kicker, title):
    text(slide, 0.6, 0.28, 10, 0.35, [[(kicker.upper(), {"bold": True, "color": TEAL, "size": 11})]])
    text(slide, 0.6, 0.55, 12.1, 0.75, [[(title, {"bold": True, "color": WHITE, "size": 28})]])
    box(slide, 0.62, 1.28, 0.9, 0.05, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)


def footer(slide, n):
    box(slide, 0, 7.12, 13.333, 0.012, fill=LINE, shape=MSO_SHAPE.RECTANGLE)
    text(slide, 0.6, 7.14, 8, 0.3, [[(SHORT_TITLE + "  |  SRM University AP", {"color": MUTED, "size": 9})]])
    text(slide, 12.0, 7.14, 0.75, 0.3, [[(str(n), {"color": MUTED, "size": 9})]], align=PP_ALIGN.RIGHT)


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def new_slide(n, kicker, title):
    s = prs.slides.add_slide(BLANK)
    background(s)
    header(s, kicker, title)
    footer(s, n)
    return s


# ================================================================== 1. TITLE
s = prs.slides.add_slide(BLANK)
background(s)
# subtle network motif on the right
nodes_xy = [(9.6, 0.9), (11.2, 0.6), (12.6, 1.5), (10.6, 2.2), (12.0, 3.0), (9.9, 3.6), (11.6, 4.4), (12.8, 5.3),
            (10.4, 5.4), (11.9, 6.3)]
links = [(0, 1), (1, 2), (0, 3), (1, 3), (3, 4), (2, 4), (3, 5), (4, 6), (5, 6), (6, 7), (6, 8), (8, 9), (7, 9),
         (5, 8)]
for a, b in links:
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(nodes_xy[a][0]), Inches(nodes_xy[a][1]),
                               Inches(nodes_xy[b][0]), Inches(nodes_xy[b][1]))
    c.line.color.rgb = rgb(LINE); c.line.width = Pt(1.25)
for i, (x, y) in enumerate(nodes_xy):
    r = 0.11 if i % 3 else 0.16
    box(s, x - r, y - r, 2 * r, 2 * r, fill=TEAL if i % 2 else BLUE, shape=MSO_SHAPE.OVAL)
box(s, 0, 0, 0.18, 7.5, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.8, 0.7, 8.5, 0.4, [[("B.TECH FINAL-YEAR PROJECT  ·  BIG DATA ENGINEERING",
                               {"bold": True, "color": TEAL, "size": 12})]])
text(s, 0.8, 1.15, 8.75, 2.2, [[("Real-Time Twitter Sentiment Analysis Pipeline", {"bold": True, "size": 36,
                                                                               "color": WHITE})],
                               [("using Apache Kafka, Spark Structured Streaming, HBase and Power BI",
                                 {"size": 18, "color": SKY})]], spacing=6)
# tech chips
chips = ["Apache Kafka", "Spark Streaming", "Scala", "Apache HBase", "PostgreSQL", "Power BI", "Docker"]
x = 0.85
for c_ in chips:
    w = 0.22 + 0.095 * len(c_)
    b = box(s, x, 3.55, w, 0.38, fill=CARD2, line=TEAL, radius=0.5)
    write(b, [[(c_, {"size": 11, "color": TEAL2, "bold": True})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
          margins=(0.02, 0.0))
    x += w + 0.12
text(s, 0.8, 4.3, 4.5, 0.35, [[("Presented by", {"color": MUTED, "size": 12})]])
text(s, 0.8, 4.62, 5.2, 1.3, [[("Sathwika Konatam", {"bold": True, "size": 16, "color": WHITE})],
                              [("Riteesha Kammakatla", {"bold": True, "size": 16, "color": WHITE})],
                              [("RamyaShree Chitikela", {"bold": True, "size": 16, "color": WHITE})]], spacing=2)
text(s, 5.6, 4.3, 3.6, 0.35, [[("Under the guidance of", {"color": MUTED, "size": 12})]])
text(s, 5.6, 4.62, 3.8, 0.5, [[("Sriramulu Bojjagani", {"bold": True, "size": 16, "color": WHITE})]])
box(s, 0.8, 6.15, 8.4, 0.012, fill=LINE, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.8, 6.25, 8.6, 0.7, [[("Department of Computer Science and Engineering", {"size": 13, "color": TXT})],
                              [("SRM University AP, Andhra Pradesh", {"bold": True, "size": 13, "color": WHITE})]])
logo_bg = box(s, 9.45, 5.85, 1.15, 1.15, fill=WHITE, shape=MSO_SHAPE.OVAL)
s.shapes.add_picture(os.path.join(FIG, "srm_logo.png"), Inches(9.635), Inches(6.035), Inches(0.78), Inches(0.78))
notes(s, "Good morning. Our project is a real-time Twitter sentiment analysis pipeline built from big data "
         "technologies: Apache Kafka for ingestion, Spark Structured Streaming in Scala for processing, HBase and "
         "PostgreSQL for storage, and Power BI for live visualisation, all deployed with Docker. The focus is the "
         "data engineering: how tweets flow, are processed, stored reliably and shown on a dashboard within "
         "seconds. Team: Sathwika Konatam, Riteesha Kammakatla and RamyaShree Chitikela, under the guidance of "
         "Sriramulu Bojjagani.")

# ================================================================== 2. INTRODUCTION
s = new_slide(2, "Introduction", "Why a real-time sentiment pipeline?")
card(s, 0.6, 1.6, 6.0, 4.15, "The problem", [
    ("Continuous data: ", "social media produces a non-stop stream of short, informal opinions."),
    ("Too much to read: ", "manually analysing thousands of tweets is slow, costly and impractical."),
    ("Need for automation: ", "sentiment must be classified automatically as messages arrive."),
    ("Engineering challenge: ", "ingest, process, store and visualise every message with minimal delay, "
                                "without losing or duplicating data."),
], size=14, spacing=10)
box(s, 6.95, 1.6, 5.8, 1.6, fill=CARD2, line=TEAL, line_w=1.5)
text(s, 7.2, 1.72, 5.4, 0.4, [[("PROJECT OBJECTIVE", {"bold": True, "color": TEAL, "size": 12})]])
text(s, 7.2, 2.05, 5.35, 1.1, [[("Build an ", {"size": 17}), ("end-to-end, near-real-time", {"size": 17, "bold": True,
                                                                                         "color": WHITE}),
                               (" sentiment analytics pipeline using big data technologies.", {"size": 17})]],
     color=TXT)
# stage strip
stages = [("Ingest", "Kafka"), ("Process", "Spark"), ("Store", "HBase + PG"), ("Visualise", "Power BI")]
for i, (a, b_) in enumerate(stages):
    x = 6.95 + i * 1.47
    node(s, x, 3.45, 1.3, 1.0, a, b_, fill=CARD, accent=BLUE if i % 2 else TEAL, tsize=13, ssize=10)
    if i < 3:
        arrow(s, x + 1.3, 3.95, x + 1.47, 3.95, width=1.75)
for i, req in enumerate(["No data loss", "No duplicates", "Latency in seconds"]):
    rb = box(s, 6.95 + i * 1.97, 4.95, 1.83, 0.6, fill=BG2, line=TEAL2, radius=0.5)
    write(rb, [[("✓ " + req, {"bold": True, "color": TEAL2, "size": 12})]], align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE, margins=(0.02, 0.0))
text(s, 6.95, 4.5, 5.8, 0.45, [[("Each stage is a dedicated big data component; the pipeline must guarantee:", {"italic": True,
                                                                                 "color": MUTED, "size": 12})]])
stat(s, 0.6, 5.95, 2.9, 0.95, "1.6 M", "tweets in Sentiment140 corpus", vsize=22)
stat(s, 3.7, 5.95, 2.9, 0.95, "5 s", "Spark micro-batch trigger", vsize=22)
stat(s, 6.95, 5.95, 2.75, 0.95, "2.70 s", "mean end-to-end latency", vsize=22)
stat(s, 9.95, 5.95, 2.8, 0.95, "0", "duplicate records", vsize=22)
notes(s, "Social media generates opinions continuously, far faster than people can read them, so sentiment has "
         "to be classified automatically. But the harder part is engineering: every message has to be ingested, "
         "processed, stored and visualised within seconds, without being lost or counted twice. Our objective "
         "was to build exactly that, an end-to-end near-real-time pipeline where each stage, ingest, process, "
         "store and visualise, is handled by a dedicated big data technology.")

# ================================================================== 3. ARCHITECTURE
s = new_slide(3, "System architecture", "End-to-end data flow")
box(s, 4.6, 1.5, 8.3, 2.85, fill=BG2, line=LINE, dash=True, radius=0.04)
text(s, 4.7, 4.0, 3.55, 0.3, [[("Docker network: sentiment-net", {"color": MUTED, "size": 10, "italic": True})]],
     align=PP_ALIGN.LEFT)
node(s, 0.6, 2.25, 1.65, 1.15, "Sentiment140", "10,000 tweets (CSV)", fill=CARD, accent=NEU)
node(s, 2.75, 2.25, 1.6, 1.15, "Python Producer", "confluent-kafka · JSON", fill=CARD, accent=BLUE)
node(s, 4.85, 2.25, 1.75, 1.15, "Apache Kafka", "topic 'tweets' · 3 partitions · KRaft", accent=BLUE, ssize=10)
sp = box(s, 7.05, 1.9, 2.95, 2.2, fill=CARD2, line=AMBER, line_w=1.5)
text(s, 7.1, 1.98, 2.85, 0.6, [[("Spark Structured Streaming", {"bold": True, "color": WHITE, "size": 13.5})],
                               [("Scala · 5 s micro-batches", {"color": TXT, "size": 10})]], align=PP_ALIGN.CENTER)
for i, t in enumerate(["Clean", "Score", "Classify"]):
    x = 7.2 + i * 0.95
    b = box(s, x, 2.85, 0.78, 0.55, fill=AMBER, radius=0.15)
    write(b, [[(t, {"bold": True, "color": BG, "size": 10.5})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
          margins=(0.01, 0.01))
    if i < 2:
        arrow(s, x + 0.78, 3.12, x + 0.95, 3.12, color=AMBER, width=1.5)
text(s, 7.1, 3.55, 2.85, 0.45, [[("foreachBatch → 2 sinks", {"color": TXT, "size": 10})]], align=PP_ALIGN.CENTER)
node(s, 10.5, 1.65, 2.25, 1.0, "Apache HBase", "NoSQL · row key = tweet_id", accent="A78BFA")
node(s, 10.5, 3.05, 2.25, 1.0, "PostgreSQL", "analytics DB · views", accent=SKY)
node(s, 10.5, 4.6, 2.25, 1.0, "Power BI", "DirectQuery · refresh 5 s", fill=CARD, accent=AMBER)
arrow(s, 2.25, 2.82, 2.75, 2.82)
arrow(s, 4.35, 2.82, 4.85, 2.82)
arrow(s, 6.6, 2.82, 7.05, 2.82)
arrow(s, 10.0, 2.45, 10.5, 2.15)
arrow(s, 10.0, 3.3, 10.5, 3.55)
arrow(s, 11.62, 4.05, 11.62, 4.6, color=AMBER)
text(s, 2.2, 2.38, 0.65, 0.3, [[("JSON", {"color": MUTED, "size": 9})]], align=PP_ALIGN.CENTER)
text(s, 6.45, 2.38, 0.75, 0.3, [[("pull", {"color": MUTED, "size": 9})]], align=PP_ALIGN.CENTER)
text(s, 11.7, 4.12, 1.2, 0.3, [[("SQL", {"color": MUTED, "size": 9})]])
purposes = [("Producer", "Replays tweets as a live stream", BLUE),
            ("Kafka", "Buffers & partitions messages; decouples producer from processor", BLUE),
            ("Spark", "Parses, cleans, scores & labels each micro-batch", AMBER),
            ("HBase", "Operational NoSQL store of every processed record", "A78BFA"),
            ("PostgreSQL", "Analytics layer: upserts + aggregate views", SKY)]
for i, (t, d, c_) in enumerate(purposes):
    x = 0.6 + i * 1.95
    box(s, x, 4.75, 1.82, 1.95, fill=CARD)
    box(s, x, 4.75, 1.82, 0.07, fill=c_, shape=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.08, 4.88, 1.68, 0.4, [[(t, {"bold": True, "color": WHITE, "size": 14})]])
    text(s, x + 0.08, 5.3, 1.7, 1.4, [[(d, {"color": TXT, "size": 12.5})]])
text(s, 10.5, 5.75, 2.3, 0.95, [[("Power BI: ", {"bold": True, "color": WHITE, "size": 11}),
                                 ("live KPIs, split, trend and latest tweets", {"size": 11})]], color=TXT)
notes(s, "This is the complete architecture. A Python producer replays 10,000 Sentiment140 tweets as JSON "
         "messages into Kafka, topic 'tweets' with three partitions in KRaft mode. Spark Structured Streaming, "
         "written in Scala, pulls from Kafka every five seconds; each micro-batch is cleaned, scored and "
         "classified. foreachBatch then writes every record to two stores in parallel: HBase as the NoSQL "
         "operational store keyed by tweet_id, and PostgreSQL as the analytics database. Power BI queries "
         "PostgreSQL in DirectQuery mode and refreshes every five seconds. Kafka, Spark, HBase and PostgreSQL "
         "run as containers on one Docker network, so they reach each other by service name.")

# ================================================================== 4. DATASET & INGESTION
s = new_slide(4, "Dataset and data ingestion", "From Sentiment140 to a simulated live stream")
card(s, 0.6, 1.6, 4.0, 3.0, "Stanford Sentiment140", [
    "≈ 1.6 million labelled tweets (2009)",
    "Labels from emoticons: 0 = negative, 4 = positive",
    "Balanced sample: 10,000 tweets",
    "Fixed random seed = 42 (reproducible)",
], size=14, spacing=10)
stat(s, 0.6, 4.8, 1.95, 1.0, "5,000", "originally negative", color=NEG, vsize=22)
stat(s, 2.65, 4.8, 1.95, 1.0, "5,000", "originally positive", color=POS, vsize=22)
b = box(s, 0.6, 5.95, 4.0, 0.95, fill=CARD2, line=AMBER, line_w=1.25)
write(b, [[("Simulated live stream: ", {"bold": True, "color": AMBER, "size": 12}),
           ("free live X/Twitter access was not available, so historical tweets are replayed at a configurable "
            "rate.", {"size": 12})]], anchor=MSO_ANCHOR.MIDDLE, margins=(0.15, 0.05))
# producer -> kafka visual
node(s, 5.0, 1.65, 2.2, 1.05, "Python Producer", "rate e.g. 10–100 msg/s", accent=BLUE)
arrow(s, 7.2, 2.17, 7.75, 2.17)
text(s, 7.0, 2.25, 0.95, 0.5, [[("key = tweet_id", {"color": MUTED, "size": 9})]], align=PP_ALIGN.CENTER)
kb = box(s, 7.75, 1.55, 5.0, 2.7, fill=CARD2, line=BLUE, line_w=1.5)
text(s, 7.95, 1.62, 4.7, 0.4, [[("Kafka topic  ", {"bold": True, "color": WHITE, "size": 14}),
                               ("tweets", {"bold": True, "color": TEAL2, "size": 14}),
                               ("   ·  KRaft mode (no ZooKeeper)", {"color": MUTED, "size": 11})]])
for i in range(3):
    y = 2.15 + i * 0.66
    lab = box(s, 7.95, y, 0.8, 0.5, fill=BLUE, radius=0.12)
    write(lab, [[(f"P{i}", {"bold": True, "color": WHITE, "size": 12})]], align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE)
    for j in range(7):
        m = box(s, 8.88 + j * 0.52, y + 0.06, 0.44, 0.38, fill=TEAL if (i + j) % 3 else SKY, radius=0.12)
    text(s, 12.55 - 0.05, y + 0.08, 0.3, 0.35, [[("…", {"color": MUTED, "size": 12})]])
code = box(s, 5.0, 4.45, 7.75, 2.45, fill="071426", line=LINE)
write(code, [
    [("// one JSON message per tweet (Kafka value)", {"color": MUTED, "size": 11, "font": "Consolas"})],
    [("{ ", {"font": "Consolas"}), ("\"tweet_id\"", {"color": TEAL2, "font": "Consolas"}),
     (": \"1693237412\",  ", {"font": "Consolas"}), ("\"original_label\"", {"color": TEAL2, "font": "Consolas"}),
     (": 4,", {"font": "Consolas"})],
    [("  ", {"font": "Consolas"}), ("\"original_date\"", {"color": TEAL2, "font": "Consolas"}),
     (": \"Sun May 03 21:57:01 PDT 2009\",", {"font": "Consolas"})],
    [("  ", {"font": "Consolas"}), ("\"user\"", {"color": TEAL2, "font": "Consolas"}),
     (": \"brampitoyo\",  ", {"font": "Consolas"}), ("\"text\"", {"color": TEAL2, "font": "Consolas"}),
     (": \"I love this phone! ...\",", {"font": "Consolas"})],
    [("  ", {"font": "Consolas"}), ("\"produced_at\"", {"color": TEAL2, "font": "Consolas"}),
     (": \"2026-11-15T11:56:01.123Z\" }", {"font": "Consolas"})],
    [("acks = all  ·  delivery callbacks  ·  flush() on exit  ·  same key → same partition",
      {"color": AMBER, "size": 11})],
], size=12, color=TXT, anchor=MSO_ANCHOR.MIDDLE, margins=(0.25, 0.1), spacing=3)
notes(s, "We use Stanford Sentiment140, about 1.6 million tweets labelled automatically from emoticons. We drew "
         "a balanced sample of 10,000 tweets, 5,000 originally negative and 5,000 originally positive, with a "
         "fixed seed of 42 so the run is reproducible. Because free live X access isn't available, a Python "
         "producer replays these tweets as a simulated live stream at a configurable rate. Each tweet becomes "
         "one JSON message with the tweet ID as the Kafka key, so the same tweet always lands in the same "
         "partition. The topic is called 'tweets', has three partitions and runs in KRaft mode, without "
         "ZooKeeper.")

# ================================================================== 5. KAFKA + SPARK
s = new_slide(5, "Streaming workflow", "Apache Kafka → Spark Structured Streaming")
flow = [("Kafka", "topic tweets", BLUE), ("readStream", "earliest offsets", AMBER), ("Parse", "from_json + schema",
                                                                                     AMBER),
        ("Clean", "normalise text", AMBER), ("Score", "lexicon UDF", AMBER), ("Label", "+ ingested_at", AMBER),
        ("foreachBatch", "write sinks", TEAL)]
for i, (t, d, c_) in enumerate(flow):
    x = 0.6 + i * 1.52
    node(s, x, 1.65, 1.3, 1.0, t, d, fill=CARD2, accent=c_, tsize=13, ssize=10)
    if i < len(flow) - 1:
        arrow(s, x + 1.3, 2.15, x + 1.52, 2.15, width=1.75)
node(s, 11.55, 1.5, 1.2, 0.55, "HBase", None, accent="A78BFA", tsize=12)
node(s, 11.55, 2.25, 1.2, 0.55, "PostgreSQL", None, accent=SKY, tsize=12)
arrow(s, 11.02, 2.0, 11.55, 1.78, width=1.5)
arrow(s, 11.02, 2.3, 11.55, 2.52, width=1.5)
# micro-batch timeline
text(s, 0.6, 2.9, 10, 0.3, [[("Micro-batch timeline (trigger = 5 s, ≤ 2,000 offsets per trigger)",
                             {"color": MUTED, "size": 11})]])
for i in range(8):
    x = 0.6 + i * 1.52
    b = box(s, x, 3.22, 1.42, 0.42, fill=CARD if i % 2 else CARD2, line=LINE, radius=0.2)
    write(b, [[(f"batch {i + 11}" if i < 7 else "…", {"color": TXT, "size": 10})]], align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE, margins=(0.01, 0.01))
card(s, 0.6, 3.95, 5.9, 2.95, "Apache Kafka: the message broker", [
    "Distributed, durable message broker",
    "Receives and buffers incoming tweet messages",
    "Partitioned topic (3 partitions) enables parallel consumption",
    "Decouples the producer from the processing engine",
    "Two listeners: localhost:9092 (host) · kafka:29092 (containers)",
], accent=BLUE, size=14, spacing=8)
card(s, 6.85, 3.95, 5.9, 2.95, "Spark Structured Streaming (Scala)", [
    "Consumes the Kafka topic as an unbounded table",
    "Processes data in 5-second micro-batches",
    "Parses JSON; malformed records are counted and dropped",
    "Cleans text, computes score, assigns label",
    "Writes each batch to HBase and PostgreSQL via foreachBatch",
], accent=AMBER, size=14, spacing=8)
notes(s, "Kafka is the buffer between data arrival and processing: it stores messages durably in a partitioned "
         "topic, so the producer and Spark are fully decoupled and either can restart independently. It has two "
         "listeners, one for the Windows host and one for containers. Spark Structured Streaming treats the "
         "topic as an unbounded table. Every five seconds it takes the new offsets, at most 2,000 per trigger, "
         "parses the JSON with an explicit schema, cleans the text, scores and labels it, adds an ingestion "
         "timestamp and, in foreachBatch, writes the batch to both HBase and PostgreSQL.")

# ================================================================== 6. SENTIMENT METHOD
s = new_slide(6, "Sentiment analysis methodology", "Scala-native, VADER-style lexicon classifier")
card(s, 0.6, 1.6, 3.85, 3.55, "1 · Text cleaning", [
    "Lower-case conversion", "URL removal", "@mention removal", "Hashtag: drop '#', keep the word",
    "Squeeze repeats (soooo → soo)", "Whitespace normalisation",
], accent=BLUE, size=14, spacing=7)
card(s, 4.7, 1.6, 4.1, 3.55, "2 · Lexicon scoring rules", [
    ("Word valence ", "from VADER lexicon (7,520 words)"),
    ("Negation ", "(not, never, don't): × −0.74"),
    ("Intensifier / dampener ", "(very / slightly): ± 0.293"),
    ("'but' ", "clause: before × 0.5, after × 1.5"),
    ("'!' emphasis ", "+0.292 each, max 4"),
], accent=TEAL, size=14, spacing=8)
box(s, 9.05, 1.6, 3.7, 3.55, fill=CARD)
box(s, 9.05, 1.72, 0.06, 3.31, fill=AMBER, shape=MSO_SHAPE.RECTANGLE)
text(s, 9.25, 1.7, 3.4, 0.45, [[("3 · Compound score", {"bold": True, "color": WHITE, "size": 16})]])
text(s, 9.25, 2.3, 3.4, 1.0, [[("c = s / √(s² + 15)", {"bold": True, "color": AMBER, "size": 24,
                                                     "font": "Cambria Math"})]], align=PP_ALIGN.CENTER)
text(s, 9.25, 3.2, 3.4, 1.8, [[("s = sum of adjusted word valences", {"size": 12})],
                              [("c is normalised to the range ", {"size": 12}),
                               ("−1 … +1", {"bold": True, "color": WHITE, "size": 12})],
                              [("Example: “not good” → c < 0 → negative", {"size": 12, "color": TEAL2})]],
     color=TXT, spacing=6)
# threshold scale
text(s, 0.6, 5.35, 6, 0.3, [[("4 · Classification thresholds", {"bold": True, "color": WHITE, "size": 14})]])
sx, sw = 0.6, 12.15
box(s, sx, 5.85, sw * 0.475, 0.5, fill=NEG, shape=MSO_SHAPE.RECTANGLE)
box(s, sx + sw * 0.475, 5.85, sw * 0.05, 0.5, fill=NEU, shape=MSO_SHAPE.RECTANGLE)
box(s, sx + sw * 0.525, 5.85, sw * 0.475, 0.5, fill=POS, shape=MSO_SHAPE.RECTANGLE)
text(s, sx, 5.88, sw * 0.475, 0.45, [[("NEGATIVE   c ≤ −0.05", {"bold": True, "color": WHITE, "size": 13})]],
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, sx + sw * 0.525, 5.88, sw * 0.475, 0.45, [[("POSITIVE   c ≥ 0.05", {"bold": True, "color": WHITE,
                                                                          "size": 13})]],
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
for v, lbl in ((0.0, "−1"), (0.475, "−0.05"), (0.5, "0"), (0.525, "0.05"), (1.0, "+1")):
    text(s, sx + sw * v - 0.4, 6.38, 0.8, 0.3, [[(lbl, {"color": MUTED, "size": 10})]], align=PP_ALIGN.CENTER)
text(s, sx + sw * 0.5 - 1.3, 6.62, 2.6, 0.32, [[("NEUTRAL in between", {"bold": True, "color": NEU,
                                                                      "size": 11})]], align=PP_ALIGN.CENTER)
text(s, 7.6, 6.62, 5.15, 0.35, [[("Rule-based, lexicon-driven — not a trained ML model",
                                  {"italic": True, "color": AMBER, "size": 11})]], align=PP_ALIGN.RIGHT)
notes(s, "Sentiment is computed by a rule-based classifier we wrote in Scala, modelled on VADER; there is no "
         "trained model. First the text is cleaned: lower-cased, URLs and mentions removed, the hash sign "
         "dropped, repeated letters squeezed and whitespace normalised. Each word is looked up in the VADER "
         "lexicon of 7,520 words. Negation within three words flips and dampens the valence by minus 0.74, "
         "intensifiers and dampeners add or subtract 0.293, words after 'but' count 1.5 times and before it "
         "half, and exclamation marks add emphasis. The sum is normalised with s over root of s squared plus 15, "
         "giving a compound score from minus one to plus one. At or above 0.05 is positive, at or below minus "
         "0.05 negative, otherwise neutral. Six unit tests verify this logic.")

# ================================================================== 7. STORAGE
s = new_slide(7, "Storage layer", "Polyglot persistence: HBase + PostgreSQL")
card(s, 0.6, 1.6, 5.95, 3.6, "Apache HBase: operational NoSQL store", [
    "Column-family database (Bigtable model)",
    ("Table ", "sentiment:tweets · column family d"),
    ("Row key = tweet_id ", "→ replays overwrite, never duplicate"),
    "Stores every processed record: text, clean_text, score, label, timestamps",
    "Written from Spark with batched puts (500 per call)",
], accent="A78BFA", size=14, spacing=9)
card(s, 6.8, 1.6, 5.95, 3.6, "PostgreSQL: analytics database", [
    ("Table ", "processed_tweets (tweet_id PRIMARY KEY)"),
    "Batch → staging table → single transactional upsert",
    ("INSERT … ON CONFLICT (tweet_id) DO UPDATE ", "prevents duplicates"),
    ("Views: ", "sentiment_agg_minute, sentiment_summary, latest_tweets, label_comparison"),
    "Serves Power BI through DirectQuery",
], accent=SKY, size=14, spacing=9)
rows = [("", "HBase", "PostgreSQL"), ("Role", "Operational record store", "Analytical / reporting store"),
        ("Model", "NoSQL, key → column family", "Relational tables + SQL views"),
        ("Duplicate safety", "Idempotent puts on row key", "ON CONFLICT upsert"),
        ("Consumer", "Point look-ups by tweet_id", "Aggregates for the dashboard")]
tbl = s.shapes.add_table(len(rows), 3, Inches(0.6), Inches(5.4), Inches(12.15), Inches(1.55)).table
tbl.columns[0].width = Inches(2.35); tbl.columns[1].width = Inches(4.9); tbl.columns[2].width = Inches(4.9)
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        c_ = tbl.cell(i, j)
        c_.fill.solid(); c_.fill.fore_color.rgb = rgb(CARD2 if i == 0 else (CARD if i % 2 else BG2))
        c_.margin_top = c_.margin_bottom = Inches(0.02)
        write(c_, [[(v, {"bold": i == 0 or j == 0, "color": WHITE if (i == 0 or j == 0) else TXT,
                         "size": 11})]], anchor=MSO_ANCHOR.MIDDLE)
        tbl.rows[i].height = Inches(0.3)
notes(s, "We deliberately use two databases with different roles. HBase is the operational NoSQL store: a "
         "column-family database where every processed tweet is stored with tweet_id as the row key. Because a "
         "put with the same key overwrites, replays can never create duplicates. PostgreSQL is the analytical "
         "store: each micro-batch goes into a staging table and is merged with a single INSERT ON CONFLICT "
         "upsert, so there is exactly one row per tweet. SQL views such as sentiment_agg_minute provide "
         "per-minute aggregates, and Power BI reads PostgreSQL directly, which it cannot do with HBase.")

# ================================================================== 8. FAULT TOLERANCE & DEPLOYMENT
s = new_slide(8, "Fault tolerance and deployment", "Containerised, restart-safe, duplicate-free")
box(s, 0.6, 1.6, 5.9, 3.25, fill=BG2, line=LINE, dash=True, radius=0.04)
text(s, 0.75, 1.65, 5.6, 0.35, [[("Docker Compose  ·  network sentiment-net", {"bold": True, "color": WHITE,
                                                                             "size": 13})]])
ctrs = [("kafka", "apache/kafka:3.9.1", ":9092", BLUE), ("spark", "apache/spark:3.5.2", ":4040", AMBER),
        ("hbase", "harisekhon/hbase:2.1", ":16010", "A78BFA"), ("postgres", "postgres:16", ":5432", SKY)]
for i, (n_, img, port, c_) in enumerate(ctrs):
    x = 0.8 + (i % 2) * 2.85; y = 2.1 + (i // 2) * 1.2
    b = box(s, x, y, 2.65, 1.0, fill=CARD2, line=c_, line_w=1.25)
    write(b, [[(n_, {"bold": True, "color": WHITE, "size": 13}), (f"  {port}", {"color": MUTED, "size": 10})],
              [(img, {"color": TXT, "size": 10})],
              [("● health check" if n_ != "spark" else "● starts after deps are healthy", {"color": TEAL2, "size": 9.5})]], anchor=MSO_ANCHOR.MIDDLE, margins=(0.12, 0.04))
text(s, 0.75, 4.42, 5.7, 0.4, [[("+ kafka-init (creates topic) · .env credentials · named volumes",
                                 {"color": MUTED, "size": 10.5})]])
for i, (scr, d) in enumerate([("start.ps1", "ordered start-up with health waits"),
                              ("stop.ps1", "graceful stop · -Wipe for fresh demo"),
                              ("validate.ps1", "counts, labels, duplicates")]):
    y = 5.05 + i * 0.62
    b = box(s, 0.6, y, 1.75, 0.5, fill=CARD2, line=TEAL, radius=0.2)
    write(b, [[(scr, {"bold": True, "color": TEAL2, "size": 11, "font": "Consolas"})]], align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE, margins=(0.02, 0.0))
    text(s, 2.45, y + 0.06, 4.1, 0.4, [[(d, {"color": TXT, "size": 12})]])
# recovery flow
text(s, 6.85, 1.6, 5.9, 0.4, [[("How the pipeline recovers without duplicates", {"bold": True, "color": WHITE,
                                                                               "size": 15})]])
steps = [("Checkpoint", "Spark stores consumed Kafka offsets after every micro-batch"),
         ("Restart", "Job resumes from the last committed offset; nothing is skipped"),
         ("Re-execution", "A re-processed batch hits the same keys: HBase overwrites, PG upserts"),
         ("Result", "Exactly one record per tweet in both stores")]
for i, (t, d) in enumerate(steps):
    y = 2.1 + i * 0.95
    circ = box(s, 6.9, y + 0.07, 0.55, 0.55, fill=TEAL, shape=MSO_SHAPE.OVAL)
    write(circ, [[(str(i + 1), {"bold": True, "color": BG, "size": 15})]], align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE, margins=(0, 0))
    if i < 3:
        box(s, 7.16, y + 0.66, 0.03, 0.34, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)
    text(s, 7.6, y, 5.2, 0.85, [[(t, {"bold": True, "color": WHITE, "size": 13})],
                                [(d, {"color": TXT, "size": 12})]])
b = box(s, 6.85, 5.95, 5.9, 0.95, fill=CARD2, line=POS, line_w=1.25)
write(b, [[("Verified: ", {"bold": True, "color": POS, "size": 12}),
           ("10,020 messages (20 replayed) → 10,000 rows; Spark restart → 0 duplicates; HBase auto-restarted "
            "after host sleep with all 10,000 rows intact.", {"size": 12})]], color=TXT, anchor=MSO_ANCHOR.MIDDLE,
      margins=(0.15, 0.05))
notes(s, "Everything runs in Docker Compose: Kafka, Spark, HBase and PostgreSQL containers on one network, each "
         "with a health check, and dependants start only when their dependencies are healthy. PowerShell "
         "scripts automate start-up, shutdown and validation. Fault tolerance comes from two mechanisms "
         "working together. Spark checkpoints the Kafka offsets after each micro-batch, so a restarted job "
         "resumes exactly where it stopped. If a batch is re-executed, the writes are idempotent: HBase "
         "overwrites by row key and PostgreSQL upserts on tweet_id. We tested this: 10,020 messages including "
         "20 replays gave exactly 10,000 rows, a Spark restart produced zero duplicates, and after the laptop "
         "slept, the start script detected the failed HBase master and restarted it with no data lost.")

# ================================================================== 9. DASHBOARD
s = new_slide(9, "Visualisation", "Power BI live dashboard")
pic_w = 8.35
frame = box(s, 0.55, 1.55, pic_w + 0.1, pic_w * 762 / 1374 + 0.1, fill=LINE, radius=0.02)
s.shapes.add_picture(os.path.join(FIG, "fig8_dashboard.png"), Inches(0.6), Inches(1.6), Inches(pic_w))
text(s, 0.6, 6.35, pic_w, 0.5, [[("Actual dashboard after the 10,000-tweet replay (PostgreSQL, DirectQuery)",
                                  {"italic": True, "color": MUTED, "size": 10.5})]])
card(s, 9.2, 1.55, 3.55, 5.3, "Dashboard design", [
    ("DirectQuery ", "to PostgreSQL: no data copy"),
    ("Auto page refresh ", "every 5 s"),
    ("KPI cards: ", "total, positive, negative, neutral"),
    ("Donut: ", "sentiment distribution"),
    ("Line chart: ", "tweets per minute by label"),
    ("Gauge: ", "average score, −1 to +1"),
    ("Table: ", "latest processed tweets"),
], accent=AMBER, size=13.5, spacing=12)
notes(s, "This is our actual Power BI dashboard. It connects to PostgreSQL in DirectQuery mode, so every visual "
         "queries the database rather than an imported copy, and automatic page refresh re-runs the queries "
         "every five seconds. At the top are KPI cards for total, positive, negative and neutral tweets plus the "
         "average score. The donut shows the sentiment split, the line chart the per-minute trend from the "
         "sentiment_agg_minute view, the gauge the average score on a minus one to plus one scale, and the table "
         "the latest processed tweets. While the producer runs, these numbers climb every five seconds.")

# ================================================================== 10. RESULTS
s = new_slide(10, "Experimental results", "Sentiment distribution of 10,000 tweets")
cd = CategoryChartData()
cd.categories = ["Positive", "Negative", "Neutral"]
cd.add_series("Tweets", (4680, 2663, 2657))
gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(0.5), Inches(1.5), Inches(5.6), Inches(4.4), cd)
ch = gf.chart
ch.has_title = False
ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
ch.legend.font.color.rgb = rgb(TXT); ch.legend.font.size = Pt(12)
plot = ch.plots[0]
for pt, col in zip(plot.series[0].points, (POS, NEG, NEU)):
    pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(col)
    pt.format.line.color.rgb = rgb(BG)
plot.has_data_labels = True
dl = plot.data_labels
dl.number_format = '#,##0'; dl.number_format_is_linked = False
dl.show_value = True; dl.show_percentage = False
dl.font.size = Pt(13); dl.font.bold = True; dl.font.color.rgb = rgb(WHITE)
hole = plot._element.find(qn("c:holeSize"))
if hole is None:
    hole = etree.SubElement(plot._element, qn("c:holeSize"))
hole.set("val", "58")
text(s, 2.05, 3.25, 2.5, 0.9, [[("10,000", {"bold": True, "color": WHITE, "size": 24})],
                               [("tweets", {"color": MUTED, "size": 12})]], align=PP_ALIGN.CENTER)
# share bars
shares = [("Positive", 4680, 46.8, POS), ("Negative", 2663, 26.6, NEG), ("Neutral", 2657, 26.6, NEU)]
for i, (lbl, n_, pct, col) in enumerate(shares):
    y = 1.65 + i * 0.62
    text(s, 6.4, y, 1.4, 0.4, [[(lbl, {"bold": True, "color": WHITE, "size": 13})]])
    box(s, 7.8, y + 0.08, 3.4, 0.3, fill=CARD, radius=0.3)
    box(s, 7.8, y + 0.08, 3.4 * pct / 50.0 * 0.98 if pct < 50 else 3.4, 0.3, fill=col, radius=0.3)
    text(s, 11.3, y, 1.5, 0.4, [[(f"{n_:,}  ({pct}%)", {"color": TXT, "size": 12})]])
stat(s, 6.4, 3.65, 3.05, 1.15, "0.139", "average compound score", color=TEAL2, vsize=28)
stat(s, 9.7, 3.65, 3.05, 1.15, "71.7%", "polarity agreement*", color=AMBER, vsize=28)
b = box(s, 6.4, 5.0, 6.35, 1.9, fill=CARD2, line=AMBER, line_w=1.0)
write(b, [[("* Agreement, not accuracy. ", {"bold": True, "color": AMBER, "size": 12}),
           ("On the 7,343 tweets with a non-neutral prediction, the lexicon polarity matched the original "
            "two-class (emoticon) label in 5,268 cases.", {"size": 12})],
          [("Originally positive: 85.9% agree  ·  originally negative: 57.9% agree; negative tweets often express "
            "sentiment through context rather than clearly negative words.", {"size": 11, "color": MUTED})]],
      color=TXT, anchor=MSO_ANCHOR.MIDDLE, margins=(0.18, 0.08), spacing=6)
text(s, 0.6, 6.2, 5.5, 0.6, [[("Neutral ≈ 26.6%: many short tweets contain no lexicon words, so they score ≈ 0.",
                               {"color": MUTED, "size": 11, "italic": True})]])
notes(s, "These are the actual results for all 10,000 tweets. The classifier labelled 4,680 tweets positive, "
         "46.8 percent, 2,663 negative and 2,657 neutral, about 26.6 percent each, with an average compound "
         "score of 0.139, a slight positive skew. Many short tweets contain no lexicon words and score close to "
         "zero, which explains the large neutral share. To relate this to the dataset, on the 7,343 tweets "
         "with a non-neutral prediction, our polarity matched the original two-class label in 71.7 percent of "
         "cases. This is agreement with emoticon-based labels, not a three-class accuracy, because the dataset "
         "has no neutral class.")

# ================================================================== 11. PERFORMANCE & LIMITATIONS
s = new_slide(11, "Performance evaluation", "Measured performance and limitations")
mets = [("100 msg/s", "configured producer rate", SKY), ("≈ 92 /s", "sustained throughput", TEAL2),
        ("2.70 s", "mean end-to-end latency", TEAL2), ("459 rows", "mean micro-batch size", SKY),
        ("6 batches", "to drain a 10,000-message burst", SKY), ("0", "duplicates after replay & restart", POS),
        ("10,000", "records in HBase", "C4B5FD"), ("10,000", "records in PostgreSQL", SKY)]
for i, (v, l, c_) in enumerate(mets):
    x = 0.6 + (i % 2) * 3.55; y = 1.6 + (i // 2) * 1.2
    stat(s, x, y, 3.4, 1.08, v, l, color=c_, vsize=24, lsize=11.5)
text(s, 0.6, 6.45, 7, 0.3, [[("Producer 100 msg/s · trigger 5 s · median latency 2.59 s · max 9.73 s",
                                    {"color": MUTED, "size": 10, "italic": True})]])
card(s, 7.85, 1.6, 4.9, 4.98, "Limitations", [
    ("Simulated stream: ", "historical dataset replay, not a live X/Twitter feed"),
    ("Lexicon baseline: ", "English-oriented, rule-based classifier"),
    ("Context: ", "sarcasm and contextual sentiment are hard to detect"),
    ("Single machine: ", "single-node Kafka, Spark, HBase and PostgreSQL"),
    ("Language: ", "no multi-language support"),
], accent=NEG, size=14.5, spacing=16)
notes(s, "With the producer configured at 100 messages per second and a five-second trigger, Spark sustained "
         "about 92 tweets per second, with a mean micro-batch of 459 rows. The mean end-to-end latency, from "
         "producing a message to it being stored, was 2.70 seconds, which is consistent with waiting on "
         "average half a trigger interval. In a burst test of 10,000 messages sent at maximum speed, the bounded "
         "trigger drained the backlog in six micro-batches. Both stores held exactly 10,000 records with zero "
         "duplicates. The limitations: the stream is a replay, the classifier is an English lexicon baseline "
         "that struggles with sarcasm, everything runs on one machine, and there is no multi-language support.")

# ================================================================== 12. CONCLUSION
s = new_slide(12, "Conclusion", "Conclusion and future enhancements")
card(s, 0.6, 1.6, 5.75, 3.85, "What we achieved", [
    "Working end-to-end near-real-time pipeline: Kafka → Spark → HBase + PostgreSQL → Power BI",
    "10,000 tweets processed: identical counts in both stores, zero duplicates",
    "≈ 92 tweets/s with 2.70 s mean latency on a single laptop",
    "Fault-tolerant by design: checkpoints + idempotent writes",
    "Same components as production big data systems",
], accent=TEAL, size=14, spacing=12)
fut = [("Live data", "licensed X/Twitter API integration"), ("ML / transformers", "trained or BERT-style models"),
       ("Multilingual", "sentiment in more languages"), ("Scale-out", "multi-node Kafka, Spark, HBase"),
       ("Richer NLP", "topic extraction, named entities"), ("Operations", "monitoring, security, cloud")]
text(s, 6.65, 1.55, 6, 0.45, [[("Future enhancements", {"bold": True, "color": WHITE, "size": 16})]])
for i, (t, d) in enumerate(fut):
    x = 6.65 + (i % 2) * 3.08; y = 2.05 + (i // 2) * 1.15
    b = box(s, x, y, 2.95, 1.0, fill=CARD, line=BLUE if i % 2 else TEAL, line_w=1.0)
    write(b, [[(t, {"bold": True, "color": WHITE, "size": 13})], [(d, {"color": TXT, "size": 11})]],
          anchor=MSO_ANCHOR.MIDDLE, margins=(0.15, 0.04))
band = box(s, 0.6, 5.7, 12.15, 1.2, fill=CARD2, line=TEAL, line_w=1.5, radius=0.12)
write(band, [[("Thank You", {"bold": True, "color": WHITE, "size": 30}),
              ("     Questions?", {"bold": True, "color": TEAL2, "size": 26})]], align=PP_ALIGN.CENTER,
      anchor=MSO_ANCHOR.MIDDLE)
notes(s, "To conclude, we built and verified a complete near-real-time pipeline: Kafka ingestion, Spark "
         "Structured Streaming in Scala for processing, HBase and PostgreSQL for storage, and a live Power BI "
         "dashboard. It processed all 10,000 tweets with identical counts in both stores and no duplicates, at "
         "about 92 tweets per second and 2.7 seconds of latency, and it recovers safely from restarts. Future "
         "work includes a live X API, machine-learning or transformer models, multilingual support, multi-node "
         "deployment, topic and entity extraction, and production monitoring, security and cloud deployment. "
         "Thank you, we are happy to take questions.")

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides))
