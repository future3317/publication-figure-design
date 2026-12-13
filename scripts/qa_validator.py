#!/usr/bin/env python3
"""Publication Figure Design QA Validator — translates references/checklist.md into executable assertions.

Input:  a generated Python plot script (or inline code string)
Output: structured PASS/FAIL/WARN report with line-level issue locations.

Usage:
    python qa_validator.py <script.py>              # validate a file
    python qa_validator.py "<code string>"          # validate inline code
    python qa_validator.py my_fig.py --journal nature  # journal-specific checks

Checks: AP-0 through AP-7, CL-1 through CL-7 (≈20 automated checks).
Pass 2 (VI-1..VI-6) and Pass 3 (VV-1..VV-5) are LLM-executed per checklist.md.
No AI needed for automated checks — runs anywhere Python is installed.
"""

from __future__ import annotations
import argparse, ast, json, math, os, re, sys
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from itertools import chain
from pathlib import Path
from typing import Any, Iterable


@dataclass
class Finding:
    check_id: str
    pass_: bool
    category: str  # "PASS", "FAIL", "WARN"
    message: str
    line: int | None = None  # best-effort line number


# ═══════════════════════════════════════════════════════════
# Pass 0 — Anti-Pattern Scan (AP-0 through AP-7)
# ═══════════════════════════════════════════════════════════

def check_ap0_style_baseline(source: str) -> list[Finding]:
    """Verify the 3 mandatory baseline blocks are present."""
    findings = []

    # Typography baseline
    typo_required = ["font.family", "font.sans-serif", "font.size", "axes.spines.top",
                     "axes.spines.right", "axes.linewidth", "xtick.direction", "legend.frameon"]
    typo_ok = all(kw in source for kw in typo_required)
    findings.append(Finding("AP-0", True,
        "PASS" if typo_ok else "WARN",
        "Typography defaults present" if typo_ok else
        f"Typography defaults are profile-scoped; missing: {', '.join(k for k in typo_required if k not in source)}"))

    # Color baseline
    role_patterns = ["COLOR_ROLES", "PALETTE_ROLES", "semantic color roles", "semantic_color_roles"]
    color_ok = any(p.lower() in source.lower() for p in role_patterns)
    findings.append(Finding("AP-0", color_ok,
        "PASS" if color_ok else "FAIL",
        "Semantic color roles declared" if color_ok else
        "Missing semantic color-role declaration (for example COLOR_ROLES)"))

    # Export baseline
    export_patterns = ["pdf.fonttype", "svg.fonttype", "save_cns_figure"]
    export_ok = "pdf.fonttype" in source and ("42" in source or "'42'" in source or '"42"' in source)
    findings.append(Finding("AP-0", True,
        "PASS" if export_ok else "WARN",
        "Export capability evidence present" if export_ok else
        "Export is checked by the active Export Contract and journal profile"))

    return findings


def check_ap1_default_palette(source: str) -> Finding:
    """Detect default matplotlib/seaborn/ggplot2 palettes."""
    defaults = [
        "cmap='tab10'", "cmap='tab20'", "cmap='jet'", "cmap='rainbow'", "cmap='hsv'",
        "plt.cm.tab10", "plt.cm.tab20", "plt.cm.jet",
        "color_palette('deep')", "color_palette('muted')", "color_palette('pastel')",
        "color_palette('bright')", "color_palette('dark')",
        "palette='deep'", "palette='muted'", "palette='Set1'", "palette='Set2'",
        "scale_color_hue()", "scale_fill_hue()",
        "scale_color_brewer(palette='Set1')", "scale_fill_brewer(palette='Set2')",
        "brewer.pal(n, 'Set1')", "brewer.pal(n, 'Paired')",
    ]
    hits = [d for d in defaults if d in source]
    ok = len(hits) == 0
    return Finding("AP-1", ok,
        "PASS" if ok else "FAIL",
        "No default palette detected" if ok else f"Default palette found: {hits}")


