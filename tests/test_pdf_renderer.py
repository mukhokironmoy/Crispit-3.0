# tests/test_pdf_renderer.py

from pathlib import Path

from engine.pdf_renderer import render_summary_pdf


# =========================
# SAMPLE FIXTURES
# =========================

def sample_crisp():
    return {
        "video_title": "Test Video Crisp",
        "channel_name": "Test Channel",
        "video_url": "https://example.com",
        "mode": "pdf_crisp",
        "points": ["Point 1", "Point 2", "Point 3"],
    }


def sample_medium():
    return {
        "video_title": "Test Video Medium",
        "channel_name": "Test Channel",
        "video_url": "https://example.com",
        "mode": "pdf_medium",
        "sections": [
            {
                "title": "Section 1",
                "points": ["A", "B"],
            }
        ],
        "key_takeaways": ["Takeaway 1"],
    }


def sample_detailed():
    return {
        "video_title": "Test Video Detailed",
        "channel_name": "Test Channel",
        "video_url": "https://example.com",
        "mode": "pdf_detailed",
        "sections": [
            {
                "title": "Deep Section",
                "points": ["X", "Y", "Z"],
            }
        ],
        "key_takeaways": ["Final Insight"],
    }


# =========================
# TESTS
# =========================

def test_creates_output_dir(tmp_path):
    out_dir = tmp_path / "pdfs"

    pdf_path = render_summary_pdf(sample_crisp(), str(out_dir))

    assert Path(out_dir).exists()
    assert Path(pdf_path).exists()


def test_pdf_crisp_non_empty(tmp_path):
    pdf_path = render_summary_pdf(sample_crisp(), str(tmp_path))

    p = Path(pdf_path)

    assert pdf_path.endswith(".pdf")
    assert p.exists()
    assert p.stat().st_size > 0
    assert p.read_bytes().startswith(b"%PDF")
    assert p.resolve().is_relative_to(tmp_path.resolve())


def test_pdf_medium_non_empty(tmp_path):
    pdf_path = render_summary_pdf(sample_medium(), str(tmp_path))

    p = Path(pdf_path)

    assert p.exists()
    assert p.stat().st_size > 0
    assert p.read_bytes().startswith(b"%PDF")
    assert p.resolve().is_relative_to(tmp_path.resolve())


def test_pdf_detailed_non_empty(tmp_path):
    pdf_path = render_summary_pdf(sample_detailed(), str(tmp_path))

    p = Path(pdf_path)

    assert p.exists()
    assert p.stat().st_size > 0
    assert p.read_bytes().startswith(b"%PDF")
    assert p.resolve().is_relative_to(tmp_path.resolve())


def test_safe_filename_generation(tmp_path):
    bad_title = "This is a VERY long / unsafe \\ title ??? with ### symbols !!! " * 5

    data = sample_crisp()
    data["video_title"] = bad_title

    pdf_path = render_summary_pdf(data, str(tmp_path))

    filename = Path(pdf_path).name

    assert "/" not in filename
    assert "\\" not in filename
    assert " " not in filename
    assert len(filename) < 150  # sanity limit


def test_path_stays_inside_output_dir(tmp_path):
    pdf_path = render_summary_pdf(sample_crisp(), str(tmp_path))

    assert Path(pdf_path).resolve().is_relative_to(tmp_path.resolve())