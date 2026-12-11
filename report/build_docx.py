"""
Builds the course project report (SRM University-AP template) as a Word document:
    report/Course_Project_Report.docx
Layout follows the template: Book Antiqua 12, justified, 1.15 spacing, 2.54 cm margins, Arial bold
headings, right-aligned chapter titles, each section starting on an odd page, roman page numbers for
front matter and arabic for chapters. TOC / lists use Word fields (filled in by finalize_docx.ps1).
"""
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
OUT = os.path.join(HERE, "Course_Project_Report.docx")

BODY_FONT, HEAD_FONT = "Book Antiqua", "Arial"
TITLE = ("Real-Time Twitter Sentiment Analysis Pipeline using Apache Kafka, "
         "Spark Structured Streaming, HBase and Power BI")
STUDENTS = [("Sathwika Konatam", "AP23110011383"), ("Riteesha K", "AP23110011505"),
            ("RamyaShree Chitikela", "AP23110011395")]
MONTH_YEAR = "November, 2026"

doc = Document()
counters = {"Figure": 0, "Table": 0, "Equation": 0}


# ------------------------------------------------------------------ low-level helpers
def set_run_font(run, name=None, size=None, bold=None, italic=None, color=None):
    if name:
        run.font.name = name
        rpr = run._element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts"); rpr.append(rfonts)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(a), name)
    if size: run.font.size = Pt(size)
    if bold is not None: run.font.bold = bold
    if italic is not None: run.font.italic = italic
    if color: run.font.color.rgb = RGBColor.from_string(color)


def style_font(style, name, size, bold=False, color="000000"):
    style.font.name = name
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = False
    style.font.color.rgb = RGBColor.from_string(color)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts"); rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), name)
    for t in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(t)) is not None:
            del rfonts.attrib[qn(t)]


def add_field(par, instr, placeholder=""):
    def fld(t):
        r = OxmlElement("w:r"); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t)
        r.append(f); return r
    par._p.append(fld("begin"))
    r = OxmlElement("w:r"); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "; r.append(it); par._p.append(r)
    par._p.append(fld("separate"))
    run = par.add_run(placeholder)
    par._p.append(fld("end"))
    return run


def page_num_type(section, fmt, start=1):
    sp = section._sectPr
    old = sp.find(qn("w:pgNumType"))
    if old is not None:
        sp.remove(old)
    pg = OxmlElement("w:pgNumType"); pg.set(qn("w:fmt"), fmt); pg.set(qn("w:start"), str(start))
    cols = sp.find(qn("w:cols"))
    if cols is not None:
        cols.addprevious(pg)
    else:
        sp.append(pg)


def footer_page_number(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = add_field(p, "PAGE", "1")
    set_run_font(r, BODY_FONT, 11)


def new_section():
    s = doc.add_section(WD_SECTION.ODD_PAGE)
    # the new section inherits a copy of the previous sectPr: keep the number format but continue
    # numbering instead of restarting at 1
    pg = s._sectPr.find(qn("w:pgNumType"))
    if pg is not None and pg.get(qn("w:start")) is not None:
        del pg.attrib[qn("w:start")]
    return s


# ------------------------------------------------------------------ styles
st = doc.styles
normal = st["Normal"]
style_font(normal, BODY_FONT, 12)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.line_spacing = 1.15
normal.paragraph_format.space_after = Pt(6)

h1 = st["Heading 1"]; style_font(h1, HEAD_FONT, 20, True)
h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
h1.paragraph_format.space_before = Pt(36); h1.paragraph_format.space_after = Pt(30)
h2 = st["Heading 2"]; style_font(h2, HEAD_FONT, 13, True)
h2.paragraph_format.space_before = Pt(14); h2.paragraph_format.space_after = Pt(6)
h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
h3 = st["Heading 3"]; style_font(h3, HEAD_FONT, 12, True)
h3.paragraph_format.space_before = Pt(10); h3.paragraph_format.space_after = Pt(4)
h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
for h in (h1, h2, h3):
    h.paragraph_format.keep_with_next = True

front = st.add_style("Front Heading", WD_STYLE_TYPE.PARAGRAPH)
front.base_style = normal
style_font(front, HEAD_FONT, 18, True)
front.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
front.paragraph_format.space_before = Pt(24); front.paragraph_format.space_after = Pt(24)
front.paragraph_format.keep_with_next = True

cap = st["Caption"]; style_font(cap, BODY_FONT, 11, True)
cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
cap.paragraph_format.space_before = Pt(4); cap.paragraph_format.space_after = Pt(12)

eq = st.add_style("Equation", WD_STYLE_TYPE.PARAGRAPH)
eq.base_style = normal
eq.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
eq.paragraph_format.space_before = Pt(6); eq.paragraph_format.space_after = Pt(2)

cell_style = st.add_style("Table Text", WD_STYLE_TYPE.PARAGRAPH)
cell_style.base_style = normal
style_font(cell_style, BODY_FONT, 10)
cell_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
cell_style.paragraph_format.space_after = Pt(1); cell_style.paragraph_format.space_before = Pt(1)
cell_style.paragraph_format.line_spacing = 1.0

code_style = st.add_style("Code Block", WD_STYLE_TYPE.PARAGRAPH)
code_style.base_style = normal
style_font(code_style, "Consolas", 9)
code_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
code_style.paragraph_format.line_spacing = 1.0
code_style.paragraph_format.space_after = Pt(0)
code_style.paragraph_format.left_indent = Cm(0.5)

# A4, 2.54 cm margins
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Cm(2.54))


# ------------------------------------------------------------------ content helpers
def P(text="", bold_terms=(), style=None, align=None, space_after=None):
    """Paragraph; **text** segments become bold."""
    p = doc.add_paragraph(style=style)
    parts = text.split("**")
    for i, part in enumerate(parts):
        if part:
            r = p.add_run(part)
            if i % 2 == 1:
                r.bold = True
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def bullets(items):
    for it in items:
        p = P(it, style="List Bullet")
        p.paragraph_format.space_after = Pt(3)


def numbered(items):
    for it in items:
        p = P(it, style="List Number")
        p.paragraph_format.space_after = Pt(3)


def H1(t): return doc.add_paragraph(t, style="Heading 1")
def H2(t): return doc.add_paragraph(t, style="Heading 2")
def H3(t): return doc.add_paragraph(t, style="Heading 3")
def FH(t): return doc.add_paragraph(t, style="Front Heading")


def caption(kind, text):
    counters[kind] += 1
    p = doc.add_paragraph(style="Caption")
    p.add_run(f"{kind} ")
    add_field(p, f"SEQ {kind} \\* ARABIC", str(counters[kind]))
    p.add_run(f". {text}")
    return p


