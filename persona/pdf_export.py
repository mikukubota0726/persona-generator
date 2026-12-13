"""ペルソナを PDF に書き出すモジュール。

元プロジェクトでは Windows 専用フォント（HGRGE.ttc）を使っていましたが、
reportlab に内蔵された日本語フォントを使うことで、どの OS でも動くようにしています。
"""

from __future__ import annotations

import html
import io
import re
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .generators import BasicPersona

FONT = "HeiseiKakuGo-W5"
pdfmetrics.registerFont(UnicodeCIDFont(FONT))

_base = dict(fontName=FONT, wordWrap="CJK")
STYLE_TITLE = ParagraphStyle("title", fontSize=18, leading=24, **_base)
STYLE_H = ParagraphStyle("h", fontSize=13, leading=20, spaceBefore=8, spaceAfter=2, **_base)
STYLE_BODY = ParagraphStyle("body", fontSize=10, leading=16, **_base)
STYLE_SMALL = ParagraphStyle("small", fontSize=8, leading=12, **_base)


def _markdown_to_flowables(text: str) -> list:
    """AI の出力（簡単な Markdown）を PDF 用の段落に変換する。"""
    flowables = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flowables.append(Spacer(1, 4))
            continue
        heading = re.match(r"^#{1,6}\s*(.+)", line)
        body = html.escape(heading.group(1) if heading else line)
        body = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", body)  # **太字**
        if heading:
            flowables.append(Paragraph(body, STYLE_H))
        else:
            body = re.sub(r"^[-*]\s+", "・", body)  # 箇条書き
            flowables.append(Paragraph(body, STYLE_BODY))
    return flowables


def build_pdf(persona: BasicPersona, detail_text: str = "") -> bytes:
    """PDF をメモリ上で作成してバイト列で返す（Streamlit のダウンロードボタンに渡せる）。"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="ペルソナ情報",
                            leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm)

    rows = [
        ["性別", persona.gender_label],
        ["年齢層", persona.age_label],
        ["身長", f"{persona.height_cm} cm"],
        ["体重", f"{persona.weight_kg} kg"],
        ["BMI", f"{persona.bmi}"],
        ["家族構成", persona.family],
        ["よく利用するメディア", "、".join(persona.media)],
    ]
    table = Table(rows, colWidths=[45 * mm, 110 * mm])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BACKGROUND", (0, 0), (0, -1), "#EEF2F7"),
        ("GRID", (0, 0), (-1, -1), 0.5, "#B8C2CC"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    story = [
        Paragraph("ペルソナ情報", STYLE_TITLE),
        Paragraph(f"作成日時: {datetime.now():%Y-%m-%d %H:%M}", STYLE_SMALL),
        Spacer(1, 8),
        Paragraph("基本情報", STYLE_H),
        table,
    ]
    if detail_text.strip():
        story += [Spacer(1, 10), Paragraph("AI が生成した人物像", STYLE_H)]
        story += _markdown_to_flowables(detail_text)

    doc.build(story)
    return buffer.getvalue()
