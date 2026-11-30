"""PDF export functionality for Price3D."""

import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from price3d.constants import COMPANY_LOGO_FILE, TICK_FILE
from price3d.languages import tr
from price3d.utils import euro, load_settings


# Colors
DARK_BG = HexColor("#1a1a2e")
CARD_BG = HexColor("#16213e")
ACCENT = HexColor("#0f3460")
GOLD = HexColor("#e94560")
TEXT_LIGHT = HexColor("#eaeaea")
TEXT_MUTED = HexColor("#a0a0a0")
WHITE = HexColor("#ffffff")
LINE_COLOR = HexColor("#2a2a4a")


class PDFExporter:
    """Exports calculation results to PDF."""

    def __init__(self):
        self._register_fonts()

    def _register_fonts(self) -> None:
        """Register fonts for PDF generation."""
        try:
            # Try to register DejaVu Sans if available
            import reportlab.rl_config
            reportlab.rl_config.warnOnMissingFontGlyphs = 0
        except Exception:
            pass

    def export(
        self,
        filepath: str,
        calc_data: Dict,
        profile: Dict,
        logo_path: Optional[str] = None,
        photo_path: Optional[str] = None,
    ) -> None:
        """
        Export calculation to PDF.

        Args:
            filepath: Output PDF path
            calc_data: Dictionary with calculation results
            profile: Printer profile used
            logo_path: Optional company logo path
            photo_path: Optional project photo path
        """
        c = canvas.Canvas(filepath, pagesize=A4)
        width, height = A4

        # Draw background
        c.setFillColor(DARK_BG)
        c.rect(0, 0, width, height, fill=True, stroke=False)

        # Load company settings for logo
        settings = load_settings()
        company_name = settings.get("company_name", "")
        saved_logo = settings.get("company_logo", "")

        # Determine logo to use
        final_logo = logo_path or (str(COMPANY_LOGO_FILE) if saved_logo and COMPANY_LOGO_FILE.exists() else None)

        y = height - 20 * mm

        # Header with logo and company name
        y = self._draw_header(c, width, y, company_name, final_logo)

        # Title
        y = self._draw_title(c, width, y)

        # Order info (date, printer, time, pieces)
        y = self._draw_order_info(c, width, y, calc_data, profile)

        # Cost breakdown sections
        y = self._draw_print_data(c, width, y, calc_data)
        y = self._draw_print_costs(c, width, y, calc_data)

        # Extras if any
        if calc_data.get("extras"):
            y = self._draw_extra_items(c, width, y, calc_data["extras"])

        # Totals
        y = self._draw_totals(c, width, y, calc_data)

        # Project photo
        if photo_path and Path(photo_path).exists():
            y = self._draw_photo(c, width, y, photo_path)

        # Disclaimer and acceptance
        self._draw_footer(c, width, y)

        c.save()

    def _draw_header(
        self, c: canvas.Canvas, width: float, y: float, company_name: str, logo_path: Optional[str]
    ) -> float:
        """Draw header with logo and company name."""
        left_margin = 20 * mm
        logo_size = 30 * mm

        # Logo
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
                # Save temp square version
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    img.save(tmp.name, "PNG")
                    c.drawImage(tmp.name, left_margin, y - logo_size, logo_size, logo_size, mask="auto")
                    os.unlink(tmp.name)
            except Exception:
                pass

        # Company name
        c.setFillColor(TEXT_LIGHT)
        c.setFont("Helvetica-Bold", 16)
        name_x = left_margin + logo_size + 8 * mm
        c.drawString(name_x, y - 6 * mm, company_name or tr("header"))

        # Version/date on right
        c.setFont("Helvetica", 8)
        c.setFillColor(TEXT_MUTED)
        c.drawRightString(width - 20 * mm, y - 2 * mm, f"Price3D v{tr('about_version', v='')}")

        return y - logo_size - 6 * mm

    def _draw_title(self, c: canvas.Canvas, width: float, y: float) -> float:
        """Draw document title."""
        c.setFillColor(GOLD)
        c.setFont("Helvetica-Bold", 20)
        c.drawCentredString(width / 2, y, tr("pdf_doc_title"))

        # Decorative line
        c.setStrokeColor(GOLD)
        c.setLineWidth(2)
        c.line(50 * mm, y - 4 * mm, width - 50 * mm, y - 4 * mm)

        return y - 12 * mm

    def _draw_order_info(
        self, c: canvas.Canvas, width: float, y: float, calc_data: Dict, profile: Dict
    ) -> float:
        """Draw order information section."""
        left = 20 * mm
        right = width - 20 * mm
        col_width = (right - left) / 2

        c.setFont("Helvetica", 10)
        c.setFillColor(TEXT_LIGHT)

        # Date
        date_str = datetime.now().strftime("%d/%m/%Y")
        c.drawString(left, y, f"{tr('pdf_date')}: {date_str}")

        # Printer
        c.drawString(left + col_width, y, f"{tr('r_printer')}: {profile.get('name', '')}")

        y -= 7 * mm

        # Time
        time_str = calc_data.get("time_str", "")
        c.drawString(left, y, f"{tr('r_time')}: {time_str}")

        # Pieces/Prints
        if calc_data.get("mode") == "multi":
            c.drawString(left + col_width, y, f"{tr('r_prints')}: {calc_data.get('num_prints', 1)}  |  {tr('r_objects')}: {calc_data.get('total_objects', 1)}")
        else:
            c.drawString(left + col_width, y, f"{tr('r_pieces')}: {calc_data.get('pieces', 1)}")

        return y - 10 * mm

    def _draw_print_data(self, c: canvas.Canvas, width: float, y: float, calc_data: Dict) -> float:
        """Draw print data section."""
        left = 20 * mm
        right = width - 20 * mm

        # Section title
        c.setFillColor(GOLD)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(left, y, tr("group_print_data"))
        y -= 8 * mm

        # Content
        c.setFillColor(CARD_BG)
        c.rect(left, y - 2 * mm, right - left, 14 * mm, fill=True, stroke=False)
        c.setFillColor(TEXT_LIGHT)
        c.setFont("Helvetica", 10)

        # Time
        c.drawString(left + 3 * mm, y + 6 * mm, f"{tr('r_time')}: {calc_data.get('time_str', '')}")

        # Filament
        filament_text = f"{tr('r_material')} ({tr('r_pieces')}): {euro(calc_data.get('material_cost', 0))}"
        c.drawString(left + 3 * mm, y - 2 * mm, filament_text)

        return y - 14 * mm

    def _draw_print_costs(self, c: canvas.Canvas, width: float, y: float, calc_data: Dict) -> float:
        """Draw print costs section."""
        left = 20 * mm
        right = width - 20 * mm

        # Section title
        c.setFillColor(GOLD)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(left, y, tr("group_print_costs"))
        y -= 8 * mm

        costs = [
            (tr("r_energy"), calc_data.get("energy_cost", 0)),
            ("Usura/ammortamento", calc_data.get("usura_cost", 0)),
            (tr("scarti"), calc_data.get("scarti_amount", 0)),
            (tr("ricarico"), calc_data.get("ricarico_amount", 0)),
        ]

        # Draw costs rows
        for i, (label, amount) in enumerate(costs):
            c.setFillColor(CARD_BG if i % 2 == 0 else ACCENT)
            c.rect(left, y - 2 * mm, right - left, 7 * mm, fill=True, stroke=False)
            c.setFillColor(TEXT_LIGHT)
            c.setFont("Helvetica", 10)
            c.drawString(left + 3 * mm, y + 2 * mm, label)
            c.drawRightString(right - 3 * mm, y + 2 * mm, euro(amount))
            y -= 9 * mm

        return y - 4 * mm

    def _draw_extra_items(self, c: canvas.Canvas, width: float, y: float, extras: List[Dict]) -> float:
        """Draw extra items section."""
        left = 20 * mm
        right = width - 20 * mm

        c.setFillColor(GOLD)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(left, y, tr("group_extras"))
        y -= 8 * mm

        total_extras = 0
        for extra in extras:
            name = extra.get("name", "")
            price = extra.get("price", 0)
            total_extras += price

            c.setFillColor(CARD_BG)
            c.rect(left, y - 2 * mm, right - left, 7 * mm, fill=True, stroke=False)
            c.setFillColor(TEXT_LIGHT)
            c.setFont("Helvetica", 10)
            c.drawString(left + 3 * mm, y + 2 * mm, name)
            c.drawRightString(right - 3 * mm, y + 2 * mm, euro(price))
            y -= 9 * mm

        # Extras total
        c.setFillColor(ACCENT)
        c.rect(left, y - 2 * mm, right - left, 7 * mm, fill=True, stroke=False)
        c.setFillColor(GOLD)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(left + 3 * mm, y + 2 * mm, tr("r_subtotal_total"))
        c.drawRightString(right - 3 * mm, y + 2 * mm, euro(total_extras))
        y -= 9 * mm

        return y - 4 * mm

    def _draw_totals(self, c: canvas.Canvas, width: float, y: float, calc_data: Dict) -> float:
        """Draw final totals."""
        left = 20 * mm
        right = width - 20 * mm

        # Grand total
        c.setFillColor(GOLD)
        c.rect(left, y - 4 * mm, right - left, 12 * mm, fill=True, stroke=False)
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(left + 5 * mm, y + 2 * mm, tr("r_total"))
        c.drawRightString(right - 5 * mm, y + 2 * mm, euro(calc_data.get("grand_total", 0)))

        return y - 18 * mm

    def _draw_photo(self, c: canvas.Canvas, width: float, y: float, photo_path: str) -> float:
        """Draw project photo."""
        if y < 60 * mm:
            return y  # Not enough space

        try:
            img = Image.open(photo_path)
            img_w, img_h = img.size
            max_w = width - 40 * mm
            max_h = 80 * mm

            # Scale to fit
            ratio = min(max_w / img_w, max_h / img_h)
            draw_w = img_w * ratio
            draw_h = img_h * ratio

            x = (width - draw_w) / 2

            # Save temp resized version
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                img_resized = img.resize((int(draw_w), int(draw_h)), Image.Resampling.LANCZOS)
                img_resized.save(tmp.name, "PNG")
                c.drawImage(tmp.name, x, y - draw_h, draw_w, draw_h, mask="auto")
                os.unlink(tmp.name)

            # Caption
            c.setFillColor(TEXT_MUTED)
            c.setFont("Helvetica-Oblique", 9)
            c.drawCentredString(width / 2, y - draw_h - 4 * mm, tr("pdf_project_photo"))

            return y - draw_h - 10 * mm
        except Exception:
            return y

    def _draw_footer(self, c: canvas.Canvas, width: float, y: float) -> None:
        """Draw disclaimer and acceptance line."""
        left = 20 * mm
        right = width - 20 * mm

        # Disclaimer
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica-Oblique", 8)
        disclaimer = tr("pdf_disclaimer")
        c.drawString(left, y, disclaimer)

        y -= 10 * mm

        # Acceptance line
        c.setFillColor(TEXT_LIGHT)
        c.setFont("Helvetica", 9)
        c.drawString(left, y, tr("pdf_client_note"))

        y -= 8 * mm

        # Signature line
        c.setStrokeColor(LINE_COLOR)
        c.setLineWidth(0.5)
        c.line(left, y, right, y)
        c.setFont("Helvetica", 8)
        c.setFillColor(TEXT_MUTED)
        c.drawString(left, y - 4 * mm, "Firma / Signature")