def figure(fname, text, width_cm=15.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(FIG, fname), width=Cm(width_cm))
    caption("Figure", text)


def set_cell_border(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders"); tcPr.append(borders)
    for edge, val in edges.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val.get("val", "single")); el.set(qn("w:sz"), str(val.get("sz", 8)))
        el.set(qn("w:color"), val.get("color", "000000")); el.set(qn("w:space"), "0")
        borders.append(el)


def shade(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_); tcPr.append(shd)


def table(text, headers, rows, widths=None, first_col_bold=False):
    c = caption("Table", text)
    c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for j, h in enumerate(headers):
        cell = t.rows[0].cells[j]
        cell.paragraphs[0].style = st["Table Text"]
        r = cell.paragraphs[0].add_run(h); r.bold = True
        shade(cell, "E7ECF3")
        set_cell_border(cell, top={"sz": 12}, bottom={"sz": 8})
    for i, row in enumerate(rows, start=1):
        for j, v in enumerate(row):
            cell = t.rows[i].cells[j]
            cell.paragraphs[0].style = st["Table Text"]
            parts = str(v).split("**")
            for k, part in enumerate(parts):
                if part:
                    r = cell.paragraphs[0].add_run(part)
                    if k % 2 == 1 or (first_col_bold and j == 0):
                        r.bold = True
            if i == len(rows):
                set_cell_border(cell, bottom={"sz": 12})
    if widths:
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Cm(w)
    # keep rows together, repeat header
    trPr = t.rows[0]._tr.get_or_add_trPr()
    hdr = OxmlElement("w:tblHeader"); hdr.set(qn("w:val"), "true"); trPr.append(hdr)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def equation(linear, text):
    p = doc.add_paragraph(style="Equation")
    r = p.add_run(linear)
    set_run_font(r, "Cambria Math", 12)
    caption("Equation", text).alignment = WD_ALIGN_PARAGRAPH.CENTER


def code(lines):
    for ln in lines:
        doc.add_paragraph(ln, style="Code Block")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# =================================================================== TITLE PAGE
def tline(text, size=11, bold=False, after=4, before=0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(after); p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.line_spacing = 1.15
    set_run_font(p.add_run(text), HEAD_FONT, size, bold)
    return p


tline(TITLE, 16, True, after=24, before=6)
tline("Project submitted to the")
tline("SRM University – AP, Andhra Pradesh")
tline("for the partial fulfillment of the requirements to award the degree of", after=16)
tline("Bachelor of Technology", bold=True)
tline("In")
tline("Computer Science and Engineering", bold=True)
tline("School of Engineering and Sciences", bold=True, after=16)
tline("Submitted by")
for name, reg in STUDENTS:
    tline(name, bold=True, after=0)
    tline(f"({reg})", bold=True, after=6)
lp = doc.add_paragraph(); lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
lp.paragraph_format.space_before = Pt(6); lp.paragraph_format.space_after = Pt(6)
lp.add_run().add_picture(os.path.join(FIG, "srm_logo.png"), width=Cm(3.6))
tline("Under the Guidance of")
tline("(Supervisor Name)", bold=True, after=20)
tline("SRM University–AP", bold=True, after=2)
tline("Neerukonda, Mangalagiri, Guntur", bold=True, after=2)
tline("Andhra Pradesh – 522 240", bold=True, after=2)
tline(MONTH_YEAR, bold=True, after=0)

# =================================================================== CERTIFICATE (page i)
s = new_section()
page_num_type(s, "lowerRoman", 1)
footer_page_number(s)
FH("Certificate")
P("Date: ____________", align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=30)
names = ", ".join(f"**{n} ({r})**" for n, r in STUDENTS[:-1]) + f" and **{STUDENTS[-1][0]} ({STUDENTS[-1][1]})**"
P(f"This is to certify that the work present in this Project entitled “**{TITLE}**” has been carried "
  f"out by {names} under my/our supervision. The work is genuine, original, and suitable for submission "
  f"to the SRM University – AP for the award of Bachelor of Technology in **School of Engineering and "
  f"Sciences**.")
for role in ("Supervisor", "Co-supervisor"):
    p = P(f"**{role}**"); p.paragraph_format.space_before = Pt(60); p.paragraph_format.space_after = Pt(24)
    for ln in ("(Signature)", "Prof. / Dr. [Name]", "Designation,", "Affiliation."):
        P(ln, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)

# =================================================================== ACKNOWLEDGEMENTS
new_section()
FH("Acknowledgements")
P("We express our sincere gratitude to our project supervisor, **(Supervisor Name)**, Department of "
  "Computer Science and Engineering, SRM University – AP, for the continuous guidance, encouragement and "
  "valuable suggestions provided throughout the course of this project.")
P("We thank the Head of the Department of Computer Science and Engineering and the faculty members of the "
  "School of Engineering and Sciences for providing the academic environment, resources and support that "
  "made this work possible.")
P("We are grateful to the open-source communities behind Apache Kafka, Apache Spark, Apache HBase and "
  "PostgreSQL, to the authors of the VADER sentiment lexicon, and to Stanford University for making the "
  "Sentiment140 dataset publicly available for research and education.")
P("Finally, we thank our families and friends for their constant support and motivation.")
p = P("Sathwika Konatam", align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=0); p.paragraph_format.space_before = Pt(36)
P("Riteesha K", align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=0)
P("RamyaShree Chitikela", align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=0)

# =================================================================== TABLE OF CONTENTS
new_section()
FH("Table of Contents")
add_field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\t "Front Heading,1"',
          "Right-click and choose Update Field to build the table of contents.")

# =================================================================== ABSTRACT
new_section()
FH("Abstract")
P("Public opinion on social media is produced continuously and in volumes that cannot be read manually. "
  "This project designs, implements and evaluates an end-to-end, near-real-time sentiment analytics "
  "pipeline built entirely from big data technologies. Ten thousand tweets from the Stanford Sentiment140 "
  "corpus (5,000 negative and 5,000 positive, sampled with a fixed seed) are replayed by a Python producer "
  "into **Apache Kafka** as a simulated live stream. A **Spark Structured Streaming** job written in "
  "**Scala** consumes the stream in five-second micro-batches, cleans each message, scores it with a "
  "Scala-native, VADER-style lexicon classifier that handles negation, intensifiers, contrastive "
  "conjunctions and exclamation emphasis, and assigns a positive, negative or neutral label from a "
  "normalised compound score in the range [-1, 1].")
