# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the two preview user manuals from their Markdown sources."""
import argparse
import hashlib
from pathlib import Path
import tempfile
from urllib.parse import urljoin
from xml.sax.saxutils import escape, quoteattr

from markdown_it import MarkdownIt
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "docs/fonts/dejavu"
MANUALS = {
    "EN": (ROOT / "docs/user/USER_MANUAL_EN.md", "AI-Video-Dubber-Manual-EN.pdf", "User manual", "Page"),
    "HU": (ROOT / "docs/user/USER_MANUAL_HU.md", "AI-Video-Dubber-Manual-HU.pdf", "Felhasználói kézikönyv", "Oldal"),
}
REPO_BLOB = "https://github.com/RobCZart82/AI-Video-Dubber/blob/main/"
INK = colors.HexColor("#182b42")
ACCENT = colors.HexColor("#166b78")
MUTED = colors.HexColor("#4d6074")


def fingerprint(markdown):
    """Identify the exact source, builder, dependencies and embedded fonts."""
    digest = hashlib.sha256()
    for path in (markdown, Path(__file__), ROOT / "requirements-docs.txt",
                 FONT_DIR / "DejaVuSans.ttf", FONT_DIR / "DejaVuSans-Bold.ttf", FONT_DIR / "LICENSE_DEJAVU",
                 *sorted((ROOT / "docs/user/images").glob("*.png"))):
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return "Manual source SHA256=" + digest.hexdigest()


