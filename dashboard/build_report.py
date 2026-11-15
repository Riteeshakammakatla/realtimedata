"""
Rewrites the report layer of SentimentDashboard.pbix (PBIR format) with a professional layout + theme.
The data model (connection, tables, measures) is left untouched.

    python dashboard/build_report.py            # reads SentimentDashboard.pbix, writes it in place
Requires Power BI Desktop to be CLOSED. A backup is kept as SentimentDashboard.backup.pbix.
"""
import json
import os
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PBIX = os.path.join(HERE, "SentimentDashboard.pbix")
BACKUP = os.path.join(HERE, "SentimentDashboard.backup.pbix")

T = "public processed_tweets"
A = "public sentiment_agg_minute"
PAGE = "fca5ab570605d6ae09b4"
W, H = 1280, 720

NAVY, INK, MUTED, BORDER, BG = "#1B2A41", "#1F2933", "#5F6B7A", "#E3E8EF", "#F3F5F8"
POS, NEG, NEU, ACCENT = "#2E9E5B", "#D64545", "#8A94A6", "#2F6FB0"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"


# ---------- tiny helpers for PBIR expressions ----------
def L(v):
    return {"expr": {"Literal": {"Value": v}}}


def S(s):  # string literal
    return L("'" + s.replace("'", "''") + "'")


def C(hex_):
    return {"solid": {"color": S(hex_)}}


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": T}}, "Property": prop}}


def agg(entity, prop, fn):
    return {"Aggregation": {"Expression": col(entity, prop), "Function": fn}}


def proj(field, ref, display=None, active=None):
    p = {"field": field, "queryRef": ref, "nativeQueryRef": display or ref.split(".")[-1]}
    if display:
        p["displayName"] = display
    if active is not None:
        p["active"] = active
    return p


def title(text, show=True):
    return [{"properties": {"show": L("true" if show else "false"), "text": S(text),
                            "fontColor": C(INK), "fontSize": L("12D"), "bold": L("true"),
                            "fontFamily": S("Segoe UI Semibold")}}]


def container(text=None, accent=None, pad=True):
    o = {
        "title": title(text) if text else title("", show=False),
        "subTitle": [{"properties": {"show": L("false")}}],
        "background": [{"properties": {"show": L("true"), "color": C("#FFFFFF"), "transparency": L("0D")}}],
        "border": [{"properties": {"show": L("true"), "color": C(accent or BORDER), "radius": L("10D"),
                                   "width": L("1D")}}],
        "dropShadow": [{"properties": {"show": L("true"), "color": C("#000000"), "transparency": L("92D"),
                                       "position": S("Outer"), "preset": S("Custom"), "shadowBlur": L("8D"),
                                       "shadowDistance": L("2D"), "angle": L("90D")}}],
    }
    if pad:
        o["padding"] = [{"properties": {"top": L("8D"), "bottom": L("8D"), "left": L("12D"), "right": L("12D")}}]
    return o


def label_selector(entity, value):
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col(entity, "sentiment_label"),
                                                 "Right": {"Literal": {"Value": f"'{value}'"}}}}}]}


def label_colors(entity):
    return [{"properties": {"fill": C(c)}, "selector": label_selector(entity, v)}
            for v, c in (("positive", POS), ("negative", NEG), ("neutral", NEU))]


def visual(name, x, y, w, h, z, body, vco):
    return {
        "$schema": f"{SCHEMA}/visualContainer/2.14.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {**body, "visualContainerObjects": vco, "drillFilterOtherVisuals": True},
    }


# ---------- layout ----------
M, G = 16, 12                     # outer margin, gap
HEADER_H = 76
KPI_Y, KPI_H = HEADER_H + M, 104
MID_Y = KPI_Y + KPI_H + G
MID_H = 244
BOT_Y = MID_Y + MID_H + G
BOT_H = H - BOT_Y - M
LEFT_W = 400
RIGHT_X = M + LEFT_W + G
RIGHT_W = W - RIGHT_X - M

visuals = []