P("Every processed record is written to two stores: **Apache HBase**, a column-family NoSQL database "
  "keyed by tweet identifier, and **PostgreSQL**, which serves as the analytics layer through an idempotent "
  "staging-table upsert and a set of aggregate views. A **Power BI** dashboard connected in DirectQuery "
  "mode with automatic page refresh presents key performance indicators, the sentiment split, a per-minute "
  "trend, the average sentiment score and the latest processed tweets. All services run as containers on "
  "a single Docker network and are orchestrated by PowerShell scripts with health checks.")
P("The pipeline processed all 10,000 tweets with identical row counts in HBase and PostgreSQL and zero "
  "duplicate records, including after replaying messages and restarting the streaming job. At a producer "
  "rate of 100 messages per second the system sustained about 92 tweets per second with a mean end-to-end "
  "latency of 2.70 s. The classifier labelled 46.8 % of tweets positive, 26.6 % negative and 26.6 % "
  "neutral; on tweets with a non-neutral prediction its polarity agreed with the original two-class labels "
  "in 71.7 % of cases. The work demonstrates a reproducible, fault-tolerant streaming architecture that "
  "runs on a single laptop yet uses the same components as production big data systems.")
p = P("**Keywords:** real-time analytics, sentiment analysis, Apache Kafka, Spark Structured Streaming, "
      "Apache HBase, PostgreSQL, Power BI, big data")
p.paragraph_format.space_before = Pt(12)

# =================================================================== STATEMENT OF CONTRIBUTIONS
new_section()
FH("Statement of Contributions")
P("The project was carried out jointly by the three team members. The principal responsibilities of each "
  "member are listed below; all members took part in testing, the final demonstration and the preparation "
  "of this report.")
P("**Sathwika Konatam (AP23110011383):** Overall system architecture, Docker Compose deployment of Kafka, "
  "HBase, PostgreSQL and Spark, the Kafka producer, start/stop/validation scripts and end-to-end "
  "integration testing.")
P("**Riteesha K (AP23110011505):** Spark Structured Streaming job in Scala, text cleaning and the "
  "lexicon-based sentiment classifier with unit tests, checkpointing and the HBase storage layer.")
P("**RamyaShree Chitikela (AP23110011395):** Dataset acquisition and sampling, PostgreSQL schema, upsert "
  "logic and aggregate views, validation queries, and the Power BI dashboard design and documentation.")

# =================================================================== ABBREVIATIONS
new_section()
FH("Abbreviations")
abbr = [("API", "Application Programming Interface"), ("BI", "Business Intelligence"),
        ("CSV", "Comma-Separated Values"), ("DAX", "Data Analysis Expressions"),
        ("ETL", "Extract, Transform, Load"), ("HDFS", "Hadoop Distributed File System"),
        ("JDBC", "Java Database Connectivity"), ("JDK", "Java Development Kit"),
        ("JSON", "JavaScript Object Notation"), ("JVM", "Java Virtual Machine"),
        ("KPI", "Key Performance Indicator"), ("KRaft", "Kafka Raft (ZooKeeper-less Kafka metadata mode)"),
        ("NLP", "Natural Language Processing"), ("NoSQL", "Not only SQL (non-relational database)"),
        ("RDBMS", "Relational Database Management System"), ("SQL", "Structured Query Language"),
        ("UDF", "User-Defined Function"), ("UI", "User Interface"), ("UTC", "Coordinated Universal Time"),
        ("VADER", "Valence Aware Dictionary and sEntiment Reasoner"), ("WSL", "Windows Subsystem for Linux"),
        ("ZK", "Apache ZooKeeper")]
t = doc.add_table(rows=len(abbr), cols=2)
for i, (a, b) in enumerate(abbr):
    for j, v in enumerate((a, b)):
        c = t.rows[i].cells[j]; c.width = Cm(3 if j == 0 else 12)
        c.paragraphs[0].style = st["Table Text"]
        r = c.paragraphs[0].add_run(v); r.font.size = Pt(12)
        if j == 0: r.bold = True

# =================================================================== LISTS
for title_, cls in (("List of Tables", "Table"), ("List of Figures", "Figure"), ("List of Equations", "Equation")):
    new_section()
    FH(title_)
    add_field(doc.add_paragraph(), f'TOC \\h \\z \\c "{cls}"', f"Right-click and choose Update Field ({cls}s).")

# =================================================================== 1. INTRODUCTION (page 1)
s = new_section()
page_num_type(s, "decimal", 1)
H1("1. Introduction")
H2("1.1 Background and Motivation")
P("Social media platforms such as X (formerly Twitter) generate a continuous stream of short, informal "
  "messages in which people express opinions about products, services, events and public figures. For "
  "businesses and public bodies this stream is a valuable, low-latency signal of public opinion, but its "
  "velocity and volume make manual reading impossible. Sentiment analysis, the automatic identification of "
  "the polarity of a piece of text, is the standard technique for turning such text into measurable "
  "indicators [8], [9].")
P("Doing sentiment analysis in real time is as much a data engineering problem as a language problem. "
  "Messages must be ingested reliably, processed as they arrive, stored for both operational and analytical "
  "access, and presented to decision makers with minimal delay. The big data ecosystem offers mature "
  "building blocks for each of these stages: distributed message brokers such as Apache Kafka [3], stream "
  "processors such as Apache Spark Structured Streaming [4], [5], wide-column NoSQL stores such as Apache "
  "HBase [6], [7], relational databases for reporting, and business intelligence tools for visualisation.")
P("This project combines these components into a working, reproducible pipeline. It is deliberately small "
  "enough to run on a single laptop, yet architecturally faithful to a production design, so that each "
  "big data concept (partitioned messaging, micro-batch stream processing, checkpoint-based fault tolerance, "
  "idempotent sinks and polyglot persistence) can be observed and verified directly.")
H2("1.2 Problem Statement")
P("The goal is to build a system that ingests tweet-style text as a stream, classifies the sentiment of "
  "each message as positive, negative or neutral in near real time, stores every processed record in both a "
  "NoSQL and an SQL database, and displays the results on a dashboard that updates automatically. Several "
  "practical obstacles had to be solved:")
