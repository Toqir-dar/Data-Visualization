"""Shared layout for the group's reports: one set of calls writes the same content to PDF and Word."""
import io
import re
from copy import deepcopy

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import CondPageBreak, HRFlowable, Image, KeepTogether, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY, TEAL, GRAY, LINE, SOFT, LIGHT = (HexColor(c) for c in ("#1B3A4B", "#2A6F7F", "#44555C", "#C5D4DA", "#F7FAFB", "#E8F1F4"))
W = A4[0] - 1.3 * inch

S = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=20, leading=25, textColor=NAVY, alignment=TA_CENTER, spaceAfter=6),
    "sub": ParagraphStyle("sub", fontName="Helvetica", fontSize=11, leading=15, textColor=TEAL, alignment=TA_CENTER, spaceAfter=3),
    "meta": ParagraphStyle("meta", fontName="Helvetica", fontSize=9, leading=12, textColor=GRAY, alignment=TA_CENTER, spaceAfter=2),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=NAVY, spaceBefore=12, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=TEAL, spaceBefore=8, spaceAfter=4),
    "p": ParagraphStyle("p", fontName="Helvetica", fontSize=9.5, leading=13.5, spaceAfter=6),
    "li": ParagraphStyle("li", fontName="Helvetica", fontSize=9.5, leading=13, leftIndent=14, bulletIndent=3, spaceAfter=3),
    "cap": ParagraphStyle("cap", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, textColor=GRAY, spaceBefore=3, spaceAfter=8),
    "td": ParagraphStyle("td", fontName="Helvetica", fontSize=8, leading=10),
    "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=white),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=7.8, leading=10, textColor=NAVY, backColor=LIGHT, borderPadding=5, leftIndent=6, rightIndent=6, spaceBefore=6, spaceAfter=10),
}


def picture(source):
    """A path or image bytes, in the form that reportlab and python-docx accept."""
    return io.BytesIO(source) if isinstance(source, bytes) else str(source)


class Report:
    def __init__(self, title):
        self.title = title
        self.story = []  # PDF
        self.content = []  # the same report as (kind, value) pairs, for Word
        self.figures = 0

    def p(self, text, style="p"):
        self.content.append((style, text))
        self.story.append(Paragraph(text, S[style]))

    def bullets(self, *items):
        self.content.append(("bullets", items))
        for i in items:
            self.story.append(Paragraph(i, S["li"], bulletText="•"))

    def steps(self, *items):
        self.content.append(("steps", items))
        for n, i in enumerate(items, 1):
            self.story.append(Paragraph(i, S["li"], bulletText=f"{n}."))

    def table(self, head, rows, widths):
        self.content.append(("table", (head, rows, widths)))
        t = Table([[Paragraph(c, S["th"]) for c in head]] + [[Paragraph(str(c), S["td"]) for c in r] for r in rows], colWidths=[W * x / sum(widths) for x in widths], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SOFT, LIGHT]), ("BOX", (0, 0), (-1, -1), 0.5, LINE),
                               ("INNERGRID", (0, 0), (-1, -1), 0.3, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        self.story.extend([t, Spacer(1, 8)])

    def cover(self, title, sub, *meta):
        self.story.append(Spacer(1, 10))
        self.p(title, "title")
        self.p(sub, "sub")
        for line in meta:
            self.p(line, "meta")
        self.story.append(HRFlowable(width="100%", thickness=1.2, color=TEAL, spaceBefore=6, spaceAfter=10))

    def need(self, inches):
        """PDF: start a new page unless this much space is left."""
        self.story.append(CondPageBreak(inches * inch))

    def word_break(self):
        """Word: start the next heading on a new page."""
        self.content.append(("break", None))

    def figure(self, source, caption, share=0.9, heading=None, notes=(), word_share=None):
        """A numbered figure, kept together with its heading and notes."""
        self.figures += 1
        caption = f"Figure {self.figures}. {caption}"
        img = Image(picture(source))
        img.drawWidth, img.drawHeight = share * W, share * W * img.imageHeight / img.imageWidth
        self.content.extend(([("h2", heading)] if heading else []) + [("image", (source, caption, word_share or share))] + [("p", n) for n in notes])
        self.story.append(KeepTogether(([Paragraph(heading, S["h2"])] if heading else []) + [img, Paragraph(caption, S["cap"])] + [Paragraph(n, S["p"]) for n in notes]))

    def code(self, meaning, code):
        self.content.extend([("p", meaning), ("code", code)])
        self.story.append(KeepTogether([Paragraph(meaning, S["p"]), Preformatted(code, S["code"], maxLineLength=100, newLineChars="    ")]))

    def save(self, pdf, docx):
        def footer(c, d):
            c.setFont("Helvetica", 8)
            c.setFillColor(GRAY)
            c.drawString(0.65 * inch, 0.4 * inch, f"Group 02 · {self.title}")
            c.drawRightString(A4[0] - 0.65 * inch, 0.4 * inch, f"Page {d.page}")

        SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=0.65 * inch, rightMargin=0.65 * inch, topMargin=0.6 * inch, bottomMargin=0.7 * inch,
                          title=self.title, author="Group 02").build(self.story, onFirstPage=footer, onLaterPages=footer)
        print("Wrote", pdf)
        write_docx(self.content, docx, self.title)