# Header band (textbox)
visuals.append({
    "$schema": f"{SCHEMA}/visualContainer/2.14.0/schema.json",
    "name": "hdr000000000000000001",
    "position": {"x": 0, "y": 0, "z": 0, "height": HEADER_H, "width": W, "tabOrder": 0},
    "visual": {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": "Real-Time Twitter Sentiment",
                           "textStyle": {"fontWeight": "bold", "fontSize": "18pt", "color": "#FFFFFF",
                                         "fontFamily": "Segoe UI Semibold"}}]},
            {"textRuns": [{"value": "Kafka  →  Spark Structured Streaming  →  PostgreSQL / HBase   "
                                    "·   Sentiment140 replay   ·   DirectQuery, auto-refresh",
                           "textStyle": {"fontSize": "10pt", "color": "#B8C4D6"}}]},
        ]}}]},
        "visualContainerObjects": {
            "background": [{"properties": {"show": L("true"), "color": C(NAVY), "transparency": L("0D")}}],
            "border": [{"properties": {"show": L("false")}}],
            "padding": [{"properties": {"top": L("10D"), "bottom": L("4D"), "left": L("20D")}}],
        },
    },
})

# KPI cards (classic card visual)
kpis = [
    ("kpi0000000000000total", meas("Total Tweets"), f"{T}.Total Tweets", "Total tweets", NAVY, "28D", None),
    ("kpi000000000000000pos", meas("Positive"), f"{T}.Positive", "Positive", POS, "28D", None),
    ("kpi000000000000000neg", meas("Negative"), f"{T}.Negative", "Negative", NEG, "28D", None),
    ("kpi000000000000000neu", meas("Neutral"), f"{T}.Neutral", "Neutral", NEU, "28D", None),
    ("kpi000000000000000avg", meas("Avg Sentiment Score"), f"{T}.Avg Sentiment Score", "Avg sentiment score",
     ACCENT, "28D", "3L"),
    ("kpi00000000000000last", agg(T, "ingested_at", 4), f"Max({T}.ingested_at)", "Last processed",
     MUTED, "14D", None),
]
kw = (W - 2 * M - (len(kpis) - 1) * G) // len(kpis)
for i, (name, field, ref, disp, color, size, prec) in enumerate(kpis):
    lab = {"color": C(color), "fontSize": L(size), "labelDisplayUnits": L("1D"), "fontFamily": S("Segoe UI Semibold")}
    if prec:
        lab["labelPrecision"] = L(prec)
    body = {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [proj(field, ref, disp)]}}},
        "objects": {
            "labels": [{"properties": lab}],
            "categoryLabels": [{"properties": {"show": L("true"), "color": C(MUTED), "fontSize": L("10D")}}],
        },
    }
    vco = container(None, None)
    vco["border"] = [{"properties": {"show": L("true"), "color": C(BORDER), "radius": L("10D"), "width": L("1D")}}]
    # coloured accent strip on the left via a thin shape would need another visual; use top-coloured border instead
    vco["border"][0]["properties"]["color"] = C(color)
    visuals.append(visual(name, M + i * (kw + G), KPI_Y, kw, KPI_H, 10 + i, body, vco))

# Donut: sentiment split
visuals.append(visual(
    "donut000000000000split", M, MID_Y, LEFT_W, MID_H, 20,
    {
        "visualType": "donutChart",
        "query": {"queryState": {
            "Category": {"projections": [proj(col(T, "sentiment_label"), f"{T}.sentiment_label", "Sentiment",
                                              active=True)]},
            "Y": {"projections": [proj(meas("Total Tweets"), f"{T}.Total Tweets", "Tweets")]},
        }},
        "objects": {
            "dataPoint": label_colors(T),
            "legend": [{"properties": {"show": L("true"), "position": S("Right"), "fontSize": L("10D"),
                                       "showTitle": L("false")}}],
            "labels": [{"properties": {"show": L("true"), "fontSize": L("10D"), "color": C(INK)}}],
        },
    },
    container("Sentiment split"),
))