def check_ap2_jet_rainbow(source: str) -> Finding:
    """Detect jet/rainbow/hsv used as colormap."""
    patterns = ["cmap='jet'", "cmap='rainbow'", "cmap='hsv'",
                "cmap=\"jet\"", "cmap=\"rainbow\"", "cmap=\"hsv\""]
    hits = [p for p in patterns if p in source]
    ok = len(hits) == 0
    return Finding("AP-2", ok,
        "PASS" if ok else "FAIL",
        "No jet/rainbow colormap" if ok else f"Jet/rainbow found: {hits}")


def check_ap3_four_sided_borders(source: str) -> Finding:
    """Verify top and right spines are removed."""
    top_off = "spines.top" in source and ("False" in source.split("spines.top", 1)[1][:20] or
                                           "set_visible(False)" in source)
    right_off = "spines.right" in source and ("False" in source.split("spines.right", 1)[1][:20] or
                                               "set_visible(False)" in source)
    ok = top_off and right_off
    return Finding("AP-3", True,
        "PASS" if ok else "WARN",
        "Top/right spines removed" if ok else "Border/grid model is profile-scoped — verify final composition")


def check_ap4_legend_occlusion(source: str) -> Finding:
    """Check legend placement avoids data occlusion."""
    # bbox_to_anchor within 30 chars of .legend( — true external placement
    has_external = bool(re.search(r'\.legend\s*\(.{0,30}bbox_to_anchor', source))
    has_direct = "direct label" in source.lower()
    # In R: theme(legend.position = 'right') or 'bottom' or 'none'
    has_r_external = "legend.position" in source and any(p in source for p in ["'right'", "'bottom'", "'none'"])
    ok = has_external or has_direct or has_r_external
    return Finding("AP-4", ok,
        "PASS" if ok else "WARN",
        "Legend outside plot or direct labeling" if ok else "Legend may occlude data — no bbox_to_anchor or external placement found")


def check_ap5_low_res_export(source: str) -> Finding:
    """Verify vector export + 300dpi raster."""
    has_pdf = ".pdf" in source or "'pdf'" in source or '"pdf"' in source
    has_svg = ".svg" in source or "'svg'" in source or '"svg"' in source
    has_eps = ".eps" in source or "'eps'" in source or '"eps"' in source
    ok = has_pdf or has_svg or has_eps
    return Finding("AP-5", True,
        "PASS" if ok else "WARN",
        "Vector export present" if ok else "No vector export (PDF/SVG/EPS) — only raster found")


def check_ap6_missing_points(source: str) -> Finding:
    """For bar/box plots with small n, verify individual points shown."""
    has_points = any(kw in source for kw in
        ["stripplot", "swarmplot", "geom_point", "geom_jitter",
         "scatter", "sns.stripplot", "position_jitter"])
    has_bar = any(kw in source for kw in ["bar", "boxplot", "barh", "geom_boxplot"])
    if not has_bar:
        return Finding("AP-6", True, "PASS", "N/A — not a bar/box plot")
    return Finding("AP-6", has_points,
        "PASS" if has_points else "WARN",
        "Individual data points shown" if has_points else "Bar/box without individual points — add stripplot or geom_jitter")


def check_ap7_default_font(source: str) -> Finding:
    """Verify Arial/Helvetica font is explicitly set."""
    has_arial = any(f in source for f in ["Arial", "Helvetica", "Liberation Sans"])
    return Finding("AP-7", True,
        "PASS" if has_arial else "WARN",
        "Arial/Helvetica font set" if has_arial else "Default font (DejaVu Sans / R sans) — add Arial")


# ═══════════════════════════════════════════════════════════
# Pass 1 — Code-Level Compliance (CL-1 through CL-7)
# ═══════════════════════════════════════════════════════════

def _find_fontsizes(source: str) -> list[int]:
    """Parse all fontSize params from code."""
    sizes = []
    # Match typography declarations, but not unrelated geometry kwargs such
    # as marker/rounding_size or box padding.
    for match in re.finditer(r'(?:fontsize|font\.size|labelsize|titlesize)\s*[=:]\s*(\d+)', source):
        sizes.append(int(match.group(1)))
    return sizes


