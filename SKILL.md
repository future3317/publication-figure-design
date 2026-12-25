---
name: publication-figure-design
description: "Create, revise, or verify publication-grade scientific figures using modular journal/conference presets (Nature, CCF-A, ACS, RSC, IOP, Science, IEEE) and automated rendered-output auditing."
---

# Publication Figure Design

Draw the requested figure directly and verify the actual rendered output. Do not generate paperwork, session files, or internal checklists unless asked.

## Specialized Molecular / Crystal / Chemical Drawing Rule

- **晶体图、化学式与蛋白/分子结构绘制**：凡涉及**晶体结构、化学式/分子结构式、蛋白质或三维分子构象**的绘制任务，必须优先使用本地工具库 `E:\CODE\Equivariant Geometric Deep Learning Workbench`，不要手写简陋的通用球棍示意图替代。化学结构式同时遵守目标期刊规范（如 ACS 推荐 ChemDraw *ACS Document 1996* 预设；RSC 原子标签 7 pt Arial/Helvetica）。

## Working Loop

1. **Scope & Venue**: Identify the data, scientific message, target venue, column layout (`single` / `onehalf` / `double`), and any user-supplied design/mockup (e.g., Gemini design image, sketch, or reference).
   - Load `venues/<venue>/spec.yaml` and `venues/<venue>/guide.md` (fall back to `venues/_default/spec.yaml` if unspecified).
   - Explicit user overrides (e.g., "ACS width, Arial font") always take precedence over venue defaults.
2. **Design & Implement**:
   - Follow the user's visual design if provided while keeping scientific data, uncertainty, and axis scales strictly faithful.
   - For Matplotlib, apply the venue preset via `lib/style.py` (`apply_venue("nature")`, `venue_figsize("nature", cols="double", aspect=0.45)`) rather than hand-typing boilerplate `rcParams`. Use `layout="constrained"` (enabled by default in `apply_venue`) and avoid `bbox_inches="tight"` when exact physical column width is required.
   - For RGB TIFF submissions (ACS/RSC/Nature), export via `save_rgb_tiff(fig, path, dpi=...)` to strip Matplotlib's default RGBA alpha channel with LZW compression.
   - For TeX/TikZ/PGFPlots, see `references/tex-rendering.md`.
3. **Render & Audit**:
   - Render at true physical publication size (PDF/SVG vector + PNG/TIFF as needed).
   - **Visually inspect the actual rendered image** for overlap, clipping, weak contrast, or cramped spacing.
   - Run `lib/check_fig.py <output-file> --venue <venue> --cols <single|double>` to audit physical width/height (mm), DPI, Type 3/embedded fonts, min font size, SVG text overlaps, and TIFF alpha channels.
   - Fix concrete visual or audit failures and re-render before delivering.
4. **Deliver**: Save the figure and reproducible plotting script to the user's requested location.

## Global Visual Rules (Every Figure)