bullets([
    "No free live X/Twitter feed is available, so a labelled historical corpus has to be replayed as a "
    "realistic stream.",
    "The Sentiment140 corpus contains only two classes (negative and positive) whereas the project requires "
    "three, so the neutral class has to be inferred.",
    "Kafka, Spark and HBase are designed for Linux clusters; running them reliably on a Windows 11 laptop "
    "requires containerisation and careful network configuration.",
    "Restarts or replays must not create duplicate records, and the dashboard must refresh without manual "
    "intervention.",
])
H2("1.3 Objectives")
numbered([
    "Prepare a reproducible, balanced 10,000-tweet sample of Sentiment140 with a stable schema.",
    "Publish the sample to an Apache Kafka topic as a simulated live stream with a configurable rate.",
    "Implement a Spark Structured Streaming job in Scala that parses, cleans and scores each message with a "
    "lexicon-based classifier and assigns a three-class label.",
    "Persist every processed record idempotently in Apache HBase and PostgreSQL.",
    "Provide per-minute aggregates and a Power BI dashboard with automatic refresh.",
    "Automate start-up, shutdown and validation, and verify correctness with measurable checks.",
])
H2("1.4 Scope of the Project")
P("The project covers the complete path from data source to dashboard on a single machine. Live X/Twitter "
  "API access, training a machine-learning model, multi-language support, multi-node clusters, cloud "
  "deployment and security hardening are outside the scope of this work and are discussed as future work "
  "in Chapter 5.")
H2("1.5 Organisation of the Report")
P("Chapter 2 describes the methodology: the architecture, technology stack, dataset preparation, ingestion, "
  "stream processing, the sentiment model, the storage layer, visualisation and deployment. Chapter 3 "
  "presents and discusses the experimental results. Chapter 4 gives the concluding remarks and Chapter 5 "
  "outlines future work.")

# =================================================================== 2. METHODOLOGY
new_section()
H1("2. Methodology")
H2("2.1 System Architecture")
P("The system is a linear streaming pipeline with two parallel sinks, shown in Figure 1. A Python producer "
  "on the Windows host reads the dataset and publishes one JSON message per tweet to Kafka. Spark reads the "
  "topic, transforms and scores each record, and writes every micro-batch to HBase and PostgreSQL. Power BI "
  "queries PostgreSQL directly. Kafka, Spark, HBase and PostgreSQL run as Docker containers on a "
  "user-defined bridge network called sentiment-net, so containers address each other by service name.")
figure("fig1_architecture.png", "Overall architecture of the real-time sentiment pipeline")
P("A key design decision is the separation of the two storage roles. HBase is the NoSQL persistence layer "
  "that keeps the full processed record keyed by tweet identifier, as a production system would for "
  "high-volume point look-ups. PostgreSQL is the reporting layer, because Power BI can query it directly in "
  "DirectQuery mode and SQL views make aggregates simple to express.")
H2("2.2 Technology Stack")
P("Table 1 lists the components and versions used. Spark 3.5.2 is paired with Scala 2.12 and the matching "
  "Kafka connector, because mismatched Spark, Scala and connector versions are the most common cause of "
  "build and run-time failures.")
table("Technology stack and versions", ["Layer", "Technology (version)", "Role in the pipeline"], [
    ["Source", "Sentiment140 (Stanford), 10,000-row sample", "Historical tweets replayed as a stream"],
    ["Ingestion", "Python 3.13, confluent-kafka 2.16", "Producer publishing JSON messages"],
    ["Message broker", "Apache Kafka 3.9.1 (KRaft mode)", "Durable, partitioned topic 'tweets'"],
    ["Stream processing", "Apache Spark 3.5.2 Structured Streaming, Scala 2.12.18", "Parse, clean, score, label, sink"],
    ["NoSQL store", "Apache HBase 2.1 (single node, embedded ZooKeeper)", "Persist every processed record"],
    ["Analytics store", "PostgreSQL 16, JDBC driver 42.7.4", "Records, staging table, aggregate views"],
    ["Visualisation", "Power BI Desktop (DirectQuery)", "KPIs, split, trend, latest tweets"],
    ["Build", "sbt 1.10.7, sbt-assembly 2.3.0, JDK 17", "Fat jar for spark-submit (122 MB)"],
    ["Runtime", "Docker Desktop 29.9 / Compose 5.7 on WSL2", "Containers on one network"],
    ["Host", "Windows 11, 15.4 GB RAM", "Development and demonstration machine"],
], widths=[3.0, 6.2, 6.6], first_col_bold=True)

H2("2.3 Dataset and Pre-processing")
P("Sentiment140 [1] contains 1.6 million tweets collected in 2009 whose labels were generated automatically "
  "from emoticons: 0 for negative and 4 for positive. The original training file is headerless, encoded in "
  "Latin-1 and has six columns (target, id, date, flag, user, text). The script download_dataset.py tries "
  "three sources in order: the Hugging Face copy, the original Stanford ZIP archive and a manually "
  "downloaded CSV. During this work the Hugging Face API returned an error and the script fell back to the "
  "Stanford archive automatically.")
H3("2.3.1 Sampling strategy")
P("To keep local development fast and the results reproducible, the script draws exactly 5,000 tweets from "
  "each class with a fixed random seed (random_state = 42), shuffles them, and saves the result as UTF-8 "
  "data/tweets.csv. The output schema is shown in Table 2. The original tweet identifier is kept as a stable "
  "primary key; if a source has no identifier, a deterministic row-based identifier is generated instead.")
table("Schema of the prepared dataset (data/tweets.csv)", ["Column", "Type", "Description"], [
    ["tweet_id", "text", "Stable unique identifier (original Twitter id)"],
    ["original_label", "integer", "0 = negative, 4 = positive (from the dataset)"],
    ["original_date", "text", "Original 2009 timestamp string"],
    ["user", "text", "Twitter username"],
    ["text", "text", "Tweet text, UTF-8"],
], widths=[3.6, 2.4, 9.8], first_col_bold=True)
H3("2.3.2 Label handling")
P("Because the corpus has no neutral class, the pipeline computes its own three-class label from the "
  "lexicon score (Section 2.5.2) and keeps the original label in a separate column for reference only. The "
  "comparison in Chapter 3 is therefore an agreement analysis, not an accuracy measurement against "
  "three-class ground truth.")

H2("2.4 Data Ingestion with Apache Kafka")
H3("2.4.1 Broker configuration")
P("Kafka runs as a single broker in KRaft mode, which removes the dependency on ZooKeeper for metadata. A "
  "common difficulty with containerised Kafka is that the broker advertises one address to all clients. The "
  "broker is therefore configured with two listeners: HOST, advertised as localhost:9092 for the producer "
  "running on Windows, and INTERNAL, advertised as kafka:29092 for containers such as Spark. A one-shot "
  "kafka-init container creates the topic tweets with three partitions and replication factor 1 once the "
  "broker health check passes.")
H3("2.4.2 Producer and message format")
P("The producer (producer/producer.py) reads the CSV and sends each row as a JSON message with the "
  "tweet_id as the message key, so that a given tweet always lands in the same partition. It adds a "
  "produced_at UTC timestamp, uses acks = all for durable delivery, counts delivery callbacks and flushes "
  "before exiting. The send rate (default 10 messages per second) and a row limit are configurable, which "
  "allows both slow live demonstrations and fast bulk replays. Table 3 lists the message fields.")