def check_cl1_fontsize(source: str) -> Finding:
    sizes = _find_fontsizes(source)
    if not sizes:
        return Finding("CL-1", True, "PASS", "No fontsize declarations — relying on defaults (verify manually)")
    too_small = [s for s in sizes if s < 5]
    ok = len(too_small) == 0
    return Finding("CL-1", True,
        "PASS" if ok else "WARN",
        f"All font sizes >= 5pt (min: {min(sizes)}pt)" if ok else f"Fonts below 5pt: {too_small}")


def check_cl2_dimensions(source: str) -> Finding:
    """Check figure dimensions match 89mm or 183mm column width."""
    # Look for size declarations in mm or inches
    mm_patterns = re.findall(r'figsize\s*=\s*\(\s*(\d+)\s*\*\s*mm_to_inch', source)
    inch_patterns = re.findall(r'figsize\s*=\s*\(\s*(\d+\.?\d*)\s*,\s*(\d+\.?\d*)\s*\)', source)
    # compose.py style: fig_width_mm / MM_PER_INCH
    compose_patterns = re.findall(r'(?:fig_width_mm|fig_w_mm)\s*=\s*(\d+\.?\d*)', source)
    ratio_divs = re.findall(r'(\d+\.?\d*)\s*/\s*MM_PER_INCH', source)
    ratio_slash = re.findall(r'(\d+\.?\d*)\s*/\s*mm_to_inch', source)
    # R: ggsave(width = XX, height = YY, units = "mm")
    r_mm = re.findall(r'width\s*=\s*(\d+\.?\d*)\s*,\s*(?:height|units\s*=\s*["\']mm)', source)

    widths_found = []
    if mm_patterns:
        widths_found = [float(w) for w in mm_patterns]
    elif inch_patterns:
        widths_found = [float(w) * 25.4 for w, _ in inch_patterns]
    elif compose_patterns:
        widths_found = [float(w) for w in compose_patterns]
    elif ratio_divs:
        widths_found = [float(w) for w in ratio_divs]
    elif ratio_slash:
        widths_found = [float(w) for w in ratio_slash]

    if not widths_found:
        return Finding("CL-2", True, "WARN", "No explicit dimension declaration — verify matches 89/183mm column")

    w = widths_found[0]
    is_single = abs(w - 89) <= 3
    is_double = abs(w - 183) <= 5
    ok = is_single or is_double
    return Finding("CL-2", True,
        "PASS" if ok else "WARN",
        f"Width {w:.0f}mm matches {'single' if is_single else 'double'}-column" if ok
        else f"Width {w:.0f}mm matches neither single (89mm) nor double (183mm)")


def check_cl3_dpi(source: str) -> Finding:
    """Check DPI >= 300 in savefig/ggsave calls or rcParams dict."""
    dpi_values = [int(m.group(1)) for m in re.finditer(r'dpi\s*=\s*(\d+)', source)]
    res_values = [int(m.group(1)) for m in re.finditer(r'res\s*=\s*(\d+)', source)]
    # rcParams dict form: "savefig.dpi": 300 or 'savefig.dpi': 300
    dict_dpi = [int(m.group(1)) for m in re.finditer(r'''["']savefig\.dpi["']\s*:\s*(\d+)''', source)]
    all_vals = dpi_values + res_values + dict_dpi
    if not all_vals:
        return Finding("CL-3", False, "WARN", "No explicit DPI — matplotlib defaults to 100 (insufficient for print)")
    too_low = [v for v in all_vals if v < 300]
    ok = len(too_low) == 0
    return Finding("CL-3", True,
        "PASS" if ok else "WARN",
        f"All DPI values >= 300" if ok else f"DPI below 300: {too_low}")


def check_cl4_font_embedding(source: str) -> Finding:
    has_pdf_type = "pdf.fonttype" in source and ("42" in source.split("pdf.fonttype", 1)[1][:20])
    has_svg_type = "svg.fonttype" in source and ("none" in source.split("svg.fonttype", 1)[1][:20].lower())
    has_cairo = "cairo_pdf" in source or "cairo_png" in source
    ok = has_pdf_type or has_cairo
    return Finding("CL-4", True,
        "PASS" if ok else "WARN",
        "Font embedding configured" if ok else "No pdf.fonttype=42 or cairo_pdf — fonts may not embed")


