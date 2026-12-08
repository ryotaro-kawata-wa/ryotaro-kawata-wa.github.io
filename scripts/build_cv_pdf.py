#!/usr/bin/env python3
"""Build the one-page English job-application CV from the website's HTML."""

from __future__ import annotations

import argparse
from html import escape
from io import BytesIO
from pathlib import Path

from lxml import html
from pypdf import PdfReader
import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
PDF_NAME = "Ryotaro_Kawata_CV.pdf"
INK = colors.HexColor("#182231")
MUTED = colors.HexColor("#495466")
ACCENT = colors.HexColor("#274690")
WIDTH = A4[0] - 92


def text(element) -> str:
    """Read only visible English text; translation attributes stay on the website."""
    value = " ".join(element.itertext())
    value = value.translate(str.maketrans({"–": "-", "—": "-", "‑": "-", "·": "|"}))
    return " ".join(value.split())


def one(element, xpath: str):
    matches = element.xpath(xpath)
    if len(matches) != 1:
        raise ValueError(f"Expected one HTML element for {xpath!r}; found {len(matches)}")
    return matches[0]


def linked(label: str, url: str) -> str:
    return f'<link href="{escape(url, quote=True)}" color="#274690">{escape(label)}</link>'


def compact_authors(value: str, owner: str) -> str:
    """Keep every author in order, with conventional initials and contribution marks."""
    result = []
    for name in value.split(", "):
        contribution = "*" if name.endswith("*") else ""
        name = name.rstrip("*").strip()
        parts = name.split()
        initials = " ".join(part[0] + "." for part in parts[:-1])
        shortened = escape(f"{initials}\u00a0{parts[-1]}{contribution}".strip())
        result.append(f"<b>{shortened}</b>" if name == owner else shortened)
    return ", ".join(result)