table("Kafka message format (value encoded as JSON, key = tweet_id)", ["Field", "Example", "Purpose"], [
    ["tweet_id", "\"1693237412\"", "Primary key in both stores; Kafka partition key"],
    ["original_label", "4", "Reference label from Sentiment140"],
    ["original_date", "\"Sun May 03 21:57:01 PDT 2009\"", "Original tweet time (kept, not used for trends)"],
    ["user", "\"brampitoyo\"", "Author"],
    ["text", "\"I love this phone! http://t.co/xyz\"", "Raw tweet text"],
    ["produced_at", "\"2026-11-15T11:56:01.123Z\"", "Time the message entered the pipeline"],
], widths=[3.2, 6.0, 6.6], first_col_bold=True)

H2("2.5 Stream Processing with Spark Structured Streaming")
P("The processing job (SentimentProcessor.scala) runs inside the official apache/spark:3.5.2 image with "
  "spark-submit in local mode, using a fat jar built with sbt-assembly. Running Spark in a Linux container "
  "avoids the winutils and HADOOP_HOME work-arounds that native Windows execution would require. The Spark "
  "libraries are marked as provided, while the Kafka connector, the PostgreSQL JDBC driver and the shaded "
  "HBase client are bundled in the jar. The processing steps applied to each micro-batch are shown in "
  "Figure 2.")
figure("fig2_processing.png", "Processing steps applied by the Spark job to every micro-batch")
P("The job subscribes to the topic from the earliest offset, limits each trigger to at most 2,000 offsets "
  "to keep batches bounded, and fires every five seconds. Messages are parsed with from_json against an "
  "explicit schema; records without a tweet identifier or text are counted as malformed, logged and "
  "dropped. Each record receives an ingested_at timestamp, which drives the trend chart, because the "
  "original 2009 dates would make a time-trend meaningless.")
H3("2.5.1 Text cleaning")
P("Cleaning is implemented as a pure Scala function so that it can be unit-tested without Spark. The text "
  "is lower-cased, common HTML entities (&amp;, &quot;, &lt;, &gt;) are decoded, URLs and @mentions are "
  "removed, the # symbol is dropped while the hashtag word is kept, runs of three or more identical "
  "characters are squeezed to two (for example, 'soooo' becomes 'soo'), and repeated whitespace is "
  "collapsed. The original text is preserved in a separate column.")
H3("2.5.2 Lexicon-based sentiment scoring")
P("Since no official VADER library exists for Scala, a VADER-style scorer was implemented natively using "
  "the VADER lexicon of Hutto and Gilbert [2] (7,520 entries, MIT licence) bundled as a resource file. Each "
  "token is looked up for a valence v between approximately -4 and +4, and the valence is adjusted by "
  "simple rules before summation. Intensifiers such as 'very' or 'extremely' immediately before a word "
  "increase its magnitude (Equation 1; the increment is scaled by 0.95 when the intensifier is two words "
  "away), while dampeners such as 'slightly' decrease it by the same constant.")
equation("v_i^′=v_i+sgn(v_i )⋅0.293", "Intensifier adjustment of a word valence")
P("A negation word (for example 'not', 'never', \"don't\") within the three preceding tokens flips and "
  "dampens the valence (Equation 2). When the contrastive conjunction 'but' is present, valences before it "
  "are multiplied by 0.5 and valences after it by 1.5, reflecting that the second clause usually carries "
  "the dominant sentiment.")
equation("v_i^″=-0.74⋅v_i^′", "Negation of a word valence")
P("The adjusted valences are summed and an emphasis term for exclamation marks (up to four) is added in "
  "the direction of the sum (Equation 3), where s₀ is the sum before emphasis and n! is the number of "
  "exclamation marks in the text.")
equation("s=∑_(i=1)^n▒v_i^″ +sgn(s_0 )⋅0.292⋅min(n_! ,4)", "Summed valence with exclamation emphasis")
P("The unbounded sum s is mapped to a compound score c in the open interval (-1, 1) with the VADER "
  "normalisation of Equation 4, where α = 15 approximates the maximum expected value of s².")
equation("c=s/√(s^2+α),  α=15", "Normalised compound sentiment score")
P("Finally, the label is assigned with the standard VADER thresholds: positive if c ≥ 0.05, negative if "
  "c ≤ -0.05, and neutral otherwise. The classifier is a lightweight, English-oriented baseline rather than "
  "a trained model; six unit tests (lexicon loading, cleaning, the three classes, negation, intensifiers "
  "and score range) pass before every build.")
H3("2.5.3 Micro-batch sinks and checkpointing")
P("Output is written with foreachBatch, which hands each micro-batch to custom code. Within a batch the "
  "records are de-duplicated by tweet_id, a per-label summary is printed to the log, and the batch is "
  "written first to HBase and then to PostgreSQL. A checkpoint directory mounted from the host stores the "
  "consumed Kafka offsets, so a restarted job resumes exactly where it stopped. Combined with idempotent "
  "writes in both sinks, this gives effectively exactly-once results even though a batch may be re-executed "
  "after a failure.")

H2("2.6 Storage Layer")
H3("2.6.1 Apache HBase (NoSQL)")
P("HBase runs as a single-node container (harisekhon/hbase:2.1) with an embedded ZooKeeper. The namespace "
  "sentiment and the table sentiment:tweets with one column family d are created by hbase/init.hbase, and "
  "the Spark job also creates them if they are missing. The row key is the tweet identifier, so a replayed "
  "tweet overwrites its earlier version instead of creating a duplicate. Writes use the shaded HBase client "
  "from foreachPartition with puts buffered in groups of 500. Because ZooKeeper hands out container host "
  "names, the HBase client is only used from inside the Docker network. The table design is shown in "
  "Table 4.")
table("HBase table design: sentiment:tweets", ["Element", "Value", "Notes"], [
    ["Row key", "tweet_id", "Idempotent: puts with the same key overwrite"],
    ["Column family", "d", "Single family, VERSIONS = 1"],
    ["Columns", "text, clean_text, score, label", "Original text, cleaned text, compound score, label"],
    ["", "original_label, user", "Reference label and author"],
    ["", "produced_at, ingested_at", "Pipeline timestamps (UTC)"],
], widths=[3.2, 5.6, 7.0], first_col_bold=True)
H3("2.6.2 PostgreSQL (analytics store)")
P("PostgreSQL holds the dashboard-ready table processed_tweets (Table 5), created by postgres/init.sql when "
  "the container is first started. For each micro-batch the job truncates a staging table, appends the "
  "batch to it through the Spark JDBC writer, and then executes a single transactional statement of the "
  "form INSERT … SELECT DISTINCT ON (tweet_id) … ON CONFLICT (tweet_id) DO UPDATE. This upsert guarantees "
  "one row per tweet regardless of replays or restarts. Four views are defined on top of the table: "
  "sentiment_agg_minute (counts and average score per minute and label, used for the trend), "
  "sentiment_summary, latest_tweets and label_comparison. Implementing the per-minute aggregate as a view "
  "avoids double counting after restarts.")