# ---------- Word version ----------
def shade(element, color):
    s = OxmlElement("w:shd")
    for k, v in (("val", "clear"), ("color", "auto"), ("fill", color)):
        s.set(qn(f"w:{k}"), v)
    element.append(s)


def rich(par, text, size=None, color=None):
    """Add text with <b> and <i> tags as Word runs."""
    bold = italic = False
    for part in re.split(r"(</?[bi]>)", text):
        if re.fullmatch(r"</?[bi]>", part):
            on = part[1] != "/"
            bold, italic = (on, italic) if "b" in part else (bold, on)
        elif part:
            run = par.add_run(part)
            run.bold, run.italic = bold or None, italic or None
            if size:
                run.font.size = Pt(size)
            if color:
                run.font.color.rgb = RGBColor.from_string(color)
    return par


def field(par, code):
    for kind, text in (("begin", None), (None, code), ("separate", None), ("text", "1"), ("end", None)):
        run = par.add_run()
        run.font.size = Pt(9)
        if kind == "text":
            run.text = text
            continue
        e = OxmlElement("w:fldChar" if kind else "w:instrText")
        if kind:
            e.set(qn("w:fldCharType"), kind)
        else:
            e.text = text
        run._r.append(e)


def new_numbering(doc):
    """A separate 1, 2, 3 list, so each list starts at 1; returns the list id."""
    numbering = doc.part.numbering_part.element
    base = doc.styles["List Number"].element.pPr.numPr.numId.val
    source = next(n for n in numbering.num_lst if n.numId == base).abstractNumId.val
    lists = numbering.findall(qn("w:abstractNum"))
    new = deepcopy(next(a for a in lists if a.get(qn("w:abstractNumId")) == str(source)))
    number = max(int(a.get(qn("w:abstractNumId"))) for a in lists) + 1
    new.set(qn("w:abstractNumId"), str(number))
    for tag in ("w:nsid", "w:tmpl", "w:lvl/w:pStyle"):  # what ties the copy to the original list
        for e in new.findall(tag, new.nsmap):
            e.getparent().remove(e)
    lists[-1].addnext(new)
    return numbering.add_num(number).numId


