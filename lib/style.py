"""Lightweight Matplotlib styling helper driven by venues/<name>/spec.yaml."""

from __future__ import annotations

from copy import deepcopy
from io import BytesIO
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
VENUES_DIR = REPO_ROOT / "venues"
MM_PER_INCH = 25.4

PALETTES: dict[str, list[str]] = {
    "okabe_ito": ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"],
    "okabe_ito_on_white": ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#000000"],
    "tol_bright": ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"],
    "tol_muted": ["#332288", "#88CCEE", "#44AA99", "#117733", "#999933", "#DDCC77", "#CC6677", "#882255", "#AA4499"],
    "nmi_pastel": ["#484878", "#7884B4", "#B4C0E4", "#E4E4F0", "#E4CCD8", "#F0C0CC"],
    # Distilled from nice-figures (modern low-saturation ML/scientific palettes)
    "soft_line": ["#6A9CC9", "#D9A04E", "#7AA890", "#C45D7C"],
    "soft_bar": ["#D8704C", "#EBC5A8", "#5C5B58", "#C9C5BA"],
    "soft_multiline": ["#3FAB91", "#E69BB0", "#3B6E4D", "#E0B057", "#6A9CC9"],
    # Distilled from paper-style (unified LaTeX + Matplotlib low-saturation themes)
    "paper_red": ["#A72B4A", "#3D4F5F", "#D4734E", "#8A9099", "#EAA8B9"],
    "paper_blue": ["#416991", "#3C4A57", "#6A8FA8", "#8A9099", "#B4C9DE"],
    "paper_gold": ["#8E7344", "#564D3D", "#B89A5E", "#8A9099", "#DDCEB5"],
    "paper_green": ["#24604A", "#2A4438", "#4A8A6A", "#8A9099", "#A8EACF"],
    "paper_purple": ["#5C2870", "#3E2548", "#8A5CA0", "#8A9099", "#DFA8EA"],
}


def list_venues() -> list[str]:
    """Return available venue names (excluding _template)."""
    if not VENUES_DIR.exists():
        return []
    return sorted(
        p.name
        for p in VENUES_DIR.iterdir()
        if p.is_dir() and p.name != "_template" and (p / "spec.yaml").is_file()
    )


def load_venue(venue: str = "_default", variant: str | None = None) -> dict[str, Any]:
    """Load venues/<venue>/spec.yaml and optionally merge a dimension variant."""
    spec_path = VENUES_DIR / venue / "spec.yaml"
    if not spec_path.is_file():
        available = ", ".join(list_venues())
        raise FileNotFoundError(f"Unknown venue '{venue}'. Available: {available}")

    with spec_path.open("r", encoding="utf-8") as fh:
        spec: dict[str, Any] = yaml.safe_load(fh) or {}

    if variant:
        variants = spec.get("dimensions", {}).get("variants", {})
        if variant not in variants:
            raise ValueError(
                f"Unknown variant '{variant}' for venue '{venue}'. "
                f"Available: {', '.join(sorted(variants)) or 'none'}"
            )
        spec = deepcopy(spec)
        spec["dimensions"].update(variants[variant])
        spec["active_variant"] = variant

    return spec


def venue_figsize(
    venue: str = "_default",
    cols: str | float = "single",
    aspect: float = 0.72,
    height_mm: float | None = None,
    variant: str | None = None,
) -> tuple[float, float]:
    """Return (width_in, height_in) for Matplotlib figsize."""
    spec = load_venue(venue, variant=variant)
    dims = spec["dimensions"]

    if isinstance(cols, (int, float)):
        width_mm = float(cols)
    elif cols in ("single", "1", "single_col"):
        width_mm = float(dims["single_col_mm"])
    elif cols in ("onehalf", "1.5", "1.5_col"):
        width_mm = float(
            dims.get("onehalf_col_mm", (float(dims["single_col_mm"]) + float(dims["double_col_mm"])) / 2.0)
        )
    elif cols in ("double", "2", "double_col", "full"):
        width_mm = float(dims["double_col_mm"])
    else:
        raise ValueError(f"cols must be 'single', 'onehalf', 'double', or width in mm; got {cols!r}")

    h_mm = float(height_mm) if height_mm is not None else width_mm * float(aspect)
    max_h = float(dims.get("max_height_mm", 250.0))
    if h_mm > max_h:
        h_mm = max_h

    return (round(width_mm / MM_PER_INCH, 4), round(h_mm / MM_PER_INCH, 4))