# Line chart: trend per minute
visuals.append(visual(
    "trend000000000000minute", RIGHT_X, MID_Y, RIGHT_W, MID_H, 21,
    {
        "visualType": "lineChart",
        "query": {"queryState": {
            "Category": {"projections": [proj(col(A, "window_start"), f"{A}.window_start", "Minute",
                                              active=True)]},
            "Series": {"projections": [proj(col(A, "sentiment_label"), f"{A}.sentiment_label", "Sentiment")]},
            "Y": {"projections": [proj(agg(A, "tweet_count", 0), f"Sum({A}.tweet_count)", "Tweets")]},
        }, "sortDefinition": {"sort": [{"field": col(A, "window_start"), "direction": "Ascending"}],
                              "isDefaultSort": True}},
        "objects": {
            "dataPoint": label_colors(A),
            "legend": [{"properties": {"show": L("true"), "position": S("Top"), "fontSize": L("10D"),
                                       "showTitle": L("false")}}],
            "lineStyles": [{"properties": {"strokeWidth": L("3D"), "showMarker": L("true"),
                                           "markerSize": L("4D")}}],
            "categoryAxis": [{"properties": {"showAxisTitle": L("false"), "gridlineShow": L("false"),
                                             "labelColor": C(MUTED), "fontSize": L("9D")}}],
            "valueAxis": [{"properties": {"showAxisTitle": L("false"), "gridlineColor": C("#EEF1F5"),
                                          "labelColor": C(MUTED), "fontSize": L("9D")}}],
        },
    },
    container("Tweets per minute by sentiment"),
))

# Gauge: average score
visuals.append(visual(
    "gauge0000000000000avg", M, BOT_Y, LEFT_W, BOT_H, 30,
    {
        "visualType": "gauge",
        "query": {"queryState": {"Y": {"projections": [
            proj(meas("Avg Sentiment Score"), f"{T}.Avg Sentiment Score", "Avg score")]}}},
        "objects": {
            "axis": [{"properties": {"min": L("-1D"), "max": L("1D")}}],
            "dataPoint": [{"properties": {"fill": C(ACCENT), "target": C(INK)}}],
            "calloutValue": [{"properties": {"color": C(INK), "fontSize": L("24D"), "labelPrecision": L("3L"),
                                             "labelDisplayUnits": L("1D")}}],
        },
    },
    container("Average sentiment score  (-1 negative … +1 positive)"),
))

# Table: latest tweets
tbl_cols = [
    (col(T, "ingested_at"), f"{T}.ingested_at", "Ingested at"),
    (col(T, "sentiment_label"), f"{T}.sentiment_label", "Sentiment"),
    (col(T, "sentiment_score"), f"{T}.sentiment_score", "Score"),
    (col(T, "user_name"), f"{T}.user_name", "User"),
    (col(T, "original_text"), f"{T}.original_text", "Tweet"),
]
visuals.append(visual(
    "table0000000000latest", RIGHT_X, BOT_Y, RIGHT_W, BOT_H, 31,
    {
        "visualType": "tableEx",
        "query": {"queryState": {"Values": {"projections": [proj(f, r, d) for f, r, d in tbl_cols]}},
                  "sortDefinition": {"sort": [{"field": col(T, "ingested_at"), "direction": "Descending"}]}},
        "objects": {
            "columnHeaders": [{"properties": {"fontColor": C("#FFFFFF"), "backColor": C(NAVY), "fontSize": L("10D"),
                                              "bold": L("true")}}],
            "values": [{"properties": {"fontSize": L("9D"), "fontColorPrimary": C(INK),
                                       "backColorPrimary": C("#FFFFFF"), "backColorSecondary": C("#F7F9FC")}}],
            "grid": [{"properties": {"gridHorizontal": L("true"), "gridHorizontalColor": C("#EEF1F5"),
                                     "rowPadding": L("4D")}}],
            "total": [{"properties": {"totals": L("false")}}],
            "columnFormatting": [{"properties": {"fontColor": C(POS)},
                                  "selector": {"metadata": f"{T}.sentiment_label"}}],
        },
    },
    container("Latest processed tweets"),
))
# remove the columnFormatting experiment (keeps the table neutral & safe)
visuals[-1]["visual"]["objects"].pop("columnFormatting")

