# engine/pdf_renderer.py

import re
import hashlib
from pathlib import Path
from typing import Dict, List

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable
from reportlab.lib.styles import getSampleStyleSheet

from config.logging_setup import get_logger


# =========================
# LOGGER
# =========================

logger = get_logger(__name__)


# =========================
# HELPERS
# =========================

def _slugify(text: str, max_length: int = 80) -> str:
    text = text.lower()

    # remove path separators
    text = text.replace("/", " ").replace("\\", " ")

    # keep alphanumeric, space, hyphen
    text = re.sub(r"[^a-z0-9\s-]", "", text)

    # replace spaces with hyphens
    text = re.sub(r"\s+", "-", text)

    # collapse multiple hyphens
    text = re.sub(r"-{2,}", "-", text)

    text = text.strip("-")

    if len(text) > max_length:
        text = text[:max_length].rstrip("-")

    return text


def _safe_filename(title: str, mode: str, output_dir: Path) -> str:
    base = f"{title}-{mode}"
    slug = _slugify(base)

    short_hash = hashlib.md5(base.encode()).hexdigest()[:6]

    filename = f"{slug}-{short_hash}.pdf"

    full_path = (output_dir / filename).resolve()

    if not str(full_path).startswith(str(output_dir.resolve())):
        logger.error("Unsafe file path detected | path=%s", full_path)
        raise ValueError("Unsafe file path generated")

    return str(full_path)


# =========================
# MAIN FUNCTION
# =========================

def render_summary_pdf(output_json: Dict, output_dir: str = "generated_pdfs") -> str:

    video_title = output_json.get("video_title", "untitled")
    channel_name = output_json.get("channel_name", "unknown")
    video_url = output_json.get("video_url", "")
    mode = output_json.get("mode", "unknown")

    logger.info(
        "Rendering PDF | mode=%s | title=%s",
        mode,
        video_title
    )

    output_path = Path(output_dir)

    # =========================
    # CREATE OUTPUT DIRECTORY
    # =========================
    try:
        output_path.mkdir(parents=True, exist_ok=True)
        logger.debug("Output directory ready | path=%s", output_path)
    except Exception:
        logger.exception("Failed to create output directory | path=%s", output_path)
        raise

    # =========================
    # GENERATE SAFE FILENAME
    # =========================
    try:
        pdf_path = _safe_filename(video_title, mode, output_path)
        logger.debug("Generated filename | path=%s", pdf_path)
    except Exception:
        logger.exception(
            "Failed to generate filename | mode=%s | title=%s",
            mode,
            video_title
        )
        raise

    # =========================
    # REPORTLAB SETUP
    # =========================
    doc = SimpleDocTemplate(pdf_path, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    # =========================
    # TITLE
    # =========================
    elements.append(Paragraph(f"<b>{video_title}</b>", styles["Title"]))
    elements.append(Spacer(1, 10))

    # =========================
    # META INFO
    # =========================
    meta_text = f"{channel_name}"
    if video_url:
        meta_text += f" | {video_url}"

    elements.append(Paragraph(meta_text, styles["Normal"]))
    elements.append(Spacer(1, 15))

    logger.debug("Added title and metadata to PDF")

    # =========================
    # CONTENT RENDERING
    # =========================

    # ---- pdf_crisp ----
    if "points" in output_json:
        points: List[str] = output_json["points"]
        logger.debug("Rendering pdf_crisp | points=%d", len(points))

        bullet_items = [Paragraph(p, styles["Normal"]) for p in points]
        elements.append(ListFlowable(bullet_items, bulletType="bullet"))
        elements.append(Spacer(1, 12))

    # ---- pdf_medium / pdf_detailed ----
    if "sections" in output_json:
        sections = output_json["sections"]
        logger.debug("Rendering sections | count=%d", len(sections))

        for section in sections:
            title = section.get("title", "")
            content = section.get("points", [])

            if title:
                elements.append(Paragraph(f"<b>{title}</b>", styles["Heading2"]))
                elements.append(Spacer(1, 8))

            bullets = [Paragraph(p, styles["Normal"]) for p in content]
            elements.append(ListFlowable(bullets, bulletType="bullet"))
            elements.append(Spacer(1, 12))

    # ---- key_takeaways ----
    if "key_takeaways" in output_json:
        takeaways = output_json["key_takeaways"]
        logger.debug("Rendering key_takeaways | count=%d", len(takeaways))

        elements.append(Paragraph("<b>Key Takeaways</b>", styles["Heading2"]))
        elements.append(Spacer(1, 8))

        bullets = [Paragraph(p, styles["Normal"]) for p in takeaways]
        elements.append(ListFlowable(bullets, bulletType="bullet"))

    # =========================
    # BUILD PDF
    # =========================
    try:
        doc.build(elements)
        logger.info("PDF generated successfully | path=%s", pdf_path)
    except Exception:
        logger.exception(
            "PDF generation failed | mode=%s | title=%s",
            mode,
            video_title
        )
        raise

    return str(Path(pdf_path).resolve())