def build(source: Path) -> bytes:
    root = html.fromstring(source.read_text(encoding="utf-8"))
    if root.get("lang") != "en":
        raise ValueError("The source HTML must contain the English CV by default.")
    name = text(one(root, "//h1"))
    website = one(root, '//link[@rel="canonical"]').get("href")
    updated = text(one(root, "//footer//time"))
    contacts = root.xpath('//ul[@class="contacts"]//a')
    experiences = root.xpath('//section[@id="experience"]//li[@class="entry"]')
    education = root.xpath('//section[@id="education"]//li[@class="entry"]')
    awards = root.xpath('//section[@id="awards"]//li[@class="entry"]')
    papers = root.xpath('//section[@id="publications"]//li[@class="paper"]')
    selected = [p for p in papers if "arxiv" not in text(one(p, './p[@class="venue"]')).lower()][:5]
    if not contacts or not experiences or not education or not awards or not selected:
        raise ValueError("A required CV section is empty; please check the source HTML.")

    font_dir = Path(reportlab.__file__).parent / "fonts"
    for font, filename in [("CV", "Vera.ttf"), ("CV-Bold", "VeraBd.ttf")]:
        pdfmetrics.registerFont(TTFont(font, str(font_dir / filename)))
    pdfmetrics.registerFontFamily("CV", normal="CV", bold="CV-Bold")
    styles = {
        "name": ParagraphStyle("Name", fontName="CV-Bold", fontSize=24, leading=28, textColor=INK),
        "body": ParagraphStyle("Body", fontName="CV", fontSize=10, leading=13, textColor=INK),
        "small": ParagraphStyle("Small", fontName="CV", fontSize=9, leading=11.5, textColor=MUTED),
        "authors": ParagraphStyle("Authors", fontName="CV", fontSize=9, leading=11.5, textColor=MUTED),
        "date": ParagraphStyle("Date", fontName="CV", fontSize=9, leading=13, textColor=MUTED, alignment=TA_RIGHT),
        "heading": ParagraphStyle("Heading", fontName="CV-Bold", fontSize=10.5, leading=13, textColor=ACCENT),
    }

    def p(value, style="body"):
        return Paragraph(value, styles[style])

    def row(left, right, date_width=112):
        table = Table([[p(left), p(escape(right), "date")]], colWidths=[WIDTH - date_width, date_width])
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, -1), 8),
            ("RIGHTPADDING", (1, 0), (1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        return table

    story = []

    def section(title):
        story.extend([
            Spacer(1, 10), p(title.upper(), "heading"),
            Spacer(1, 3), HRFlowable(width="100%", thickness=0.55, color=colors.HexColor("#CCD3DD")),
            Spacer(1, 5),
        ])

    story.extend([
        p(escape(name), "name"), Spacer(1, 3),
        p(escape(text(one(root, '//p[@class="affiliation"]')))), Spacer(1, 5),
    ])
    contact_links = [linked(text(a), a.get("href")) for a in contacts]
    contact_links.insert(1, linked(website.removeprefix("https://").rstrip("/"), website))
    story.extend([
        p(" &nbsp;|&nbsp; ".join(contact_links), "small"), Spacer(1, 6),
        p(escape(text(one(root, '//p[@class="intro"]')))),
    ])

    section("Research Experience")
    # Please keep current positions first, preserving the website's order within each group.
    experiences.sort(key=lambda e: "present" not in text(one(e, './p[@class="date"]')))
    for index, entry in enumerate(experiences):
        organization = text(one(entry, ".//h3"))
        date = text(one(entry, './p[@class="date"]'))
        details = [text(e) for e in entry.xpath('.//p[@class="detail"]')]
        # The advisor is already named in the profile; retain role and host information here.
        details = [detail for detail in details if not detail.startswith("Team Director:")]
        story.append(KeepTogether([
            row(f"<b>{escape(organization)}</b>", date),
            p(escape(" | ".join(details))),
        ]))
        if index < len(experiences) - 1:
            story.append(Spacer(1, 4))

    section("Education")
    for index, entry in enumerate(education):
        degree = text(one(entry, ".//h3"))
        date = text(one(entry, './p[@class="date"]'))
        institution = text(one(entry, './div/p[not(@class)]'))
        education_details = [
            row(f"<b>{escape(degree)}</b>", date), p(escape(institution), "small"),
        ]
        education_details.extend(
            p(escape(text(note)), "small")
            for note in entry.xpath('./div/p[@data-expected-graduation]')
        )
        story.append(KeepTogether(education_details))
        if index < len(education) - 1:
            story.append(Spacer(1, 3))

    section("Selected Publications")
    for index, paper in enumerate(selected):
        title_link = one(paper, "./h3/a")
        venue = text(one(paper, './p[@class="venue"]'))
        author_line = compact_authors(text(one(paper, './p[@class="authors"]')).replace(" *", "*"), name)
        story.append(KeepTogether([
            p(f"<b>{escape(venue)}.</b> {linked(text(title_link), title_link.get('href'))}"),
            p(author_line, "authors"),
        ]))
        if index < len(selected) - 1:
            story.append(Spacer(1, 5))
    story.extend([
        Spacer(1, 4),
        p("* Equal contribution. Full publication list and preprints: " + linked("online CV", website + "#publications") + ".", "small"),
    ])

    section("Awards")
    for award in awards:
        story.append(row(escape(text(one(award, ".//h3"))), text(one(award, './p[@class="date"]')), date_width=43))
        story.append(Spacer(1, 3))

    stream = BytesIO()
    document = SimpleDocTemplate(
        stream, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=34, bottomMargin=33,
        title=f"{name} - Curriculum Vitae", author=name,
        subject="One-page English CV for job applications", pageCompression=1,
        creator=name, invariant=1, lang="en",
    )

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(MUTED)
        canvas.setFont("CV", 8)
        canvas.drawRightString(A4[0] - 46, 19, f"Updated {updated}")
        canvas.restoreState()

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    data = stream.getvalue()
    reader = PdfReader(BytesIO(data))
    if len(reader.pages) != 1:
        raise ValueError(f"The CV is {len(reader.pages)} pages; please shorten the selection before publishing.")
    extracted = " ".join(reader.pages[0].extract_text().split())
    expected = [name] + [text(one(e, ".//h3")) for e in experiences + education + awards]
    expected += [text(one(paper, "./h3/a")) for paper in selected]
    expected += [text(note) for note in root.xpath('//p[@data-expected-graduation]')]
    for phrase in expected:
        if phrase not in extracted:
            raise ValueError(f"The generated PDF is missing expected text: {phrase}")
    if not reader.pages[0].get("/Annots"):
        raise ValueError("The PDF must retain clickable contact and publication links.")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "index.html")
    parser.add_argument("--output", type=Path, default=ROOT / "assets" / PDF_NAME)
    parser.add_argument("--check", action="store_true", help="Verify that the committed PDF matches the current HTML.")
    args = parser.parse_args()
    data = build(args.source)
    if args.check:
        if not args.output.exists() or args.output.read_bytes() != data:
            raise SystemExit("The PDF is missing or outdated. Please run scripts/build_cv_pdf.py and commit it.")
        print(f"Verified: one-page English CV, current content, clickable links ({len(data):,} bytes).")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data)
        print(f"Created {args.output}: one A4 page, {len(data):,} bytes.")


if __name__ == "__main__":
    main()
