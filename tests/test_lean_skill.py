"""Smoke tests for the lean publication-figure-design skill."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lib.check_fig import check_figure
from lib.style import apply_venue, list_venues, load_venue, save_rgb_tiff, venue_figsize


def test_all_venues_load():
    venues = list_venues()
    for required in ("_default", "nature", "ccf-a", "acs", "rsc", "iop", "science", "ieee"):
        assert required in venues
        spec = load_venue(required)
        assert spec["dimensions"]["single_col_mm"] > 0
        assert spec["dimensions"]["double_col_mm"] > spec["dimensions"]["single_col_mm"]
        assert spec["typography"]["min_font_pt"] >= 4.5

    for pal in ("soft_line", "soft_bar", "paper_blue", "nmi_pastel"):
        apply_venue("nature", palette=pal)


def test_ccf_a_and_nature_variants():
    neurips = load_venue("ccf-a", variant="neurips")
    assert neurips["dimensions"]["double_col_mm"] == 139.7
    w_in, h_in = venue_figsize("ccf-a", cols="double", aspect=0.5, variant="neurips")
    assert abs(w_in - 5.5) < 0.02
    assert abs(h_in - 2.75) < 0.02

    w_15, _ = venue_figsize("nature", cols="onehalf", aspect=0.6)
    assert abs(w_15 - 120.0 / 25.4) < 0.02


def test_render_and_check_pdf_png_svg_tiff(tmp_path: Path):
    apply_venue("nature", palette="nmi_pastel")
    fig, ax = plt.subplots(figsize=venue_figsize("nature", cols="single", aspect=0.75))
    ax.plot([0, 1, 2], [0.2, 0.8, 0.6], label="Method A")
    ax.set_xlabel("Step")
    ax.set_ylabel("Score")
    ax.legend()

    pdf_path = tmp_path / "fig.pdf"
    png_path = tmp_path / "fig.png"
    svg_path = tmp_path / "fig.svg"
    tiff_rgb_path = tmp_path / "fig_rgb.tiff"
    tiff_rgba_path = tmp_path / "fig_rgba.tiff"

    fig.savefig(pdf_path)
    fig.savefig(png_path, dpi=300)
    fig.savefig(svg_path)
    save_rgb_tiff(fig, tiff_rgb_path, dpi=300)
    fig.savefig(tiff_rgba_path, dpi=300)  # Matplotlib writes RGBA TIFF by default
    plt.close(fig)

    assert check_figure(pdf_path, venue="nature", cols="single")["status"] in ("pass", "warn")
    assert check_figure(png_path, venue="nature", cols="single")["status"] in ("pass", "warn")
    assert check_figure(svg_path, venue="nature", cols="single")["status"] in ("pass", "warn")

    rgb_res = check_figure(tiff_rgb_path, venue="nature", cols="single")
    assert rgb_res["status"] in ("pass", "warn"), rgb_res
    assert rgb_res["info"]["has_alpha"] is False

    rgba_res = check_figure(tiff_rgba_path, venue="nature", cols="single")
    assert rgba_res["status"] == "fail"
    assert any("Alpha channel" in e for e in rgba_res["errors"])


def test_svg_overlap_detection(tmp_path: Path):
    bad_svg = tmp_path / "overlap.svg"
    bad_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="89mm" height="60mm" viewBox="0 0 252 170">'
        '<text x="50" y="50" font-size="8">Label One</text>'
        '<text x="52" y="51" font-size="8">Label Two</text>'
        '</svg>',
        encoding="utf-8",
    )
    res = check_figure(bad_svg, venue="nature", cols="single")
    assert any("overlapping SVG text" in w for w in res["warnings"]), res