table("PostgreSQL table processed_tweets", ["Column", "Type", "Constraint / meaning"], [
    ["tweet_id", "TEXT", "PRIMARY KEY"],
    ["user_name", "TEXT", "Author"],
    ["original_text, clean_text", "TEXT", "Raw and cleaned text"],
    ["sentiment_score", "DOUBLE PRECISION", "Compound score c in (-1, 1)"],
    ["sentiment_label", "TEXT", "CHECK IN ('positive','negative','neutral')"],
    ["original_label", "SMALLINT", "0 or 4"],
    ["original_date", "TEXT", "Original 2009 date string"],
    ["produced_at", "TIMESTAMPTZ", "Producer timestamp"],
    ["ingested_at", "TIMESTAMPTZ", "NOT NULL, indexed; drives trends"],
], widths=[4.6, 3.6, 7.6], first_col_bold=True)

H2("2.7 Visualisation with Power BI")
P("Power BI Desktop connects to PostgreSQL at localhost:5432 in DirectQuery mode, so every visual queries "
  "the database instead of an imported copy, and automatic page refresh re-runs the queries every five "
  "seconds. DAX measures provide the totals per label (for example Positive = CALCULATE([Total Tweets], "
  "processed_tweets[sentiment_label] = \"positive\")) and the average score. The report page contains a "
  "header band, six KPI cards, a donut chart of the sentiment split, a line chart of tweets per minute by "
  "label, a gauge of the average score on a -1 to +1 scale and a table of the latest processed tweets. A "
  "consistent colour encoding (green positive, red negative, grey neutral) and a custom theme are applied. "
  "The report layout is generated reproducibly by a Python script that writes Power BI's enhanced report "
  "format, and cross-filtering from the table is disabled to avoid timestamp-precision filter mismatches.")

H2("2.8 Deployment and Automation")
P("A single docker-compose.yml file defines all services, health checks and start-up dependencies; "
  "credentials are read from a .env file that is excluded from version control. Table 6 summarises the "
  "services. The script start.ps1 starts Docker Desktop if needed, waits for every service to become "
  "healthy, creates the Kafka topic and the HBase table, starts the Spark job and waits until it reports "
  "that it is ready. stop.ps1 stops the job gracefully and, with the -Wipe switch, removes all data for a "
  "fresh demonstration, and validate.ps1 runs the verification queries against both stores.")
table("Docker services, addresses and health checks", ["Service", "Image", "Host address", "Health check"], [
    ["kafka", "apache/kafka:3.9.1", "localhost:9092", "kafka-broker-api-versions"],
    ["kafka-init", "apache/kafka:3.9.1", "–", "One-shot topic creation"],
    ["postgres", "postgres:16", "localhost:5432", "pg_isready"],
    ["hbase", "harisekhon/hbase:2.1", "localhost:16010 (UI)", "HBase shell 'status'"],
    ["spark", "apache/spark:3.5.2", "localhost:4040 (UI)", "Waits for the services above"],
], widths=[2.6, 4.2, 4.2, 4.8], first_col_bold=True)

H2("2.9 Engineering Challenges and Solutions")
P("Table 7 summarises the main practical problems encountered and the solutions adopted.")
table("Problems encountered and solutions adopted", ["Problem", "Solution"], [
    ["No free live X/Twitter feed", "Replay labelled Sentiment140 through Kafka; stated as a simulated stream"],
    ["Only two labels in the dataset", "Infer neutral from the compound score (±0.05); keep original label separately"],
    ["Headerless Latin-1 file, 1.6 M rows", "Normalise schema, sample 5,000 per class with seed 42, save UTF-8"],
    ["Spark on Windows needs winutils", "Run Spark in the apache/spark Docker image with a fat jar"],
    ["Kafka advertises one address", "Two listeners: localhost:9092 (host) and kafka:29092 (containers)"],
    ["HBase returns container host names", "Use the HBase client only inside the Docker network"],
    ["No VADER library for Scala", "Native Scala scorer with the bundled VADER lexicon"],
    ["Duplicates after restarts or replays", "Checkpoints + PostgreSQL ON CONFLICT upsert + HBase row-key puts"],
    ["2009 dates useless for trends", "Add ingested_at; keep original_date in its own column"],
    ["Power BI cannot read HBase / is not live", "PostgreSQL as reporting layer, DirectQuery + page refresh"],
    ["HBase master aborted after host sleep", "start.ps1 detects the unhealthy state and restarts HBase"],
    ["Host JDK 25 unsupported by sbt/Scala 2.12", "Portable JDK 17 used only for building the jar"],
], widths=[6.0, 9.8])

# =================================================================== 3. DISCUSSION
new_section()
H1("3. Discussion")
H2("3.1 Experimental Setup")
P("All experiments were run on a Windows 11 laptop with 15.4 GB of RAM using Docker Desktop with the WSL2 "
  "back end. The pipeline was started from an empty state (stop.ps1 -Wipe followed by start.ps1), and the "
  "full 10,000-tweet sample was replayed at 100 messages per second; additional runs at maximum speed and "
  "with deliberately replayed messages were used to test throughput limits and idempotency. All figures and "
  "tables in this chapter come from the PostgreSQL views and the Spark job logs of these runs.")
H2("3.2 Functional Verification")
P("Every requirement was verified with a command whose output proves the result, as summarised in "
  "Table 8.")