# ---------- page / report ----------
others = [v["name"] for v in visuals if v["name"] not in ("table0000000000latest", "hdr000000000000000001")]
page = {
    "$schema": f"{SCHEMA}/page/2.1.0/schema.json",
    "name": PAGE,
    "displayName": "Sentiment Overview",
    "displayOption": "FitToPage",
    "height": H,
    "width": W,
    "objects": {
        "background": [{"properties": {"color": C(BG), "transparency": L("0D")}}],
        "outspace": [{"properties": {"color": C(BG), "transparency": L("0D")}}],
    },
    # clicking a table row must not blank the other visuals (timestamp precision issue)
    "visualInteractions": [{"source": "table0000000000latest", "target": t, "type": "NoFilter"} for t in others],
}

THEME_NAME = "SentimentPro.json"
theme = {
    "name": "Sentiment Pro",
    "dataColors": [POS, NEG, NEU, ACCENT, "#E0A030", "#7B5EA7", "#2BB3C0", "#C2577A"],
    "background": "#FFFFFF", "foreground": INK, "tableAccent": NAVY,
    "good": POS, "bad": NEG, "neutral": NEU, "maximum": POS, "center": NEU, "minimum": NEG,
    "textClasses": {
        "title": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": INK},
        "header": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": INK},
        "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 28, "color": INK},
        "label": {"fontFace": "Segoe UI", "fontSize": 10, "color": MUTED},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": BORDER}}, "radius": 10}],
            "dropShadow": [{"show": True, "transparency": 92, "position": "Outer"}],
        }},
        "page": {"*": {
            "background": [{"color": {"solid": {"color": BG}}, "transparency": 0}],
            "outspace": [{"color": {"solid": {"color": BG}}, "transparency": 0}],
        }},
    },
}


def build():
    if not os.path.exists(BACKUP):
        shutil.copy2(PBIX, BACKUP)
    src = zipfile.ZipFile(BACKUP)
    report = json.loads(src.read("Report/definition/report.json"))
    report["themeCollection"]["customTheme"] = {
        "name": THEME_NAME,
        "reportVersionAtImport": report["themeCollection"]["baseTheme"]["reportVersionAtImport"],
        "type": "RegisteredResources",
    }
    report["resourcePackages"] = [p for p in report["resourcePackages"] if p["name"] != "RegisteredResources"]
    report["resourcePackages"].append({"name": "RegisteredResources", "type": "RegisteredResources",
                                       "items": [{"name": THEME_NAME, "path": THEME_NAME, "type": "CustomTheme"}]})

    pages_meta = {"$schema": f"{SCHEMA}/pagesMetadata/1.1.0/schema.json", "pageOrder": [PAGE],
                  "activePageName": PAGE}

    new_files = {
        "Report/definition/report.json": report,
        "Report/definition/pages/pages.json": pages_meta,
        f"Report/definition/pages/{PAGE}/page.json": page,
        f"Report/StaticResources/RegisteredResources/{THEME_NAME}": theme,
    }
    for v in visuals:
        new_files[f"Report/definition/pages/{PAGE}/visuals/{v['name']}/visual.json"] = v

    tmp = PBIX + ".tmp"
    with zipfile.ZipFile(tmp, "w") as out:
        for info in src.infolist():
            n = info.filename
            if n == "SecurityBindings":
                continue  # must be dropped when the report is modified outside Power BI
            if n.startswith("Report/definition/pages/") or n in new_files:
                continue
            data = src.read(n)
            if n == "[Content_Types].xml":
                data = data.replace(b'<Override PartName="/SecurityBindings" ContentType="" />', b"")
            out.writestr(info, data, compress_type=info.compress_type)
            if n == "Report/definition/version.json":
                for k, obj in new_files.items():
                    out.writestr(k, json.dumps(obj, ensure_ascii=False), compress_type=zipfile.ZIP_DEFLATED)
    src.close()
    os.replace(tmp, PBIX)
    print(f"Wrote {PBIX} with {len(visuals)} visuals and theme {THEME_NAME}")


if __name__ == "__main__":
    build()
