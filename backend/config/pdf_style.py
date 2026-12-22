"""Common, print-friendly layout for Flotish PDF exports."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


REGULAR = "DejaVuSans"
BOLD = "DejaVuSans-Bold"
INK = colors.HexColor("#302620")
ACCENT = colors.HexColor("#725543")
MUTED = colors.HexColor("#786C62")
LINE = colors.HexColor("#E5DDD5")
HEADER = colors.HexColor("#EFE8E0")
CARD = colors.HexColor("#F5F0EA")
STRIPE = colors.HexColor("#FCFAF8")


def register_fonts():
    roots = (
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/dejavu"),
    )
    for name in (REGULAR, BOLD):
        if name in pdfmetrics.getRegisteredFontNames():
            continue
        path = next(
            (root / f"{name}.ttf" for root in roots if (root / f"{name}.ttf").is_file()),
            None,
        )
        if path is None:
            raise RuntimeError(
                "Nie znaleziono czcionki DejaVu Sans. "
                "Zainstaluj fonts-dejavu-core w obrazie backendu."
            )
        pdfmetrics.registerFont(TTFont(name, str(path)))

    pdfmetrics.registerFontFamily(REGULAR, normal=REGULAR, bold=BOLD,
                                 italic=REGULAR, boldItalic=BOLD)


def pdf_text(value):
    """Treat user-entered values as text, never ReportLab markup."""
    if value is None:
        return ""
    return escape(str(value)).replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br/>")


def text_style(name, *, size=9, bold=False, color=INK, **options):
    return ParagraphStyle(
        name,
        fontName=BOLD if bold else REGULAR,
        fontSize=size,
        leading=size * 1.35,
        textColor=color,
        splitLongWords=1,
        **options,
    )


class FlotishPdf:
    def __init__(self, *, title, heading, subject, subtitle="", pagesize=A4):
        register_fonts()
        self.output = BytesIO()
        self.heading = heading
        self.generated_at = timezone.localtime(timezone.now())
        self.document = SimpleDocTemplate(
            self.output,
            pagesize=pagesize,
            leftMargin=16 * mm,
            rightMargin=16 * mm,
            topMargin=23 * mm,
            bottomMargin=20 * mm,
            title=title,
            author="Flotish",
        )
        # SimpleDocTemplate's frame adds six points of padding on each side.
        self.width = self.document.width - 12
        self.story = [
            Paragraph(pdf_text(subject), text_style("FlotishTitle", size=23, bold=True)),
        ]
        if subtitle:
            self.story.append(
                Paragraph(pdf_text(subtitle), text_style("FlotishSubtitle", size=11, color=MUTED, spaceBefore=3))
            )
        self.story.append(Spacer(1, 6))

    def _page(self, canvas, document):
        canvas.saveState()
        page_width, page_height = document.pagesize
        left = document.leftMargin + 6
        right = page_width - document.rightMargin - 6
        canvas.setFillColor(ACCENT)
        canvas.rect(0, page_height - 5, page_width, 5, stroke=0, fill=1)
        canvas.setFont(BOLD, 18)
        canvas.drawString(left, page_height - 40, "flotish")
        canvas.setFont(BOLD, 9)
        canvas.drawRightString(right, page_height - 38, self.heading)
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.5)
        canvas.line(left, 43, right, 43)
        canvas.setFillColor(MUTED)
        canvas.setFont(REGULAR, 8)
        timestamp = self.generated_at.strftime("%d.%m.%Y %H:%M")
        canvas.drawString(left, 30, f"Raport wygenerowano w systemie Flotish: {timestamp}")
        canvas.drawRightString(right, 30, f"Strona {document.page}")
        canvas.restoreState()

    def section(self, label):
        # Reserve room for the heading, rule, and first table rows, without
        # grouping an entire multi-page table in a KeepTogether.
        self.story.append(CondPageBreak(78))
        self.story.append(Paragraph(
            pdf_text(label),
            text_style("FlotishSection", size=13, bold=True, spaceBefore=10, spaceAfter=3),
        ))
        self.story.append(HRFlowable(width="100%", thickness=0.6, color=LINE, spaceAfter=4))

    def text(self, value, *, bold=False, right=False):
        self.story.append(Paragraph(
            pdf_text(value),
            text_style("FlotishText", bold=bold, spaceBefore=4,
                       **({"alignment": TA_RIGHT} if right else {})),
        ))

    def details(self, pairs, *, cards=False):
        """Two columns of label/value pairs; wrap all text, including long IDs."""
        pairs = list(pairs)
        if not pairs:
            return
        gap = 14
        half = (self.width - gap) / 2
        value_style = text_style("FlotishValue", size=12 if cards else 10)
        rows = []
        for i in range(0, len(pairs), 2):
            cells = []
            for label, value in pairs[i:i + 2]:
                markup = (
                    f'<font size="8" color="#786C62">{pdf_text(label)}</font>'
                    f'<br/><b>{pdf_text(value)}</b>'
                )
                cells.append(Paragraph(markup, value_style))
            rows.append([cells[0], "", cells[1] if len(cells) == 2 else ""])
        commands = [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9 if cards else 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9 if cards else 0),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
        for i in range(len(rows)):
            if cards and not rows[i][2]:
                commands.extend([
                    ("SPAN", (0, i), (2, i)),
                    ("BACKGROUND", (0, i), (2, i), CARD),
                    ("LINEBELOW", (0, i), (2, i), 2, colors.white),
                ])
                continue
            for col in (0, 2):
                if not rows[i][col]:
                    continue
                if cards:
                    commands.append(("BACKGROUND", (col, i), (col, i), CARD))
                    commands.append(("LINEBELOW", (col, i), (col, i), 2, colors.white))
                else:
                    commands.append(("LINEBELOW", (col, i), (col, i), 0.4, LINE))
        table = Table(rows, colWidths=[half, gap, half], hAlign="LEFT", splitByRow=1, splitInRow=1)
        table.setStyle(TableStyle(commands))
        self.story.append(table)

    def multiline(self, *values):
        """A wrapped cell with multiple literal text lines."""
        return Paragraph(
            "<br/>".join(pdf_text(value) for value in values),
            text_style("FlotishCell", size=8.3),
        )

    def table(self, headers, rows, weights, *, right_columns=()):
        """Full-width tables with repeated headers and wrapped cell contents."""
        header_style = text_style("FlotishTableHeader", size=8.2, bold=True)
        right_header_style = text_style("FlotishTableHeaderRight", size=8.2, bold=True, alignment=TA_RIGHT)
        cell_style = text_style("FlotishTableCell", size=8.3)
        right_style = text_style("FlotishNumber", size=8.3, alignment=TA_RIGHT)
        data = [[
            Paragraph(pdf_text(value), right_header_style if i in right_columns else header_style)
            for i, value in enumerate(headers)
        ]]
        for row in rows:
            data.append([
                value if isinstance(value, Paragraph) else Paragraph(
                    pdf_text(value), right_style if i in right_columns else cell_style
                )
                for i, value in enumerate(row)
            ])
        table = Table(
            data,
            colWidths=[self.width * weight / sum(weights) for weight in weights],
            repeatRows=1,
            hAlign="LEFT",
            splitByRow=1,
            splitInRow=1,
        )
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("BACKGROUND", (0, 0), (-1, 0), HEADER),
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, LINE),
            ("LINEBELOW", (0, -1), (-1, -1), 0.6, LINE),
        ]))
        if len(data) > 1:
            table.setStyle(TableStyle([("ROWBACKGROUNDS", (0, 1), (-1, -1), [STRIPE, colors.white])]))
        self.story.append(table)

    def build(self):
        self.document.build(self.story, onFirstPage=self._page, onLaterPages=self._page)
        self.output.seek(0)
        return self.output