table("Verification checks and observed results", ["Check", "Evidence", "Result"], [
    ["Dataset", "download_dataset.py output", "10,000 rows; 5,000 per class"],
    ["Kafka topic", "kafka-topics --describe", "tweets, 3 partitions, RF 1"],
    ["Producer", "Delivery report", "10,000 sent, 10,000 delivered, 0 errors"],
    ["Spark scoring", "Job log per micro-batch", "Rows with score and label"],
    ["Unit tests", "sbt test", "6 passed, 0 failed"],
    ["HBase", "count 'sentiment:tweets'", "10,000 rows"],
    ["PostgreSQL total", "SELECT COUNT(*)", "10,000 rows"],
    ["Labels present", "GROUP BY sentiment_label", "positive, negative, neutral"],
    ["Duplicates", "COUNT(*) - COUNT(DISTINCT tweet_id)", "0 (also after replay and restart)"],
    ["Trend data", "sentiment_agg_minute", "Rows per minute and label"],
    ["Dashboard", "Power BI with producer running", "KPIs and charts update on refresh"],
], widths=[3.4, 6.0, 6.4], first_col_bold=True)
H2("3.3 Sentiment Distribution")
P("Figure 3 and Table 9 show the labels assigned by the classifier. Almost half of the tweets (46.8 %) were "
  "labelled positive, while negative and neutral tweets each account for about 26.6 %, even though the "
  "sample contains equal numbers of originally positive and negative tweets. The mean compound score of "
  "the positive class (0.552) is slightly larger in magnitude than that of the negative class (-0.448), and "
  "the overall average score of 0.139 shown on the dashboard reflects this positive skew.")
figure("fig3_labels.png", "Distribution of sentiment labels assigned by the lexicon classifier", 12.5)
table("Sentiment label statistics (10,000 tweets)", ["Label", "Count", "Share", "Mean score", "Min", "Max"], [
    ["Positive", "4,680", "46.8 %", "0.552", "0.052", "0.979"],
    ["Negative", "2,663", "26.6 %", "-0.448", "-0.976", "-0.052"],
    ["Neutral", "2,657", "26.6 %", "0.000", "-0.050", "0.048"],
    ["**Total**", "**10,000**", "**100 %**", "**0.139**", "", ""],
], widths=[3.0, 2.4, 2.4, 2.8, 2.6, 2.6], first_col_bold=True)
H2("3.4 Distribution of Compound Scores")
P("Figure 4 shows the histogram of compound scores. The distribution is bimodal with a large spike around "
  "zero: 2,657 tweets contain no word from the lexicon, or words whose valences cancel, and therefore "
  "receive a score close to zero. This is a known property of lexicon methods on short, informal text that "
  "often contains slang, misspellings or only neutral words. Among scored tweets, positive scores cluster "
  "between 0.4 and 0.8, while negative scores are spread more evenly between -0.6 and -0.2.")
figure("fig4_scores.png", "Histogram of compound sentiment scores", 14.5)
H2("3.5 Agreement with the Original Labels")
P("Figure 5 and Table 10 compare the lexicon labels with the original emoticon-derived labels. On tweets "
  "originally labelled positive, the classifier agrees in 3,116 of 3,627 non-neutral predictions (85.9 %). "
  "On tweets originally labelled negative, agreement is lower at 2,152 of 3,716 (57.9 %), because many "
  "negative tweets express sadness or frustration through context rather than through clearly negative "
  "words, and some contain positive words used sarcastically. Overall, polarity agrees in 5,268 of the "
  "7,343 tweets with a non-neutral prediction (71.7 %). Because the original labels are two-class and were "
  "generated automatically, these figures indicate agreement and are not an accuracy measure.")
figure("fig5_comparison.png", "Lexicon label compared with the original two-class label", 14.5)
table("Cross-tabulation of original label and lexicon label", ["Original label", "Negative", "Neutral",
                                                                 "Positive", "Total"], [
    ["0 (negative)", "**2,152**", "1,284", "1,564", "5,000"],
    ["4 (positive)", "511", "1,373", "**3,116**", "5,000"],
    ["Total", "2,663", "2,657", "4,680", "10,000"],
], widths=[3.6, 3.0, 3.0, 3.0, 3.0], first_col_bold=True)
H2("3.6 Streaming Performance")
P("With the producer sending 100 messages per second and a five-second trigger, the Spark job processed "
  "steady micro-batches of 446 to 466 rows (mean 459), as shown in Figure 6, which corresponds to about "
  "92 tweets per second written to both stores. The last batch is smaller because the producer finished. "
  "The end-to-end latency, measured per record as ingested_at minus produced_at, is summarised in "
  "Table 11. A mean of 2.70 s is consistent with a five-second trigger, since a record waits on average "
  "half a trigger interval before its batch starts. When the full sample was produced at maximum speed "
  "(10,000 messages in 0.7 s), the bounded trigger size of 2,000 offsets allowed the job to drain the "
  "backlog in six micro-batches without errors.")
figure("fig6_batches.png", "Rows processed per micro-batch at a producer rate of 100 msg/s", 14.5)
table("Streaming performance measurements", ["Metric", "Value"], [
    ["Producer rate (configured)", "100 messages/s (10,000 messages in 109.3 s)"],
    ["Trigger interval / max offsets per trigger", "5 s / 2,000"],
    ["Rows per micro-batch (steady state)", "446 – 466 (mean 459)"],
    ["Sustained processing throughput", "≈ 92 tweets/s into HBase and PostgreSQL"],
    ["End-to-end latency: mean / median / max", "2.70 s / 2.59 s / 9.73 s"],
    ["Burst test (maximum producer speed)", "10,000 messages drained in 6 micro-batches"],
], widths=[7.4, 8.4], first_col_bold=True)
P("The per-minute view sentiment_agg_minute, plotted in Figure 7, shows how the replay was spread over three "
  "clock minutes; the label proportions stay stable from minute to minute, which is expected because the "
  "dataset was shuffled before replay.")
figure("fig7_minute.png", "Tweets processed per minute by sentiment label (sentiment_agg_minute view)", 14.0)
H2("3.7 Fault Tolerance and Idempotency")
P("Three scenarios were tested. First, 20 test tweets were sent and later replayed as part of the full "
  "run, giving 10,020 Kafka messages for 10,000 distinct tweets; both stores contained exactly 10,000 rows. "
  "Second, the Spark container was restarted after processing: the job resumed from its checkpoint without "
  "reprocessing old offsets and the duplicate check still returned zero. Third, after the host computer "
  "had been asleep for about 20 minutes, the HBase master aborted because its ZooKeeper session expired; "
  "start.ps1 detected the unhealthy state, restarted HBase, and all 10,000 rows were still present. These "
  "results confirm that the combination of checkpoints, upserts and row-key puts makes the pipeline safe "
  "to restart.")
H2("3.8 Dashboard")
P("Figure 8 shows the Power BI dashboard after the full replay. The KPI cards report 10,000 tweets, of "
  "which 4,680 are positive, 2,663 negative and 2,657 neutral, with an average score of 0.139. The donut "
  "chart shows the sentiment split, the line chart the per-minute trend, the gauge the average score on a "
  "-1 to +1 scale, and the table the most recently processed tweets. While the producer is running, the "
  "values update every five seconds through DirectQuery and automatic page refresh.")