def register_fonts():
    pdfmetrics.registerFont(TTFont("AVDSans", str(FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("AVDSansBold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFontFamily("AVDSans", normal="AVDSans", bold="AVDSansBold",
                                  italic="AVDSans", boldItalic="AVDSansBold")


def inline_markup(children, markdown):
    """Translate the inline Markdown used by the manuals into PDF paragraphs."""
    base = REPO_BLOB + markdown.relative_to(ROOT).as_posix()
    out = []
    for token in children:
        if token.type == "text":
            out.append(escape(token.content))
        elif token.type == "softbreak":
            out.append(" ")
        elif token.type == "hardbreak":
            out.append("<br/>")
        elif token.type == "code_inline":
            out.append('<font color="#166b78">' + escape(token.content) + "</font>")
        elif token.type in ("strong_open", "strong_close"):
            out.append("<b>" if token.type == "strong_open" else "</b>")
        elif token.type == "link_open":
            url = urljoin(base, token.attrGet("href"))
            out.append('<link color="#166b78" href=' + quoteattr(url) + ">")
        elif token.type == "link_close":
            out.append("</link>")
        else:
            raise ValueError(f"Unsupported inline Markdown: {token.type}")
    return "".join(out)


def styles():
    base = dict(fontName="AVDSans", textColor=INK, fontSize=10, leading=14.2,
                alignment=TA_LEFT, spaceAfter=6, splitLongWords=True, allowWidows=0, allowOrphans=0)
    body = ParagraphStyle("body", **base)
    return {
        "body": body,
        "h1": ParagraphStyle("h1", parent=body, fontName="AVDSansBold", fontSize=22,
                             leading=28, spaceAfter=13, keepWithNext=True),
        "h2": ParagraphStyle("h2", parent=body, fontName="AVDSansBold", fontSize=15,
                             leading=20, textColor=ACCENT, spaceBefore=13, spaceAfter=7, keepWithNext=True),
        "h3": ParagraphStyle("h3", parent=body, fontName="AVDSansBold", fontSize=12,
                             leading=16, spaceBefore=9, spaceAfter=6, keepWithNext=True),
        "list": ParagraphStyle("list", parent=body, leftIndent=19, bulletIndent=1,
                               bulletFontName="AVDSans", bulletFontSize=9, spaceAfter=5),
        "table": ParagraphStyle("table", parent=body, fontSize=9, leading=13, spaceAfter=0),
        "code": ParagraphStyle("code", parent=body, fontSize=8, leading=11, borderPadding=7,
                               backColor=colors.HexColor("#eef3f6"), spaceBefore=6, spaceAfter=10),
        "license": ParagraphStyle("license", parent=body, fontSize=8, leading=9.5, spaceAfter=3),
        "caption": ParagraphStyle("caption", parent=body, fontSize=8.5, leading=12, textColor=MUTED,
                                  spaceBefore=4, spaceAfter=10),
    }


def table_from_tokens(tokens, markdown, style, width):
    rows, row = [], None
    for token in tokens:
        if token.type == "tr_open":
            row = []
        elif token.type == "inline":
            row.append(Paragraph(inline_markup(token.children, markdown), style["table"]))
        elif token.type == "tr_close":
            rows.append(row)
    if not rows or any(len(row) != 2 for row in rows):
        raise ValueError("Manual tables must have two columns")
    return Table(rows, colWidths=[width * 0.31, width * 0.69], repeatRows=1, hAlign="LEFT",
                 style=TableStyle([
                     ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e1ebef")),
                     ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f8fa")]),
                     ("VALIGN", (0, 0), (-1, -1), "TOP"),
                     ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                     ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                     ("LINEBELOW", (0, 0), (-1, 0), 0.6, ACCENT),
                 ]))


def manual_story(markdown, width, language):
    tokens = MarkdownIt("commonmark").enable("table").parse(markdown.read_text(encoding="utf-8"))
    style, story, lists = styles(), [], []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token.type in ("heading_open", "paragraph_open"):
            inline = tokens[i + 1]
            if inline.type != "inline":
                raise ValueError("Expected inline text")
            if token.type == "paragraph_open" and len(inline.children) == 1 and inline.children[0].type == "image":
                image = inline.children[0]
                path = (markdown.parent / image.attrGet("src")).resolve()
                if path.parent != (ROOT / "docs/user/images").resolve() or path.suffix != ".png" or not path.is_file():
                    raise ValueError("Manual screenshots must be local PNG files in docs/user/images")
                iw, ih = ImageReader(str(path)).getSize()
                figure = [
                    Image(str(path), width=width, height=width * ih / iw, hAlign="CENTER"),
                    Paragraph(escape(image.content), style["caption"]),
                ]
                if story and isinstance(story[-1], Paragraph) and story[-1].style.name in ("h1", "h2", "h3"):
                    figure.insert(0, story.pop())
                story.append(KeepTogether(figure))
                i += 3
                continue
            key = token.tag if token.type == "heading_open" else ("list" if lists else "body")
            if key not in style:
                raise ValueError(f"Unsupported heading: {key}")
            bullet = None
            if token.type == "paragraph_open" and lists and lists[-1][2]:
                kind, number, _ = lists[-1]
                bullet = f"{number}." if kind == "ordered" else "•"
                lists[-1][2] = False
            story.append(Paragraph(inline_markup(inline.children, markdown), style[key], bulletText=bullet))
            i += 3
        elif token.type in ("ordered_list_open", "bullet_list_open"):
            if lists:
                raise ValueError("Nested manual lists are not supported")
            lists.append(["ordered" if token.type == "ordered_list_open" else "bullet",
                          int(token.attrGet("start") or 1) - 1, False])
            i += 1
        elif token.type == "list_item_open":
            lists[-1][1] += 1
            lists[-1][2] = True
            i += 1
        elif token.type in ("ordered_list_close", "bullet_list_close"):
            lists.pop()
            i += 1
        elif token.type == "list_item_close":
            i += 1
        elif token.type == "table_open":
            end = next(j for j in range(i + 1, len(tokens)) if tokens[j].type == "table_close")
            story.append(table_from_tokens(tokens[i:end + 1], markdown, style, width))
            i = end + 1
        elif token.type == "fence":
            story.append(Preformatted(token.content.rstrip(), style["code"], maxLineLength=78))
            i += 1
        else:
            raise ValueError(f"Unsupported block Markdown: {token.type}")
    story.append(PageBreak())
    story.append(Paragraph("Font notices" if language == "EN" else "Betűkészlet-értesítések", style["h2"]))
    notice = (FONT_DIR / "LICENSE_DEJAVU").read_text(encoding="utf-8")
    for block in notice.strip().split("\n\n"):
        story.append(Paragraph(escape(" ".join(block.split())), style["license"]))
    return story


def build(markdown, output, language):
    register_fonts()
    _, _, title, page_label = MANUALS[language]
    doc = SimpleDocTemplate(str(output), pagesize=A4, leftMargin=19 * mm, rightMargin=19 * mm,
                            topMargin=22 * mm, bottomMargin=20 * mm, title="AI Video Dubber - " + title,
                            author="RobCZart", subject=fingerprint(markdown), invariant=1,
                            pageCompression=1, lang="en" if language == "EN" else "hu")

    def decorate(canvas, document):
        canvas.saveState()
        canvas.setFont("AVDSans", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(19 * mm, A4[1] - 13 * mm, "AI Video Dubber  /  " + title)
        canvas.drawRightString(A4[0] - 19 * mm, A4[1] - 13 * mm, "0.1.10-dev")
        canvas.setStrokeColor(colors.HexColor("#d4dfe5"))
        canvas.line(19 * mm, 15 * mm, A4[0] - 19 * mm, 15 * mm)
        canvas.drawRightString(A4[0] - 19 * mm, 10 * mm, f"{page_label} {document.page}")
        canvas.restoreState()

    doc.build(manual_story(markdown, doc.width, language), onFirstPage=decorate, onLaterPages=decorate)


def check(markdown, output):
    reader = PdfReader(str(output))
    if not reader.pages or not reader.metadata or reader.metadata.subject != fingerprint(markdown):
        raise ValueError(f"{output.name} is stale; rebuild the manuals")


def write_manual(markdown, output, language):
    """Replace the previous PDF only after the new file can be read."""
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        staged = Path(folder) / output.name
        build(markdown, staged, language)
        check(markdown, staged)
        staged.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the committed PDFs without changing them")
    args = parser.parse_args()
    for language, (markdown, filename, _, _) in MANUALS.items():
        output = markdown.parent / filename
        if args.check:
            check(markdown, output)
        else:
            write_manual(markdown, output, language)
        print(output.name)


if __name__ == "__main__":
    main()