- **Scientific truth first**: Never alter values, uncertainty semantics, scales, or labels to make a plot look cleaner. Connect only genuinely paired or ordered data; state `n` and error-bar definitions (SD/SEM/CI). Never apply undisclosed heavy smoothing/splines to hide noise—if plotting a smoothed trend, pair it with the raw trace or real uncertainty band.
- **Honest baselines & shared scales**: Bar/area charts MUST start at zero (use dot/line/dumbbell plots for small differences instead of truncated bars). Side-by-side panels comparing the same metric MUST share identical y-axis and colorbar limits (`sharey=True`, shared `vmin`/`vmax`).
- **Pure-black text by default (no gray or pale-tinted text)**: All standard figure text (titles, axis labels, ticks, panel letters, legends, annotations) MUST be pure black (`#000000`). **Never use any shade of gray** (light, mid, or dark gray) for text—avoid "web/dashboard muted typography" bleed. When text must be colored to match a semantic series or highlight, use only a **dark, high-contrast saturated hue** (never pastel, light blue, or washed-out tints; target >= 7:1 contrast on white, >= 4.5:1 hard floor).
- **Colorblind-safe & grayscale-legible**: Use restrained semantic palettes (`okabe_ito_on_white`, `tol_bright`, `nmi_pastel`; see `references/color-palettes.md`) plus redundant encoding (marker shape, dash, hatch, direct label). Never place pale text on a pale fill or use `jet`/`rainbow`.
- **Legible at print size**: Respect the venue's minimum font size and line width; draw at true physical column width and never shrink an oversized canvas down in LaTeX `\includegraphics`.
- **Minimal annotations & concise captions**: Do not clutter figures with excessive explanatory text, long callouts, or redundant notes inside the plot—keep only brief, essential labels. Figure captions must also stay concise and clear (state only key variables, sample size/error bars, and core takeaway—no verbose prose).
- **Frameless, non-overlapping, shared legends**: Never draw boxes, borders, or opaque frames around legends (`legend.frameon = False` / `frameon=False`). Never let `loc="best"` cover data marks. When multiple panels share the same methods, use one shared top/bottom legend (`fig.legend(..., ncol=...)`) instead of repeating legends per panel.
- **Clean ticks & zero overlaps**: Keep 4–6 major ticks per axis; avoid 45°/90° rotated tick labels (use horizontal bars or two-line wraps for long labels); absorb common scale factors/units (`×10⁻³`, `meV`, `ms`) into the axis label. Remove chartjunk and heavy grids; fold panel letters into left-aligned titles when dense layouts risk collisions.
- **Editable vector + hybrid rasterization**: Prefer vector PDF/SVG with editable fonts (`pdf.fonttype = 42`, `svg.fonttype = 'none'`); for dense layers (>5k scatter points, MD trajectories, UMAP/heatmaps), set `rasterized=True` (>=300–600 dpi) while keeping axes, ticks, text, and trend lines pure vector. Strip alpha channel for RGB TIFF rasters.
- **High-cohesion, low-coupling scripts**: Structure new paper plotting scripts cleanly into decoupled layers—(1) data loading/preprocessing, (2) shared venue/style/color config, (3) self-contained per-panel plotting functions (`plot_panel_a(ax, data)`), and (4) figure layout assembly & export (`main()`)—so individual panels or datasets can be revised independently without monolithic scripts.

## Venue Routing & References

| Target | Preset Directory | Highlights |
| :--- | :--- | :--- |
| **Nature & 子刊** | `venues/nature/` | 89 / 120–136 / 183 mm; 5–7 pt Arial/Helvetica; 8 pt bold `a, b`; >=0.25 pt lines; `nmi_pastel` |
| **CCF-A / ML 顶会** | `venues/ccf-a/` | 88.9 / 181.9 mm (variants: `neurips`, `iclr`, `icml`, `cvpr`, `usenix`); >=6 pt; Okabe-Ito; grayscale-safe |
| **ACS** | `venues/acs/` | <=84.6 / 177.8 mm; >=4.5 pt (Catal. >=8 pt); 300/600/1200 dpi; TOC 82.5×44.5 mm; ChemDraw 1996 |
| **RSC** | `venues/rsc/` | 83 / 171 mm; ~7 pt Arial/Helvetica; unified >=600 dpi; TOC 80×40 mm; 7 pt atom labels |
| **IOP** | `venues/iop/` | 85 / 150–174 mm; >=8 pt; >=0.3 pt lines; 300/600/1200 dpi |
| **Science (AAAS)** | `venues/science/` | 90 / 183 mm; 8 pt Arial/Helvetica; 10 pt bold `a, b` |
| **IEEE** | `venues/ieee/` | 88.9 / 181.9 mm; 9–10 pt; 300/600 dpi; mandatory grayscale safety |

- Adding new venues / merging external skills: `venues/README.md`
- Palettes & contrast: `references/color-palettes.md`
- Chart selection & uncertainty: `references/encoding-and-uncertainty.md`
- TeX / TikZ / PGFPlots: `references/tex-rendering.md`
- Visual anti-patterns: `assets/anti-pattern-atlas/`
