"""Word (.docx) export functionality for Price3D."""

import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.shared import Pt, Cm, RGBColor, Inches, Emu
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml
from PIL import Image

from price3d.constants import COMPANY_LOGO_FILE
from price3d.languages import tr
from price3d.utils import euro, load_settings


# Colors (RGB)
DARK_BG = RGBColor(0x1a, 0x1a, 0x2e)
CARD_BG = RGBColor(0x16, 0x21, 0x3e)
ACCENT = RGBColor(0x0f, 0x34, 0x60)
GOLD = RGBColor(0xe9, 0x45, 0x60)
TEXT_LIGHT = RGBColor(0xea, 0xea, 0xea)
TEXT_MUTED = RGBColor(0xa0, 0xa0, 0xa0)
WHITE = RGBColor(0xff, 0xff, 0xff)
LINE_COLOR = RGBColor(0x2a, 0x2a, 0x4a)


def _set_cell_shading(cell, color: RGBColor) -> None:
    """Set background color for a table cell."""
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color[0]:02x}{color[1]:02x}{color[2]:02x}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_border(cell, **kwargs) -> None:
    """Set border for a table cell."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = parse_xml(f'<w:tcBorders {nsdecls("w")}></w:tcBorders>')
    for edge, attrs in kwargs.items():
        element = parse_xml(
            f'<w:{edge} {nsdecls("w")} w:val="{attrs.get("val", "single")}" '
            f'w:sz="{attrs.get("sz", "4")}" w:space="0" '
            f'w:color="{attrs.get("color", "000000")}"/>'
        )
        tcBorders.append(element)
    tcPr.append(tcBorders)


def _add_paragraph_with_style(doc, text: str, font_size: int = 10, bold: bool = False,
                               color: RGBColor = TEXT_LIGHT, alignment: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT,
                               space_after: Pt = Pt(0), space_before: Pt = Pt(0),
                               font_name: str = "Calibri") -> None:
    """Add a styled paragraph to the document."""
    p = doc.add_paragraph()
    p.alignment = alignment
    p.paragraph_format.space_after = space_after
    p.paragraph_format.space_before = space_before
    run = p.add_run(text)
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font_name


class DocxExporter:
    """Exports calculation results to Word (.docx)."""

    def export(
        self,
        filepath: str,
        calc_data: Dict,
        profile: Dict,
        logo_path: Optional[str] = None,
        photo_path: Optional[str] = None,
    ) -> None:
        """
        Export calculation to Word document.

        Args:
            filepath: Output .docx path
            calc_data: Dictionary with calculation results
            profile: Printer profile used
            logo_path: Optional company logo path
            photo_path: Optional project photo path
        """
        doc = Document()

        # Set default font
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)
        font.color.rgb = TEXT_LIGHT

        # Set page background color (via section properties)
        # Note: Word doesn't support page background color easily without XML manipulation
        # We'll use tables with shaded cells for visual sections

        # Set margins
        for section in doc.sections:
            section.top_margin = Cm(2)
            section.bottom_margin = Cm(2)
            section.left_margin = Cm(2)
            section.right_margin = Cm(2)

        # Load company settings
        settings = load_settings()
        company_name = settings.get("company_name", "")
        saved_logo = settings.get("company_logo", "")

        # Determine logo to use
        final_logo = logo_path or (str(COMPANY_LOGO_FILE) if saved_logo and COMPANY_LOGO_FILE.exists() else None)

        # Header: Logo and company name
        self._add_header(doc, company_name, final_logo)

        # Title
        self._add_title(doc)

        # Order info
        self._add_order_info(doc, calc_data, profile)

        # Cost breakdown groups
        self._add_print_data(doc, calc_data)
        self._add_print_costs(doc, calc_data)

        # Extras if any
        if calc_data.get("extras"):
            self._add_extra_items(doc, calc_data["extras"])

        # Totals
        self._add_totals(doc, calc_data)

        # Project photo
        if photo_path and Path(photo_path).exists():
            self._add_photo(doc, photo_path)

        # Footer: Disclaimer and acceptance
        self._add_footer(doc)

        doc.save(filepath)

    def _add_header(self, doc: Document, company_name: str, logo_path: Optional[str]) -> None:
        """Add header with logo and company name."""
        # Create a table for header layout (logo left, name right)
        table = doc.add_table(rows=1, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        # Remove default borders
        for row in table.rows:
            for cell in row.cells:
                _set_cell_border(cell, top={"val": "none"}, bottom={"val": "none"},
                                left={"val": "none"}, right={"val": "none"})

        # Logo cell
        logo_cell = table.cell(0, 0)
        logo_cell.width = Cm(3.5)
        if logo_path and Path(logo_path).exists():
            try:
                img = Image.open(logo_path)
                # Make square
                w, h = img.size
                if w != h:
                    size = min(w, h)
                    left = (w - size) // 2
                    top = (h - size) // 2
                    img = img.crop((left, top, left + size, top + size))
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    img.save(tmp.name, "PNG")
                    logo_paragraph = logo_cell.paragraphs[0]
                    logo_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    logo_paragraph.add_run().add_picture(tmp.name, width=Cm(3))
                    os.unlink(tmp.name)
            except Exception:
                pass

        # Company name cell
        name_cell = table.cell(0, 1)
        name_cell.width = Cm(14)
        p = name_cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(company_name or tr("header"))
        run.font.size = Pt(18)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x4a, 0x90, 0xd9)
        run.font.name = "Calibri"

        # Add spacing after header
        doc.add_paragraph()

    def _add_title(self, doc: Document) -> None:
        """Add document title."""
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(tr("pdf_doc_title"))
        run.font.size = Pt(22)
        run.font.bold = True
        run.font.color.rgb = GOLD
        run.font.name = "Calibri"
        p.paragraph_format.space_after = Pt(6)

        # Decorative line (using a bordered paragraph)
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(12)
        p2.paragraph_format.space_before = Pt(0)
        # Add bottom border to paragraph
        pPr = p2._p.get_or_add_pPr()
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="1" w:color="e94560"/></w:pBdr>')
        pPr.append(pBdr)

    def _add_order_info(self, doc: Document, calc_data: Dict, profile: Dict) -> None:
        """Add order information section."""
        table = doc.add_table(rows=2, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        # Style the table
        for row in table.rows:
            for cell in row.cells:
                _set_cell_border(cell, top={"val": "none"}, bottom={"val": "none"},
                                left={"val": "none"}, right={"val": "none"})
                _set_cell_shading(cell, DARK_BG)

        # Date and printer
        date_str = datetime.now().strftime("%d/%m/%Y")
        self._set_cell_text(table.cell(0, 0), f"{tr('pdf_date')}: {date_str}", bold=False)
        self._set_cell_text(table.cell(0, 1), f"{tr('r_printer')}: {profile.get('name', '')}", bold=False, align=WD_ALIGN_PARAGRAPH.RIGHT)

        # Time and pieces/prints
        time_str = calc_data.get("time_str", "")
        self._set_cell_text(table.cell(1, 0), f"{tr('r_time')}: {time_str}", bold=False)

        if calc_data.get("mode") == "multi":
            text = f"{tr('r_prints')}: {calc_data.get('num_prints', 1)}  |  {tr('r_objects')}: {calc_data.get('total_objects', 1)}"
        else:
            text = f"{tr('r_pieces')}: {calc_data.get('pieces', 1)}"
        self._set_cell_text(table.cell(1, 1), text, bold=False, align=WD_ALIGN_PARAGRAPH.RIGHT)

        doc.add_paragraph()  # spacing

    def _set_cell_text(self, cell, text: str, bold: bool = False, size: int = 10,
                       color: RGBColor = TEXT_LIGHT, align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT) -> None:
        """Set text in a table cell with formatting."""
        p = cell.paragraphs[0]
        p.alignment = align
        run = p.add_run(text)
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = "Calibri"

    def _add_print_data(self, doc: Document, calc_data: Dict) -> None:
        """Add print data section."""
        # Section title
        p = doc.add_paragraph()
        run = p.add_run(tr("group_print_data"))
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = GOLD
        run.font.name = "Calibri"
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.space_before = Pt(6)

        # Create table
        table = doc.add_table(rows=2, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        # Time
        self._set_cell_text(table.cell(0, 0), f"{tr('r_time')}: {calc_data.get('time_str', '')}", bold=False, size=10, color=TEXT_LIGHT)
        _set_cell_shading(table.cell(0, 0), CARD_BG)
        _set_cell_border(table.cell(0, 0), top={"val": "none"}, bottom={"val": "none"}, left={"val": "none"}, right={"val": "none"})

        # Filament
        filament_text = f"{tr('r_material')} ({tr('r_pieces')}): {euro(calc_data.get('material_cost', 0))}"
        self._set_cell_text(table.cell(1, 0), filament_text, bold=False, size=10, color=TEXT_LIGHT)
        _set_cell_shading(table.cell(1, 0), ACCENT)
        _set_cell_border(table.cell(1, 0), top={"val": "none"}, bottom={"val": "none"}, left={"val": "none"}, right={"val": "none"})

        doc.add_paragraph()  # spacing

    def _add_print_costs(self, doc: Document, calc_data: Dict) -> None:
        """Add print costs section."""
        # Section title
        p = doc.add_paragraph()
        run = p.add_run(tr("group_print_costs"))
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = GOLD
        run.font.name = "Calibri"
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.space_before = Pt(6)

        costs = [
            (tr("r_energy"), calc_data.get("energy_cost", 0)),
            ("Usura/ammortamento", calc_data.get("usura_cost", 0)),
            (tr("scarti"), calc_data.get("scarti_amount", 0)),
            (tr("ricarico"), calc_data.get("ricarico_amount", 0)),
        ]

        table = doc.add_table(rows=len(costs), cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        for i, (label, amount) in enumerate(costs):
            cell_label = table.cell(i, 0)
            cell_value = table.cell(i, 1)

            bg_color = CARD_BG if i % 2 == 0 else ACCENT
            _set_cell_shading(cell_label, bg_color)
            _set_cell_shading(cell_value, bg_color)
            _set_cell_border(cell_label, top={"val": "none"}, bottom={"val": "none"}, left={"val": "none"}, right={"val": "none"})
            _set_cell_border(cell_value, top={"val": "none"}, bottom={"val": "none"}, left={"val": "none"}, right={"val": "none"})

            self._set_cell_text(cell_label, label, bold=(bg_color == ACCENT), size=10,
                               color=GOLD if bg_color == ACCENT else TEXT_LIGHT)
            self._set_cell_text(cell_value, euro(amount), bold=(bg_color == ACCENT), size=10,
                               color=GOLD if bg_color == ACCENT else TEXT_LIGHT,
                               align=WD_ALIGN_PARAGRAPH.RIGHT)

        doc.add_paragraph()  # spacing

    def _add_extra_items(self, doc: Document, extras: List[Dict]) -> None:
        """Add extra items section."""
        # Section title
        p = doc.add_paragraph()
        run = p.add_run(tr("group_extras"))
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = GOLD
        run.font.name = "Calibri"
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.space_before = Pt(6)

        rows = []
        total_extras = 0
        for extra in extras:
            name = extra.get("name", "")
            price = extra.get("price", 0)
            total_extras += price
            rows.append((name, euro(price), CARD_BG))

        # Extras total
        rows.append((tr("r_subtotal_total"), euro(total_extras), ACCENT))

        table = doc.add_table(rows=len(rows), cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        for i, (label, value, bg_color) in enumerate(rows):
            cell_label = table.cell(i, 0)
            cell_value = table.cell(i, 1)

            _set_cell_shading(cell_label, bg_color)
            _set_cell_shading(cell_value, bg_color)
            _set_cell_border(cell_label, top={"val": "none"}, bottom={"val": "none"}, left={"val": "none"}, right={"val": "none"})
            _set_cell_border(cell_value, top={"val": "none"}, bottom={"val": "none"}, left={"val": "none"}, right={"val": "none"})

            self._set_cell_text(cell_label, label, bold=(bg_color == ACCENT), size=10,
                               color=GOLD if bg_color == ACCENT else TEXT_LIGHT)
            self._set_cell_text(cell_value, value, bold=(bg_color == ACCENT), size=10,
                               color=GOLD if bg_color == ACCENT else TEXT_LIGHT,
                               align=WD_ALIGN_PARAGRAPH.RIGHT)

        doc.add_paragraph()  # spacing

    def _add_totals(self, doc: Document, calc_data: Dict) -> None:
        """Add final totals."""
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(12)

        # Create a single-cell table for the total box
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        _set_cell_shading(cell, GOLD)
        _set_cell_border(cell, top={"val": "none"}, bottom={"val": "none"},
                        left={"val": "none"}, right={"val": "none"})

        # Add two paragraphs in the cell
        cell.paragraphs[0].clear()
        p1 = cell.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run1 = p1.add_run(tr("r_total"))
        run1.font.size = Pt(16)
        run1.font.bold = True
        run1.font.color.rgb = WHITE
        run1.font.name = "Calibri"

        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run2 = p2.add_run(euro(calc_data.get("grand_total", 0)))
        run2.font.size = Pt(16)
        run2.font.bold = True
        run2.font.color.rgb = WHITE
        run2.font.name = "Calibri"

        doc.add_paragraph()  # spacing

    def _add_photo(self, doc: Document, photo_path: str) -> None:
        """Add project photo."""
        doc.add_paragraph()  # spacing

        try:
            img = Image.open(photo_path)
            img_w, img_h = img.size
            max_w = Cm(17)
            max_h = Cm(10)

            # Calculate aspect ratio
            ratio = min(max_w / img_w, max_h / img_h)
            draw_w = img_w * ratio
            draw_h = img_h * ratio

            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                img_resized = img.resize((int(draw_w / 0.0264583), int(draw_h / 0.0264583)), Image.Resampling.LANCZOS)
                img_resized.save(tmp.name, "PNG")

                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(2)
                run = p.add_run()
                run.add_picture(tmp.name, width=Emu(int(draw_w * 360000)), height=Emu(int(draw_h * 360000)))

                os.unlink(tmp.name)

            # Caption
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(tr("pdf_project_photo"))
            run.font.size = Pt(9)
            run.font.italic = True
            run.font.color.rgb = TEXT_MUTED
            run.font.name = "Calibri"

        except Exception:
            pass

    def _add_footer(self, doc: Document) -> None:
        """Add disclaimer and acceptance line."""
        doc.add_paragraph()  # spacing

        # Disclaimer
        p = doc.add_paragraph()
        run = p.add_run(tr("pdf_disclaimer"))
        run.font.size = Pt(8)
        run.font.italic = True
        run.font.color.rgb = TEXT_MUTED
        run.font.name = "Calibri"
        p.paragraph_format.space_after = Pt(10)

        # Acceptance note
        p = doc.add_paragraph()
        run = p.add_run(tr("pdf_client_note"))
        run.font.size = Pt(9)
        run.font.color.rgb = TEXT_LIGHT
        run.font.name = "Calibri"
        p.paragraph_format.space_after = Pt(10)

        # Signature line
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        # Add bottom border
        pPr = p._p.get_or_add_pPr()
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="1" w:color="2a2a4a"/></w:pBdr>')
        pPr.append(pBdr)
        run = p.add_run("Firma / Signature")
        run.font.size = Pt(8)
        run.font.color.rgb = TEXT_MUTED
        run.font.name = "Calibri"