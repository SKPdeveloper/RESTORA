import io
from django.conf import settings
from django.core.files.base import ContentFile
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                 Table, TableStyle, PageBreak)
from reportlab.lib.units import mm
from reportlab.lib import colors

FONT_PATH = settings.BASE_DIR / 'static' / 'fonts'
pdfmetrics.registerFont(TTFont('DejaVu', str(FONT_PATH / 'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('DejaVuBold', str(FONT_PATH / 'DejaVuSans-Bold.ttf')))
pdfmetrics.registerFont(TTFont('DejaVuOblique', str(FONT_PATH / 'DejaVuSans-Oblique.ttf')))

CONCRETE = colors.HexColor('#2B2B2E')
STEEL = colors.HexColor('#5C636B')
GLASS = colors.HexColor('#E8ECEF')
COPPER = colors.HexColor('#B87333')
WHITE = colors.HexColor('#FFFFFF')


class PDFBuilder:
    """Базовий клас генератора PDF з кириличним шрифтом."""

    def __init__(self, filename: str, title: str = None):
        self.filename = filename
        self.buffer = io.BytesIO()
        self.doc = SimpleDocTemplate(
            self.buffer, pagesize=A4,
            topMargin=20*mm, bottomMargin=20*mm,
            leftMargin=18*mm, rightMargin=18*mm,
            title=title or filename,
        )
        self.story = []
        self.styles = self._build_styles()

    def _build_styles(self):
        return {
            'h1': ParagraphStyle('h1', fontName='DejaVuBold', fontSize=18,
                                  textColor=CONCRETE, spaceAfter=10),
            'h2': ParagraphStyle('h2', fontName='DejaVuBold', fontSize=13,
                                  textColor=STEEL, spaceAfter=6),
            'body': ParagraphStyle('body', fontName='DejaVu', fontSize=10,
                                    leading=14, textColor=CONCRETE),
            'small': ParagraphStyle('small', fontName='DejaVu', fontSize=8,
                                     leading=10, textColor=STEEL),
            'accent': ParagraphStyle('accent', fontName='DejaVuBold',
                                      fontSize=10, textColor=COPPER),
        }

    def grid_table(self, headers: list, rows: list[list], col_widths=None):
        data = [[Paragraph(h, self.styles['small']) for h in headers]]
        for row in rows:
            data.append([Paragraph(str(cell), self.styles['body'])
                          for cell in row])
        t = Table(data, colWidths=col_widths, repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), CONCRETE),
            ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'DejaVuBold'),
            ('FONTNAME', (0, 1), (-1, -1), 'DejaVu'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, STEEL),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, GLASS]),
        ]))
        self.story.append(t)
        self.story.append(Spacer(1, 5*mm))

    def build(self) -> ContentFile:
        self.doc.build(self.story,
                       onFirstPage=self._page_decoration,
                       onLaterPages=self._page_decoration)
        self.buffer.seek(0)
        return ContentFile(self.buffer.read(), name=self.filename)

    def _page_decoration(self, canvas, doc):
        canvas.saveState()
        canvas.setFillColor(COPPER)
        canvas.rect(0, A4[1] - 8*mm, A4[0], 3, fill=1, stroke=0)
        canvas.setFont('DejaVu', 8)
        canvas.setFillColor(STEEL)
        canvas.drawRightString(A4[0] - 18*mm, 12*mm,
                                f'Сторінка {doc.page}')
        canvas.drawString(18*mm, 12*mm,
                           'RESTORA · Система обліку реставраційних робіт')
        canvas.restoreState()