figure("fig8_dashboard.png", "Power BI dashboard connected to PostgreSQL in DirectQuery mode")
H2("3.9 Limitations")
bullets([
    "The stream is simulated by replaying a historical 2009 dataset; it is not live X/Twitter data.",
    "Kafka, Spark, HBase and PostgreSQL each run as a single node; the deployment is not highly available "
    "or production-hardened.",
    "The lexicon classifier is English-only, cannot interpret sarcasm or context, misses slang and "
    "misspellings, and its neutral class is inferred from the score.",
    "The original labels are two-class and were generated automatically from emoticons, so they are not a "
    "perfect ground truth.",
    "Power BI DirectQuery with page refresh updates at a fixed interval rather than continuously, and the "
    "dashboard reads PostgreSQL only; HBase is not connected to it.",
])

# =================================================================== 4. CONCLUDING REMARKS
new_section()
H1("4. Concluding Remarks")
P("This project designed and implemented a complete, near-real-time sentiment analytics pipeline using "
  "Apache Kafka, Spark Structured Streaming in Scala, Apache HBase, PostgreSQL and Power BI, deployed as "
  "containers on a single machine. A balanced 10,000-tweet sample of Sentiment140 was replayed as a live "
  "stream, scored with a native Scala implementation of a VADER-style lexicon classifier, and stored "
  "idempotently in both a NoSQL and a relational database.")
P("The evaluation showed that the system meets all of its objectives. Both stores contained exactly 10,000 "
  "records with no duplicates, including after message replays, job restarts and an HBase failure caused by "
  "host sleep. At 100 messages per second the pipeline sustained about 92 tweets per second with a mean "
  "end-to-end latency of 2.70 s, and it absorbed a burst of 10,000 messages in six micro-batches. The "
  "Power BI dashboard presents the results with a five-second refresh.")
P("The lexicon classifier labelled 46.8 % of tweets positive, 26.6 % negative and 26.6 % neutral, and "
  "agreed with the original polarity in 71.7 % of tweets with a non-neutral prediction. Its tendency to "
  "under-detect negative sentiment and to assign many short tweets a neutral score illustrates the "
  "trade-off of a transparent, training-free baseline. Beyond the specific results, the project shows how "
  "partitioned messaging, micro-batch processing, checkpointing, idempotent sinks and polyglot persistence "
  "work together in a practical big data system, and it provides a reproducible foundation that can be "
  "scaled out without changing the application code.")

# =================================================================== 5. FUTURE WORK
new_section()
H1("5. Future Work")
bullets([
    "**Live data sources:** connect a licensed X/Twitter API or a public news feed so that the pipeline "
    "processes genuinely live text.",
    "**Machine-learning models:** replace or complement the lexicon baseline with a trained classifier, "
    "for example Spark MLlib logistic regression or a transformer model such as a fine-tuned BERT variant "
    "served alongside the stream, and evaluate it on a manually labelled three-class test set.",
    "**Multi-language support:** add language detection and language-specific lexicons or models.",
    "**Scalability:** deploy Kafka, Spark and HBase as multi-node clusters on Kubernetes or a cloud service "
    "and measure throughput as nodes are added.",
    "**Richer analytics:** add topic and hashtag extraction, named-entity recognition and windowed "
    "aggregations computed in Spark itself, and expose HBase data through a REST service.",
    "**Operations:** add CI/CD, monitoring and alerting (for example Prometheus and Grafana), security "
    "(TLS and authentication on Kafka and the databases), and publish the dashboard to the Power BI Service "
    "with streaming datasets for second-by-second updates.",
])

# =================================================================== REFERENCES
new_section()
H1("References")
refs = [
    "Go, A., Bhayani, R. and Huang, L., 2009. Twitter Sentiment Classification using Distant Supervision. "
    "CS224N Project Report, Stanford University, pp. 1–12.",
    "Hutto, C.J. and Gilbert, E., 2014. VADER: A Parsimonious Rule-Based Model for Sentiment Analysis of "
    "Social Media Text. Proceedings of the International AAAI Conference on Web and Social Media, 8(1), "
    "pp. 216–225. https://doi.org/10.1609/icwsm.v8i1.14550",
    "Kreps, J., Narkhede, N. and Rao, J., 2011. Kafka: A Distributed Messaging System for Log Processing. "
    "Proceedings of the NetDB Workshop, Athens, Greece, pp. 1–7.",
    "Zaharia, M. et al., 2016. Apache Spark: A Unified Engine for Big Data Processing. Communications of the "
    "ACM, 59(11), pp. 56–65. https://doi.org/10.1145/2934664",
    "Armbrust, M. et al., 2018. Structured Streaming: A Declarative API for Real-Time Applications in Apache "
    "Spark. Proceedings of the 2018 ACM SIGMOD International Conference on Management of Data, "
    "pp. 601–613. https://doi.org/10.1145/3183713.3190664",
    "Chang, F. et al., 2008. Bigtable: A Distributed Storage System for Structured Data. ACM Transactions on "
    "Computer Systems, 26(2), pp. 1–26. https://doi.org/10.1145/1365815.1365816",
    "George, L., 2011. HBase: The Definitive Guide. O'Reilly Media, Sebastopol, CA.",
    "Pang, B. and Lee, L., 2008. Opinion Mining and Sentiment Analysis. Foundations and Trends in "
    "Information Retrieval, 2(1–2), pp. 1–135. https://doi.org/10.1561/1500000011",
    "Liu, B., 2012. Sentiment Analysis and Opinion Mining. Synthesis Lectures on Human Language "
    "Technologies, 5(1), pp. 1–167. Morgan & Claypool.",
    "Hunt, P., Konar, M., Junqueira, F.P. and Reed, B., 2010. ZooKeeper: Wait-free Coordination for "
    "Internet-scale Systems. Proceedings of the USENIX Annual Technical Conference, pp. 145–158.",
    "Apache Software Foundation, 2024. Structured Streaming Programming Guide (Spark 3.5.2). "
    "https://spark.apache.org/docs/3.5.2/structured-streaming-programming-guide.html",
    "Microsoft, 2025. Automatic page refresh in Power BI and DirectQuery in Power BI Desktop. Microsoft "
    "Learn documentation. https://learn.microsoft.com/power-bi/",
]
for i, r in enumerate(refs, 1):
    p = P(f"{i}. {r}", align=WD_ALIGN_PARAGRAPH.LEFT)
    p.paragraph_format.left_indent = Cm(0.75); p.paragraph_format.first_line_indent = Cm(-0.75)


doc.save(OUT)
print("saved", OUT, counters)
