# Nature & Nature Portfolio Figure Guide

Distilled from official Nature Portfolio specs, `nature-skills/nature-figure`, and `journalfig`.

## 1. Hard Layout & Export Specs
- **Widths**: Single column **89 mm** (3.50 in) | 1.5-column **120–136 mm** | Double column **183 mm** (7.20 in).
- **Height**: Leave room for caption on single page (main <= 170 mm typical; Extended Data <= 247 mm).
- **Formats**: Vector **PDF / EPS / AI / SVG** with **editable embedded fonts** (`pdf.fonttype = 42`, `svg.fonttype = 'none'`, never outline text unless unavoidable). Raster/photos >= **300 DPI** (RGB TIFF without alpha; Extended Data recommends RGB JPEG <= 300 DPI, <= 10 MB).
- **Line Width**: Minimum >= **0.25 pt** (axes ~0.6–0.8 pt, data curves ~1.2 pt).

## 2. Typography & Panel Hierarchy
- **Font**: Sans-serif **Arial** or **Helvetica** consistently across all panels.
- **Sizes**: Body/axis/tick labels **5–7 pt** at final print size (never < 5 pt); panel labels **8 pt bold lowercase** (`a`, `b`, `c`, no parentheses).
- **White vs Black Canvas**: White background for plots/schematics; black background only for microscopy / fluorescence / volume-rendering image plates (with calibrated scale bars, never magnification-only).

## 3. Visual Architecture & Palette
- **Four Archetypes**: `quantitative grid`, `schematic-led composite`, `image plate + quant`, `asymmetric mixed-modality figure`.
- **Hero Panel Rule**: Prefer one dominant **hero panel** plus subordinate evidence panels over equal-sized grids.
- **Palette**: Use unified method families across all panels (`DEFAULT_COLORS` or `nmi_pastel` for dense NMI-style multi-panel pages). Reserve green/red mainly for directional gains/drops, never as the sole cue without redundant shape/dash/label.
- **Clean Axes**: Remove top/right spines, no background gridlines, frameless legends, prefer direct labels when uncluttered.
- **Dense Multi-Panel Tricks** (from `figures4papers`): For 4+ panel comparisons sharing identical methods, dedicate one `ax.set_axis_off()` sub-panel solely to the shared legend; for ablation bars, vary `alpha` (0.2→1.0) on one base hue or add subtle hatch patterns for grayscale clarity.

## 4. Pre-Submission QA
- State `n`, biological/technical replicates, center/spread statistic (SD/SEM/CI), statistical test, and multiple-comparison correction.
- Verify editable text, zero label overlap, grayscale readability, and exact physical width via `lib/check_fig.py <file> --venue nature`.