def apply_venue(
    venue: str = "_default",
    variant: str | None = None,
    palette: str | list[str] | None = None,
    overrides: dict[str, Any] | None = None,
    despine: bool = True,
) -> dict[str, Any]:
    """Apply a venue's typography, stroke, palette, and export rcParams to Matplotlib."""
    import matplotlib as mpl
    from cycler import cycler

    spec = load_venue(venue, variant=variant)
    typo = spec.get("typography", {})
    strokes = spec.get("strokes", {})
    export = spec.get("export", {})
    spec_palette = spec.get("palette", {})

    fonts = typo.get("font_family", ["Arial", "Helvetica", "DejaVu Sans"])
    base_pt = float(typo.get("base_font_pt", 7.5))
    tick_pt = float(typo.get("tick_font_pt", base_pt - 0.5))
    title_pt = float(typo.get("title_font_pt", base_pt + 0.5))

    rc: dict[str, Any] = {
        "font.family": "sans-serif" if "Times" not in fonts[0] else "serif",
        "font.sans-serif": fonts,
        "font.serif": fonts,
        "mathtext.fontset": "dejavusans" if "Times" not in fonts[0] else "stix",
        "font.size": base_pt,
        "text.color": "#000000",
        "axes.edgecolor": "#000000",
        "axes.labelcolor": "#000000",
        "axes.titlecolor": "#000000",
        "xtick.color": "#000000",
        "ytick.color": "#000000",
        "xtick.labelcolor": "#000000",
        "ytick.labelcolor": "#000000",
        "axes.labelsize": base_pt,
        "axes.titlesize": title_pt,
        "xtick.labelsize": tick_pt,
        "ytick.labelsize": tick_pt,
        "legend.fontsize": tick_pt,
        "legend.frameon": False,
        "axes.linewidth": float(strokes.get("axes_linewidth", 0.75)),
        "lines.linewidth": float(strokes.get("line_width", 1.25)),
        "xtick.major.width": float(strokes.get("tick_width", 0.75)),
        "ytick.major.width": float(strokes.get("tick_width", 0.75)),
        "axes.grid": bool(export.get("background_grid", False)),
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "axes.spines.top": not despine,
        "axes.spines.right": not despine,
        "pdf.fonttype": 42 if export.get("editable_text", True) else 3,
        "ps.fonttype": 42 if export.get("editable_text", True) else 3,
        "svg.fonttype": "none" if export.get("editable_text", True) else "path",
        "savefig.dpi": int(export.get("raster_min_dpi", 300)),
        "figure.constrained_layout.use": True,
    }

    if isinstance(palette, str):
        colors = PALETTES.get(palette) or spec_palette.get(palette)
        if not colors:
            raise ValueError(f"Unknown palette '{palette}'. Built-in: {', '.join(sorted(PALETTES))}")
    elif isinstance(palette, list):
        colors = palette
    else:
        colors = spec_palette.get("categorical")

    if colors:
        rc["axes.prop_cycle"] = cycler(color=colors)

    if overrides:
        rc.update(overrides)

    mpl.rcParams.update(rc)
    return spec


def save_rgb_tiff(fig: Any, path: str | Path, dpi: int = 600, compression: str = "tiff_lzw") -> Path:
    """Save a Matplotlib figure as an opaque RGB TIFF (strips RGBA alpha, LZW-compressed)."""
    from PIL import Image

    out = Path(path)
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white", transparent=False)
    buf.seek(0)
    with Image.open(buf) as img:
        rgb = img.convert("RGB")
        rgb.save(out, format="TIFF", compression=compression, dpi=(dpi, dpi))
    return out
