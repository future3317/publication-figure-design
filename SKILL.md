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

- **Scientific truth first**: Never alter values, uncertainty semantics, scales, or labels to make a plot look cleaner. Connect only genuinely paired or ordered data; state `n` and error-bar definitions (SD/SEM/CI).
- **Colorblind-safe & grayscale-legible**: Use restrained semantic palettes (`okabe_ito_on_white`, `tol_bright`, `nmi_pastel`; see `references/color-palettes.md`) plus redundant encoding (marker shape, dash, hatch, direct label). Never place pale text on a pale fill or use `jet`/`rainbow`.
- **Legible at print size**: Respect the venue's minimum font size and line width; never shrink an oversized canvas down in LaTeX `\includegraphics`.
- **Zero overlaps & clean geometry**: Remove chartjunk and heavy grids; no clipped labels or colliding text (in dense multi-panel figures, fold panel letters into left-aligned titles).
- **Editable vector output**: Prefer vector PDF/SVG with editable fonts (`pdf.fonttype = 42`, `svg.fonttype = 'none'`); strip alpha channel for RGB TIFF rasters.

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
