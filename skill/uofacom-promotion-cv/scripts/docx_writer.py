"""Minimal .docx writer using only the Python standard library.

No third-party packages are needed, so this runs in any chat app that can
execute Python (Claude.ai, ChatGPT, Gemini, a laptop).

A run is either a plain string or a tuple (text, style) where style is a dict
with any of: b (bold), i (italic), sup (superscript), hl (highlight colour,
e.g. "yellow"), color (hex, e.g. "666666"). "\n" inside text becomes a line
break and "\t" a tab.
"""
import datetime
import os
import re
import zipfile
from xml.sax.saxutils import escape as _xml_escape

# Characters XML 1.0 does not allow (control characters, lone surrogates, U+FFFE/U+FFFF). Text copied
# from PDFs and Word files can carry them; one of them makes Word refuse the whole file.
_XML_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def escape(text):
    """XML-escape text and drop characters XML 1.0 cannot hold."""
    return _xml_escape(_XML_BAD.sub("", "" if text is None else str(text)))

TWIP = 1440  # twips per inch


def _build_time():
    """UTC build time; SOURCE_DATE_EPOCH makes output byte-identical across runs."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        return datetime.datetime.fromtimestamp(int(epoch), datetime.timezone.utc)
    return datetime.datetime.now(datetime.timezone.utc)


def _rpr(style):
    if not style:
        return ""
    parts = []
    if style.get("b"):
        parts.append("<w:b/>")
    if style.get("i"):
        parts.append("<w:i/>")
    if style.get("color"):
        parts.append(f'<w:color w:val="{style["color"]}"/>')
    if style.get("size"):
        parts.append(f'<w:sz w:val="{int(style["size"] * 2)}"/>')
    if style.get("hl"):
        parts.append(f'<w:highlight w:val="{style["hl"]}"/>')
    if style.get("sup"):
        parts.append('<w:vertAlign w:val="superscript"/>')
    return "<w:rPr>" + "".join(parts) + "</w:rPr>" if parts else ""


def _runs(runs):
    out = []
    for run in runs:
        text, style = (run, None) if isinstance(run, str) else run
        rpr = _rpr(style)
        text = "" if text is None else str(text)
        text = text.replace("\x0b", "\n").replace("\x0c", "\n")  # Word soft line break, PDF page break
        lines = text.split("\n")
        for li, line in enumerate(lines):
            if li:
                out.append(f"<w:r>{rpr}<w:br/></w:r>")
            chunks = line.split("\t")
            for ci, chunk in enumerate(chunks):
                if ci:
                    out.append(f"<w:r>{rpr}<w:tab/></w:r>")
                if chunk:
                    out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(chunk)}</w:t></w:r>')
    return "".join(out)


class Document:
    def __init__(self, font="Arial", size_pt=11, margins_in=1.0, footer_text="", title=""):
        self.font = font
        self.size_pt = size_pt
        self.margin = int(margins_in * TWIP)
        self.footer_text = footer_text
        self.title = title
        self.body = []

    # ---- block elements -------------------------------------------------
    def paragraph(self, runs, style=None, left_in=0.0, hanging_in=0.0, tab_in=None,
                  space_before=0, space_after=4, align=None, keep_next=False, keep_lines=False):
        ppr = []
        if style:
            ppr.append(f'<w:pStyle w:val="{style}"/>')
        if keep_next:
            ppr.append("<w:keepNext/>")
        if keep_lines:
            ppr.append("<w:keepLines/>")
        if tab_in is not None:
            ppr.append(f'<w:tabs><w:tab w:val="left" w:pos="{int(tab_in * TWIP)}"/></w:tabs>')
        ppr.append(f'<w:spacing w:before="{space_before * 20}" w:after="{space_after * 20}"/>')
        if left_in or hanging_in:
            ppr.append(f'<w:ind w:left="{int(left_in * TWIP)}" w:hanging="{int(hanging_in * TWIP)}"/>')
        if align:
            ppr.append(f'<w:jc w:val="{align}"/>')
        if isinstance(runs, str):
            runs = [runs]
        self.body.append(f"<w:p><w:pPr>{''.join(ppr)}</w:pPr>{_runs(runs)}</w:p>")

    def heading(self, text, level=1):
        self.paragraph([text], style=f"Heading{level}", keep_next=True,
                       space_before={1: 14, 2: 10, 3: 8}[level], space_after=4)

    def dated_entry(self, date, runs, date_col_in=1.6, indent_in=0.0):
        """Date aligned to the left margin, entry text in a hanging column.

        date is a string or a list of runs (so part of it can be highlighted)."""
        if isinstance(runs, str):
            runs = [runs]
        date_runs = [date or ""] if isinstance(date, str) or date is None else list(date)
        self.paragraph(date_runs + ["\t"] + list(runs), left_in=indent_in + date_col_in,
                       hanging_in=date_col_in, tab_in=indent_in + date_col_in, space_after=4, keep_lines=True)

    def numbered_entry(self, number, runs, indent_in=0.45):
        if isinstance(runs, str):
            runs = [runs]
        self.paragraph([f"{number}.", "\t"] + list(runs), left_in=indent_in,
                       hanging_in=indent_in, tab_in=indent_in, space_after=6, keep_lines=True)

    def note(self, text):
        self.paragraph([(text, {"i": True, "color": "595959"})], space_after=4)

    def table(self, header, rows, widths_in):
        grid = "".join(f'<w:gridCol w:w="{int(w * TWIP)}"/>' for w in widths_in)

        def cell(text, width, bold=False, shade=False):
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="D9D9D9"/>' if shade else ""
            runs = [(text, {"b": True})] if bold else [text]
            return (f'<w:tc><w:tcPr><w:tcW w:w="{int(width * TWIP)}" w:type="dxa"/>{shd}</w:tcPr>'
                    f'<w:p><w:pPr><w:spacing w:before="20" w:after="20"/></w:pPr>{_runs(runs)}</w:p></w:tc>')

        borders = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
                          for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        xml = [f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>{borders}</w:tblBorders>'
               f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
        xml.append('<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' +
                   "".join(cell(h, w, bold=True, shade=True) for h, w in zip(header, widths_in)) + "</w:tr>")
        for row in rows:
            xml.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>" + "".join(cell(c, w) for c, w in zip(row, widths_in)) + "</w:tr>")
        xml.append("</w:tbl>")
        self.body.append("".join(xml))
        self.paragraph([""], space_after=4)

    def page_break(self):
        self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    # ---- package ---------------------------------------------------------
    def _styles(self):
        sz = int(self.size_pt * 2)
        font = escape(self.font)

        def hstyle(n, size, caps=False, border=False):
            bdr = ('<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="404040"/></w:pBdr>'
                   if border else "")
            cap = "<w:caps/>" if caps else ""
            return (f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/>'
                    f'<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
                    f'<w:pPr><w:keepNext/>{bdr}<w:outlineLvl w:val="{n - 1}"/></w:pPr>'
                    f'<w:rPr><w:b/>{cap}<w:sz w:val="{size}"/></w:rPr></w:style>')

        return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}" w:eastAsia="{font}"/>
<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="80" w:line="252" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/>
<w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:sz w:val="{sz + 8}"/></w:rPr></w:style>
{hstyle(1, sz + 4, caps=True, border=True)}
{hstyle(2, sz + 2)}
{hstyle(3, sz).replace('<w:b/>', '<w:b/><w:i/>')}
<w:style w:type="paragraph" w:styleId="Footer"><w:name w:val="footer"/><w:basedOn w:val="Normal"/>
<w:rPr><w:color w:val="595959"/><w:sz w:val="{sz - 4}"/></w:rPr></w:style>
</w:styles>"""

    def _footer(self):
        txt = escape(self.footer_text)
        return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:p><w:pPr><w:pStyle w:val="Footer"/><w:tabs><w:tab w:val="right" w:pos="{12240 - 2 * self.margin}"/></w:tabs></w:pPr>