def write_docx(content, out, title):
    """Write (kind, value) pairs to a Word file."""
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(0.8)
    width = 8.27 - 1.6
    for name, size, color, before, after in (("Normal", 11, None, 0, 6), ("Title", 24, "1B3A4B", 0, 4), ("Heading 1", 16, "1B3A4B", 16, 6), ("Heading 2", 13, "2A6F7F", 12, 4),
                                             ("Caption", 9, "44555C", 3, 8), ("List Bullet", 11, None, 0, 3), ("List Number", 11, None, 0, 3)):
        st = doc.styles[name]
        st.font.name, st.font.size = "Calibri", Pt(size)
        fonts = st.element.get_or_add_rPr().get_or_add_rFonts()
        for k in [k for k in fonts.attrib if "Theme" in k]:
            del fonts.attrib[k]
        for k in ("ascii", "hAnsi", "eastAsia", "cs"):
            fonts.set(qn(f"w:{k}"), "Calibri")
        if color:
            st.font.color.rgb = RGBColor.from_string(color)
        st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(before), Pt(after)
    doc.styles["Caption"].font.bold, doc.styles["Caption"].font.italic = False, True
    doc.core_properties.title, doc.core_properties.author = title, "Group 02"
    doc.core_properties.comments = ""
    foot = sec.footer.paragraphs[0]
    rich(foot, f"Group 02 · {title} · Page ", 9, "44555C")
    field(foot, "PAGE")

    new_page = False
    for i, (kind, value) in enumerate(content):
        if kind == "break":
            new_page = True
        elif kind in ("h1", "h2"):
            doc.add_heading(value, 1 if kind == "h1" else 2).paragraph_format.page_break_before = new_page
            new_page = False
        elif kind == "title":
            doc.add_paragraph(value, "Title").alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind in ("sub", "meta"):
            rich(doc.add_paragraph(), value, 12 if kind == "sub" else 9.5, "2A6F7F" if kind == "sub" else "44555C").alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind == "p":
            par = rich(doc.add_paragraph(), value)
            par.paragraph_format.keep_with_next = i + 1 < len(content) and content[i + 1][0] in ("table", "code", "bullets", "image")
        elif kind == "bullets":
            for item in value:
                rich(doc.add_paragraph(style="List Bullet"), item)
        elif kind == "steps":
            num = new_numbering(doc)
            for item in value:
                par = rich(doc.add_paragraph(style="List Number"), item)
                props = par._p.get_or_add_pPr().get_or_add_numPr()
                props.get_or_add_ilvl().val, props.get_or_add_numId().val = 0, num
        elif kind == "code":
            par = doc.add_paragraph()
            for n, line in enumerate(value.split("\n")):
                run = par.add_run(line)
                run.font.name, run.font.size = "Consolas", Pt(9)
                if n < value.count("\n"):
                    run.add_break()
            shade(par._p.get_or_add_pPr(), "E8F1F4")
            par.paragraph_format.keep_together = True
        elif kind == "image":
            source, caption, share = value
            par = doc.add_paragraph()
            par.paragraph_format.keep_with_next = True
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER if share < 1 else None
            shape = par.add_run().add_picture(picture(source), width=Inches(width * share))
            shape._inline.docPr.set("descr", caption)
            doc.add_paragraph(caption, "Caption")
        elif kind == "table":
            head, rows, widths = value
            tab = doc.add_table(rows=0, cols=len(head), style="Table Grid")
            tab.autofit = False
            sizes = [Inches(width * w / sum(widths)) for w in widths]
            for column, size in zip(tab.columns, sizes):
                column.width = size
            for n, cells in enumerate([head] + rows):
                row = tab.add_row()
                props = row._tr.get_or_add_trPr()
                props.append(OxmlElement("w:cantSplit"))
                if n == 0:
                    props.append(OxmlElement("w:tblHeader"))
                for cell, text, size in zip(row.cells, cells, sizes):
                    cell.width = size
                    par = cell.paragraphs[0]
                    rich(par, f"<b>{text}</b>" if n == 0 else str(text), 10, "FFFFFF" if n == 0 else None)
                    par.paragraph_format.space_before = par.paragraph_format.space_after = Pt(2)
                    par.paragraph_format.keep_with_next = n < len(rows) and len(rows) < 9
                    shade(cell._tc.get_or_add_tcPr(), "1B3A4B" if n == 0 else "F7FAFB" if n % 2 else "E8F1F4")
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
    out.parent.mkdir(exist_ok=True)
    doc.save(out)
    print("Wrote", out)