def check_cl5_spine_linewidth(source: str) -> Finding:
    """Check spine linewidth is thin (0.5-0.8)."""
    lw_match = re.search(r'axes\.linewidth["\']?\s*[:=]\s*(\d+\.?\d*)', source)
    if not lw_match:
        return Finding("CL-5", True, "PASS", "Spine linewidth default (verify 0.5-0.8)")
    lw = float(lw_match.group(1))
    ok = 0.4 <= lw <= 1.0
    return Finding("CL-5", ok,
        "PASS" if ok else "WARN",
        f"Spine linewidth {lw}pt in range" if ok else f"Spine linewidth {lw}pt — consider 0.5-0.6pt")


def check_cl6_tick_direction(source: str) -> Finding:
    """Verify tick direction is set outward."""
    has_out = "direction" in source and "out" in source.split("direction", 1)[1][:20].strip().strip(":'\"")
    if has_out:
        return Finding("CL-6", True, "PASS", "Ticks outward")
    return Finding("CL-6", False, "WARN", "Tick direction not explicitly set to 'out' — verify")


def check_cl7_export_completeness(source: str) -> Finding:
    has_vector = ".pdf" in source or ".svg" in source or ".eps" in source
    has_raster = ".png" in source or ".tif" in source
    ok = has_vector and has_raster
    return Finding("CL-7", True,
        "PASS" if ok else "WARN",
        "Vector + raster both exported" if ok else "Missing export — need both PDF and PNG")


def check_cl8_heatmap_annotation_contrast(source: str) -> Finding:
    """Require the shared contrast helper for text rendered inside a heatmap."""
    heatmap_tokens = ("imshow(", "heatmap(", "sns.heatmap", "pcolormesh(")
    has_heatmap = any(token in source for token in heatmap_tokens)
    annotation_text = bool(re.search(r"(?:ax\.)?text\s*\(|annot\s*=\s*True", source))
    if not (has_heatmap and annotation_text):
        return Finding("CL-8", True, "PASS", "N/A: no heatmap cell annotations detected")
    helper_calls = len(re.findall(r"(?<!def\s)\bpick_text_color\s*\(", source))
    fixed_light_text = bool(re.search(
        r"(?:ax\.)?text\s*\([^)]{0,800}?\bcolor\s*=\s*['\"](?:white|#fff(?:fff)?|#f{3,6})['\"]",
        source,
        flags=re.IGNORECASE | re.DOTALL,
    ))
    safe_helper = helper_calls >= 1 and not fixed_light_text
    return Finding(
        "CL-8", safe_helper, "PASS" if safe_helper else "FAIL",
        "Heatmap annotations use contrast-safe text selection" if safe_helper else
        "Heatmap cell annotations need a real pick_text_color(cell_color) call; fixed white/light text is not auditable",
    )


def validate_source(source: str) -> dict[str, Any]:
    """Run deterministic source checks and return a serialisable report."""
    findings: list[Finding] = []
    findings.extend(check_ap0_style_baseline(source))
    findings.extend([
        check_ap1_default_palette(source), check_ap2_jet_rainbow(source),
        check_ap3_four_sided_borders(source), check_ap4_legend_occlusion(source),
        check_ap5_low_res_export(source), check_ap6_missing_points(source),
        check_ap7_default_font(source), check_cl1_fontsize(source),
        check_cl2_dimensions(source), check_cl3_dpi(source),
        check_cl4_font_embedding(source), check_cl5_spine_linewidth(source),
        check_cl6_tick_direction(source), check_cl7_export_completeness(source),
        check_cl8_heatmap_annotation_contrast(source),
    ])
    summary = Counter(f.category.lower() for f in findings)
    payload = [
        {"check_id": f.check_id, "category": f.category, "pass": f.pass_,
         "message": f.message, "line": f.line}
        for f in findings
    ]
    ready = summary["fail"] == 0
    return {
        "ready": ready,
        "status": "READY" if ready else "FIX",
        "summary": {key: summary[key] for key in ("pass", "fail", "warn")},
        "findings": payload,
    }


