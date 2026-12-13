#!/usr/bin/env python3
"""Verify rendered publication figures (PDF, PNG, TIFF, SVG) against venue specs."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lib.style import MM_PER_INCH, load_venue  # noqa: E402

PT_PER_MM = 72.0 / MM_PER_INCH


def _check_dimensions(
    width_mm: float,
    height_mm: float,
    spec: dict[str, Any],
    cols: str | None,
    errors: list[str],
    warnings: list[str],
) -> None:
    dims = spec["dimensions"]
    tol = float(dims.get("tolerance_mm", 3.0))
    single_w = float(dims["single_col_mm"])
    double_w = float(dims["double_col_mm"])
    onehalf_w = dims.get("onehalf_col_mm")
    max_h = float(dims["max_height_mm"])

    if cols == "single":
        if abs(width_mm - single_w) > tol:
            errors.append(
                f"Width {width_mm:.1f} mm != single-column target {single_w:.1f} mm (±{tol:.1f} mm)"
            )
    elif cols == "double":
        if abs(width_mm - double_w) > tol:
            errors.append(
                f"Width {width_mm:.1f} mm != double-column target {double_w:.1f} mm (±{tol:.1f} mm)"
            )
    elif cols == "onehalf" and onehalf_w is not None:
        if abs(width_mm - float(onehalf_w)) > tol:
            errors.append(
                f"Width {width_mm:.1f} mm != 1.5-column target {float(onehalf_w):.1f} mm (±{tol:.1f} mm)"
            )
    else:
        near_single = abs(width_mm - single_w) <= tol
        near_double = abs(width_mm - double_w) <= tol
        near_onehalf = onehalf_w is not None and abs(width_mm - float(onehalf_w)) <= tol
        if not (near_single or near_double or near_onehalf):
            warnings.append(
                f"Width {width_mm:.1f} mm does not match single ({single_w:.1f} mm) "
                f"or double ({double_w:.1f} mm) column (±{tol:.1f} mm)"
            )

    if height_mm > max_h + tol:
        errors.append(f"Height {height_mm:.1f} mm exceeds max {max_h:.1f} mm")


def _check_pdf(path: Path, spec: dict[str, Any], cols: str | None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    info: dict[str, Any] = {"format": "pdf"}

    try:
        import fitz  # PyMuPDF
    except ImportError:
        warnings.append("PyMuPDF (fitz) not installed; skipped deep PDF font/size audit")
        return {"status": "warn", "info": info, "errors": errors, "warnings": warnings}

    doc = fitz.open(path)
    try:
        if len(doc) == 0:
            errors.append("PDF has 0 pages")
            return {"status": "fail", "info": info, "errors": errors, "warnings": warnings}
        if len(doc) > 1:
            warnings.append(f"PDF has {len(doc)} pages; a publication figure is normally 1 page")

        page = doc[0]
        w_mm = page.rect.width / PT_PER_MM
        h_mm = page.rect.height / PT_PER_MM
        info["width_mm"] = round(w_mm, 2)
        info["height_mm"] = round(h_mm, 2)
        _check_dimensions(w_mm, h_mm, spec, cols, errors, warnings)

        fonts = page.get_fonts(full=True)
        font_names = sorted({f[3] for f in fonts if len(f) > 3 and f[3]})
        type3_fonts = [f[3] for f in fonts if len(f) > 2 and str(f[2]).lower() == "type3"]
        info["fonts"] = font_names
        if type3_fonts and spec.get("export", {}).get("editable_text", True):
            errors.append(
                f"Type 3 bitmap fonts detected ({', '.join(type3_fonts)}); set pdf.fonttype=42"
            )

        min_pt_limit = float(spec.get("typography", {}).get("min_font_pt", 5.0))
        sizes: list[float] = []
        text_dict = page.get_text("dict")
        for block in text_dict.get("blocks", []):
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    if span.get("text", "").strip():
                        sizes.append(float(span["size"]))

        if sizes:
            min_seen = min(sizes)
            info["min_font_pt"] = round(min_seen, 2)
            info["max_font_pt"] = round(max(sizes), 2)
            if min_seen < min_pt_limit - 0.15:
                errors.append(
                    f"Minimum text size {min_seen:.2f} pt < venue minimum {min_pt_limit:.1f} pt"
                )
        elif spec.get("export", {}).get("editable_text", True):
            warnings.append("No selectable text spans found in PDF (text may be outlined or rasterized)")
    finally:
        doc.close()

    status = "fail" if errors else ("warn" if warnings else "pass")
    return {"status": status, "info": info, "errors": errors, "warnings": warnings}


def _check_raster(
    path: Path,
    spec: dict[str, Any],
    cols: str | None,
    forbid_alpha: bool = False,
) -> dict[str, Any]:
    from PIL import Image
    import numpy as np

    errors: list[str] = []
    warnings: list[str] = []
    ext = path.suffix.lstrip(".").lower()
    info: dict[str, Any] = {"format": ext}

    with Image.open(path) as img:
        w_px, h_px = img.size
        info["pixels"] = [w_px, h_px]
        info["mode"] = img.mode
        has_alpha = "A" in img.getbands()
        info["has_alpha"] = has_alpha

        if has_alpha and (forbid_alpha or (ext in ("tif", "tiff") and spec.get("export", {}).get("forbid_alpha_tiff", False))):
            errors.append(
                f"Alpha channel present in {ext.upper()} (mode={img.mode}); "
                "export opaque RGB (e.g., via lib.style.save_rgb_tiff)"
            )

        dpi_tuple = img.info.get("dpi")
        min_dpi = int(spec.get("export", {}).get("raster_min_dpi", 300))

        if dpi_tuple:
            dpi_x, dpi_y = float(dpi_tuple[0]), float(dpi_tuple[1])
            info["dpi"] = [round(dpi_x, 1), round(dpi_y, 1)]
            if min(dpi_x, dpi_y) < min_dpi - 1:
                errors.append(f"DPI {min(dpi_x, dpi_y):.0f} < minimum {min_dpi}")
            w_mm = w_px / dpi_x * MM_PER_INCH
            h_mm = h_px / dpi_y * MM_PER_INCH
            info["width_mm"] = round(w_mm, 2)
            info["height_mm"] = round(h_mm, 2)
            _check_dimensions(w_mm, h_mm, spec, cols, errors, warnings)
        else:
            warnings.append("No DPI metadata embedded in raster image")

        arr = np.asarray(img.convert("RGB"))
        bg = arr[0, 0]
        tol_px = 12
        edges = {
            "top": np.any(np.abs(arr[0, :, :].astype(int) - bg.astype(int)) > tol_px),
            "bottom": np.any(np.abs(arr[-1, :, :].astype(int) - bg.astype(int)) > tol_px),
            "left": np.any(np.abs(arr[:, 0, :].astype(int) - bg.astype(int)) > tol_px),
            "right": np.any(np.abs(arr[:, -1, :].astype(int) - bg.astype(int)) > tol_px),
        }
        clipped = [k for k, v in edges.items() if v]
        if clipped:
            warnings.append(f"Non-background pixels touch image border ({', '.join(clipped)}); check clipping")

    status = "fail" if errors else ("warn" if warnings else "pass")
    return {"status": status, "info": info, "errors": errors, "warnings": warnings}


def _parse_svg_len_mm(val: str | None) -> float | None:
    if not val:
        return None
    m = re.match(r"^\s*([\d.]+)\s*(mm|cm|in|pt|px)?\s*$", val)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2) or "px"
    factors = {"mm": 1.0, "cm": 10.0, "in": MM_PER_INCH, "pt": MM_PER_INCH / 72.0, "px": MM_PER_INCH / 96.0}
    return num * factors[unit]


def _svg_text_overlap_scan(raw_svg: str, min_font_pt: float) -> tuple[list[str], float | None]:
    """Heuristic scan for overlapping <text> labels and undersized text in SVG."""
    warnings: list[str] = []
    boxes: list[tuple[str, float, float, float, float]] = []
    min_size: float | None = None

    for match in re.finditer(r"(<text\b[^>]*>)(.*?)</text>", raw_svg, flags=re.IGNORECASE | re.DOTALL):
        tag = match.group(1)
        label = html.unescape(re.sub(r"<[^>]+>", "", match.group(2))).strip()
        if not label:
            continue

        style_m = re.search(r"font-size\s*:\s*([\d.]+)", tag, flags=re.IGNORECASE)
        attr_m = re.search(r"\bfont-size\s*=\s*['\"]([\d.]+)", tag, flags=re.IGNORECASE)
        fsize = float(style_m.group(1)) if style_m else (float(attr_m.group(1)) if attr_m else 8.0)
        min_size = fsize if min_size is None else min(min_size, fsize)

        xm = re.search(r"\bx\s*=\s*['\"](-?[\d.]+)", tag)
        ym = re.search(r"\by\s*=\s*['\"](-?[\d.]+)", tag)
        x = float(xm.group(1)) if xm else None
        y = float(ym.group(1)) if ym else None
        tm = re.search(r"translate\(\s*(-?[\d.]+)(?:[,\s]+(-?[\d.]+))?", tag)
        if tm:
            tx, ty = float(tm.group(1)), float(tm.group(2) or 0.0)
            x = tx if x is None else x + tx
            y = ty if y is None else y + ty
        if x is None or y is None:
            continue

        w = max(len(label), 1) * fsize * 0.58
        h = fsize * 1.25
        if "text-anchor: middle" in tag or 'text-anchor="middle"' in tag:
            x0 = x - w / 2
        elif "text-anchor: end" in tag or 'text-anchor="end"' in tag:
            x0 = x - w
        else:
            x0 = x
        boxes.append((label, x0, y - h, x0 + w, y + h * 0.25))

    overlaps: list[tuple[str, str]] = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1 :]:
            xo = min(a[3], b[3]) - max(a[1], b[1])
            yo = min(a[4], b[4]) - max(a[2], b[2])
            if xo > 0 and yo > 0:
                min_area = min((a[3] - a[1]) * (a[4] - a[2]), (b[3] - b[1]) * (b[4] - b[2]))
                if (xo * yo) / max(min_area, 1.0) > 0.18:
                    overlaps.append((a[0], b[0]))
                    if len(overlaps) >= 5:
                        break
        if len(overlaps) >= 5:
            break

    if overlaps:
        sample = "; ".join(f"{a!r} vs {b!r}" for a, b in overlaps[:3])
        warnings.append(f"Possible overlapping SVG text labels: {sample}")
    if min_size is not None and min_size < min_font_pt - 0.15:
        warnings.append(f"SVG text size {min_size:.1f} < venue minimum {min_font_pt:.1f} pt")

    return warnings, min_size


def _check_svg(path: Path, spec: dict[str, Any], cols: str | None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    info: dict[str, Any] = {"format": "svg"}

    raw_svg = path.read_text(encoding="utf-8", errors="replace")
    lower = raw_svg.lower()
    tree = ET.fromstring(raw_svg)

    w_mm = _parse_svg_len_mm(tree.attrib.get("width"))
    h_mm = _parse_svg_len_mm(tree.attrib.get("height"))
    if w_mm and h_mm:
        info["width_mm"] = round(w_mm, 2)
        info["height_mm"] = round(h_mm, 2)
        _check_dimensions(w_mm, h_mm, spec, cols, errors, warnings)
    else:
        warnings.append("SVG missing explicit physical width/height attributes")

    if "viewbox" not in lower:
        warnings.append("SVG missing viewBox attribute")
    if re.search(r"(href|xlink:href)=[\"']https?://", lower):
        errors.append("SVG contains external http(s) image links; embed locally")
    if "#ff0000" in lower and ("#00ff00" in lower or "#008000" in lower):
        warnings.append("Raw red/green pair (#ff0000/#00ff00) detected; ensure colorblind-safe redundant encoding")

    has_text = any(el.tag.endswith("text") for el in tree.iter())
    info["has_editable_text"] = has_text
    if not has_text and spec.get("export", {}).get("editable_text", True):
        warnings.append("No <text> elements found in SVG (text may be converted to paths)")
    elif has_text:
        min_pt = float(spec.get("typography", {}).get("min_font_pt", 5.0))
        svg_warns, min_seen = _svg_text_overlap_scan(raw_svg, min_pt)
        if min_seen is not None:
            info["min_font_size"] = round(min_seen, 2)
        warnings.extend(svg_warns)

    status = "fail" if errors else ("warn" if warnings else "pass")
    return {"status": status, "info": info, "errors": errors, "warnings": warnings}


def check_figure(
    file_path: str | Path,
    venue: str = "_default",
    cols: str | None = None,
    variant: str | None = None,
    forbid_alpha: bool = False,
) -> dict[str, Any]:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Figure not found: {path}")

    spec = load_venue(venue, variant=variant)
    ext = path.suffix.lower()
    if ext == ".pdf":
        result = _check_pdf(path, spec, cols)
    elif ext in (".png", ".tif", ".tiff", ".jpg", ".jpeg"):
        result = _check_raster(path, spec, cols, forbid_alpha=forbid_alpha)
    elif ext == ".svg":
        result = _check_svg(path, spec, cols)
    else:
        raise ValueError(f"Unsupported format: {ext}")

    result["file"] = str(path)
    result["venue"] = venue
    if variant:
        result["variant"] = variant
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a rendered scientific figure against a venue spec.")
    parser.add_argument("file", help="Path to rendered PDF, PNG, TIFF, or SVG figure")
    parser.add_argument("--venue", default="_default", help="Venue preset name (nature, ccf-a, acs, rsc, iop, science, ieee)")
    parser.add_argument("--cols", choices=["single", "onehalf", "double"], default=None, help="Expected column layout")
    parser.add_argument("--variant", default=None, help="Venue dimension variant (e.g. neurips, icml, wide)")
    parser.add_argument("--forbid-alpha", action="store_true", help="Fail if raster image contains an alpha channel")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args()

    report = check_figure(
        args.file,
        venue=args.venue,
        cols=args.cols,
        variant=args.variant,
        forbid_alpha=args.forbid_alpha,
    )
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"[{report['status'].upper()}] {report['file']} (venue={report['venue']})")
        for k, v in report["info"].items():
            print(f"  {k}: {v}")
        for w in report["warnings"]:
            print(f"  WARN: {w}")
        for e in report["errors"]:
            print(f"  ERROR: {e}")

    return 1 if report["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