<w:r><w:t xml:space="preserve">{txt}</w:t></w:r><w:r><w:tab/></w:r>
<w:r><w:t xml:space="preserve">Page </w:t></w:r><w:fldSimple w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple>
<w:r><w:t xml:space="preserve"> of </w:t></w:r><w:fldSimple w:instr=" NUMPAGES "><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p>
</w:ftr>"""

    def save(self, path):
        m = self.margin
        doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
               'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'
               + "".join(self.body) +
               f'<w:sectPr><w:footerReference w:type="default" r:id="rId3"/>'
               f'<w:pgSz w:w="12240" w:h="15840"/>'
               f'<w:pgMar w:top="{m}" w:right="{m}" w:bottom="{m}" w:left="{m}" w:header="720" w:footer="576" w:gutter="0"/>'
               '</w:sectPr></w:body></w:document>')
        built = _build_time()
        now = built.strftime("%Y-%m-%dT%H:%M:%SZ")
        files = {
            "[Content_Types].xml": """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>""",
            "_rels/.rels": """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>""",
            "word/_rels/document.xml.rels": """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>
</Relationships>""",
            "word/settings.xml": """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:defaultTabStop w:val="720"/><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>
</w:settings>""",
            "docProps/core.xml": f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>{escape(self.title)}</dc:title><dc:creator>uofacom-promotion-cv skill</dc:creator>
<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>""",
            "docProps/app.xml": """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>uofacom-promotion-cv</Application></Properties>""",
            "word/styles.xml": self._styles(),
            "word/footer1.xml": self._footer(),
            "word/document.xml": doc,
        }
        stamp = max(built.timetuple()[:6], (1980, 1, 1, 0, 0, 0))
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, content in files.items():
                info = zipfile.ZipInfo(name, date_time=stamp)
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, content)
        return path