def _svg_length_mm(value: str) -> float:
    match = re.fullmatch(r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*(mm|cm|in|pt|pc|px)?\s*", value)
    if not match:
        raise ValueError(f"unsupported SVG length: {value!r}")
    amount, unit = float(match.group(1)), match.group(2) or "px"
    result = amount * {"mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72, "pc": 25.4 / 6, "px": 25.4 / 96}[unit]
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f"SVG length must be finite and positive: {value!r}")
    return result


def _canonical_format(value: str) -> str:
    normalized = value.lower().lstrip(".")
    return {"jpg": "jpeg", "tif": "tiff"}.get(normalized, normalized)


def check_rendered_output(
    path: str | Path,
    *,
    expected_format: str | None = None,
    expected_size_mm: tuple[float, float] | None = None,
    minimum_dpi: float | None = None,
    minimum_font_pt: float | None = None,
) -> list[Finding]:
    """Check measurable properties of the actual exported file, not its source."""
    output = Path(path)
    findings: list[Finding] = []
    if not output.is_file() or output.stat().st_size == 0:
        return [Finding("OUT-001", False, "FAIL", "rendered output is missing or empty")]

    suffix = output.suffix.lower().lstrip(".")
    actual_kind = _canonical_format(suffix)
    expected = _canonical_format(expected_format) if expected_format else None
    if expected_size_mm is not None and (
        len(expected_size_mm) != 2
        or any(not math.isfinite(value) or value <= 0 for value in expected_size_mm)
    ):
        return [Finding("OUT-005", False, "FAIL", "requested physical dimensions must be finite positive millimetre values")]
    if minimum_dpi is not None and (not math.isfinite(minimum_dpi) or minimum_dpi <= 0):
        return [Finding("OUT-004", False, "FAIL", "minimum DPI must be a finite positive value")]
    if minimum_font_pt is not None and (not math.isfinite(minimum_font_pt) or minimum_font_pt <= 0):
        return [Finding("OUT-006", False, "FAIL", "minimum font size must be a finite positive value")]
    if expected and actual_kind != expected:
        findings.append(Finding("OUT-002", False, "FAIL", f"file extension .{suffix} does not match requested format {expected}"))
        return findings

    if actual_kind in {"png", "jpeg", "tiff", "webp", "bmp"}:
        from PIL import Image

        try:
            with Image.open(output) as image:
                actual_format = (image.format or "").lower()
                size_px = image.size
                dpi = image.info.get("dpi")
                image.verify()
            with Image.open(output) as image:
                image.load()
        except Exception as exc:
            return [Finding("OUT-003", False, "FAIL", f"raster output cannot be reopened: {exc}")]
        if expected and _canonical_format(actual_format) != expected:
            findings.append(Finding("OUT-002", False, "FAIL", f"file content is {actual_format}, not requested {expected}"))
        else:
            findings.append(Finding("OUT-003", True, "PASS", f"raster output reopens; actual size is {size_px[0]}x{size_px[1]} px"))
        if minimum_dpi is not None or expected_size_mm is not None:
            try:
                dpi_x, dpi_y = (float(dpi[0]), float(dpi[1]))
                dpi_valid = math.isfinite(dpi_x) and math.isfinite(dpi_y) and dpi_x > 0 and dpi_y > 0
            except (TypeError, ValueError, IndexError):
                dpi_valid = False
            if not dpi_valid:
                findings.append(Finding("OUT-004", False, "FAIL", "raster DPI metadata is missing or invalid; physical-size contract cannot be verified"))
            else:
                if minimum_dpi is not None and min(dpi_x, dpi_y) + 0.1 < minimum_dpi:
                    findings.append(Finding("OUT-004", False, "FAIL", f"actual DPI {dpi_x:g}x{dpi_y:g} is below required {minimum_dpi:g}"))
                elif minimum_dpi is not None:
                    findings.append(Finding("OUT-004", True, "PASS", f"actual DPI {dpi_x:g}x{dpi_y:g} meets {minimum_dpi:g}"))
                if expected_size_mm is not None:
                    actual_mm = (size_px[0] * 25.4 / dpi_x, size_px[1] * 25.4 / dpi_y)
                    expected_px = tuple(round(mm * dpi / 25.4) for mm, dpi in zip(expected_size_mm, (dpi_x, dpi_y)))
                    if size_px != expected_px:
                        findings.append(Finding("OUT-005", False, "FAIL", f"actual pixel size {size_px} does not match requested {expected_size_mm[0]:g}x{expected_size_mm[1]:g} mm at embedded DPI ({actual_mm[0]:.2f}x{actual_mm[1]:.2f} mm)"))
                    else:
                        findings.append(Finding("OUT-005", True, "PASS", f"actual physical size is {actual_mm[0]:.2f}x{actual_mm[1]:.2f} mm"))
        return findings

    if suffix == "svg":
        try:
            root = ET.parse(output).getroot()
            if root.tag.rsplit("}", 1)[-1] != "svg":
                raise ValueError("root element is not svg")
            width, height = root.get("width"), root.get("height")
            if width is None or height is None:
                raise ValueError("SVG must declare physical width and height")
            actual_mm = (_svg_length_mm(width), _svg_length_mm(height))
        except (ET.ParseError, OSError, ValueError) as exc:
            return [Finding("OUT-003", False, "FAIL", f"SVG output cannot be reopened or sized: {exc}")]
        findings.append(Finding("OUT-003", True, "PASS", f"SVG parses; physical size is {actual_mm[0]:.2f}x{actual_mm[1]:.2f} mm"))
        if expected_size_mm is not None and not all(math.isclose(actual, requested, rel_tol=0, abs_tol=0.01) for actual, requested in zip(actual_mm, expected_size_mm)):
            findings.append(Finding("OUT-005", False, "FAIL", f"actual SVG size {actual_mm[0]:.2f}x{actual_mm[1]:.2f} mm does not match requested {expected_size_mm[0]:g}x{expected_size_mm[1]:g} mm"))
        elif expected_size_mm is not None:
            findings.append(Finding("OUT-005", True, "PASS", "SVG physical dimensions match the requested size"))
        if minimum_dpi is not None:
            findings.append(Finding("OUT-004", False, "FAIL", "DPI is not applicable to vector SVG output; verify any embedded raster layers separately"))
        if minimum_font_pt is not None:
            findings.append(Finding("OUT-006", False, "FAIL", "SVG font-size audit is not implemented; final-size text must be inspected manually"))
        return findings

    if suffix == "pdf":
        data = output.read_bytes()
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
            return [Finding("OUT-003", False, "FAIL", "PDF signature or end marker is invalid")]
        try:
            import fitz
        except ImportError:
            return [Finding("OUT-003", False, "FAIL", "PDF cannot be fully reopened; install the existing PyMuPDF vector extra in piepaper")]
        try:
            with fitz.open(output) as document:
                if not document:
                    raise ValueError("PDF contains no pages")
                page_count = len(document)
                page = document[0].rect
        except Exception as exc:
            return [Finding("OUT-003", False, "FAIL", f"PDF cannot be reopened: {exc}")]
        findings.append(Finding("OUT-003", True, "PASS", f"PDF reopens; it contains {page_count} page(s)"))
        if expected_size_mm is not None:
            if page_count != 1:
                findings.append(Finding("OUT-005", False, "FAIL", f"expected one-page figure, found {page_count} pages"))
            else:
                actual_mm = (page.width * 25.4 / 72, page.height * 25.4 / 72)
                if not all(math.isclose(actual, requested, rel_tol=0, abs_tol=0.01) for actual, requested in zip(actual_mm, expected_size_mm)):
                    findings.append(Finding("OUT-005", False, "FAIL", f"actual PDF page is {actual_mm[0]:.2f}x{actual_mm[1]:.2f} mm, not requested {expected_size_mm[0]:g}x{expected_size_mm[1]:g} mm"))
                else:
                    findings.append(Finding("OUT-005", True, "PASS", f"actual PDF page size is {actual_mm[0]:.2f}x{actual_mm[1]:.2f} mm"))
        if minimum_dpi is not None:
            findings.append(Finding("OUT-004", False, "FAIL", "embedded PDF raster-layer DPI is not audited; verify raster layers separately"))
        if minimum_font_pt is not None:
            try:
                from audit_pdf_text import audit_pdf
                report = audit_pdf(data, minimum_font_pt)
            except (ImportError, ValueError) as exc:
                findings.append(Finding("OUT-006", False, "FAIL", f"PDF text sizes cannot be audited: {exc}"))
            else:
                if not report["auditable"]:
                    findings.append(Finding("OUT-006", False, "FAIL", "PDF contains no auditable text runs; font-size contract remains unverified"))
                elif report["below_minimum_count"]:
                    findings.append(Finding("OUT-006", False, "FAIL", f"{report['below_minimum_count']} PDF text runs are below {minimum_font_pt:g} pt"))
                else:
                    findings.append(Finding("OUT-006", True, "PASS", f"all {report['text_run_count']} audited PDF text runs meet {minimum_font_pt:g} pt"))
        return findings

    if expected or expected_size_mm is not None or minimum_dpi is not None or minimum_font_pt is not None:
        findings.append(Finding("OUT-003", False, "FAIL", f"no output validator is available for .{suffix or 'unknown'}"))
    else:
        findings.append(Finding("OUT-003", True, "WARN", f"output type .{suffix or 'unknown'} is not deeply inspected"))
    return findings


def _read_source(value: str) -> tuple[str, str]:
    path = Path(value)
    if path.is_file():
        return path.read_text(encoding="utf-8"), str(path)
    if path.suffix.lower() in {".py", ".r"}:
        raise FileNotFoundError(f"Plotting source not found: {path}")
    return value, "<inline>"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", help="Optional plotting source file or inline source text.")
    parser.add_argument("--output", type=Path, help="Inspect one actual rendered output file.")
    parser.add_argument("--expect-format", help="Required output format, for example pdf, png, or svg.")
    parser.add_argument("--size-mm", nargs=2, type=float, metavar=("WIDTH", "HEIGHT"), help="Required physical output size in millimetres.")
    parser.add_argument("--min-dpi", type=float, help="Minimum effective DPI for raster output.")
    parser.add_argument("--min-font-pt", type=float, help="Minimum font size to verify in a PDF output.")
    parser.add_argument("--journal", help="Reserved for journal-specific extensions.")
    parser.add_argument("--json", dest="json_path", type=Path, help="Write structured JSON report.")
    args = parser.parse_args(argv)
    if not args.source and not args.output:
        parser.error("provide a plotting source, --output, or both")
    if args.min_dpi is not None and args.min_dpi <= 0:
        parser.error("--min-dpi must be positive")
    if args.min_font_pt is not None and args.min_font_pt <= 0:
        parser.error("--min-font-pt must be positive")

    findings: list[dict[str, Any]] = []
    if args.source:
        try:
            source, label = _read_source(args.source)
        except (FileNotFoundError, OSError) as exc:
            parser.error(str(exc))
        source_report = validate_source(source)
        print(f"Source: {label}")
        findings.extend(source_report["findings"])
    if args.output:
        output_findings = check_rendered_output(
            args.output,
            expected_format=args.expect_format,
            expected_size_mm=tuple(args.size_mm) if args.size_mm else None,
            minimum_dpi=args.min_dpi,
            minimum_font_pt=args.min_font_pt,
        )
        findings.extend({"check_id": item.check_id, "category": item.category, "pass": item.pass_, "message": item.message, "line": item.line} for item in output_findings)
    summary = Counter(item["category"].lower() for item in findings)
    ready = summary["fail"] == 0
    status = "READY" if ready else "FIX"
    report = {"ready": ready, "status": status, "summary": {key: summary[key] for key in ("pass", "fail", "warn")}, "findings": findings}
    title = "Academic Figure Output QA" if args.output and not args.source else "Academic Figure Source QA" if args.source and not args.output else "Academic Figure QA"
    print(f"{title}: {status}")
    for finding in findings:
        print(f"  [{finding['category']}] {finding['check_id']}: {finding['message']}")
    summary = report["summary"]
    print(f"Summary: {summary['pass']} PASS, {summary['fail']} FAIL, {summary['warn']} WARN")
    if args.json_path:
        args.json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
