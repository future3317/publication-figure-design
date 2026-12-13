# CCF-A / Top CS & ML Conference Figure Guide

Distilled from `ccfa-skills/ccfa-paper-figures` (AI, Security, SE, PL, Systems, Architecture, Networking).

## 1. Publisher & Conference Profiles
- **Default strict**: 3.50 in (88.9 mm) single-col / 7.16 in (181.9 mm) double-col, PDF + SVG vector.
- **NeurIPS / ICLR (1-col)**: `\textwidth` = 5.5 in (139.7 mm) → use `variant="neurips"` or `"iclr"`.
- **ICML / CVPR / AAAI / ACL (2-col)**: `\columnwidth` = 3.25 in (82.5 mm), `\textwidth` = 6.75–6.875 in (171.5–174.6 mm).
- **ACM / ACM TAPS** (CCS, SIGCOMM, FSE, SOSP, PLDI, OOPSLA): Accepts SVG/PDF/EPS/PNG/TIFF; embed fonts; trim excess whitespace; prepare separate ACM figure descriptions.
- **IEEE** (S&P, INFOCOM, CVPR/ICCV): Vector PDF/EPS preferred; >=300 DPI color, >=600 DPI B&W line art; 9–10 pt at full size; **mandatory grayscale & redundant encoding**; never use the Lena image.
- **USENIX** (USENIX Security, OSDI, NSDI, FAST): 7 × 9 in two-column text block; must be legible in grayscale print.

## 2. Typography, Overlaps & Layout
- **Text Floor**: Never below **6 pt** in SVG/PDF; target **7.5–9 pt** at final paper width so figures survive 1-column scaling without shrinking in `\includegraphics`.
- **No Text Collisions**: In dense multi-panel figures, fold panel letters into left-aligned titles (`a  Throughput by scenario`) when standalone letters collide with axes/titles.
- **Colorbars**: Give ticks/units clear padding, or move the unit into the panel title/caption if narrow.
- **Direct Labels vs Legends**: Use direct labels only when sparse and spatially stable; for crowded ECDF/scatter plots, use a compact legend outside or in clean whitespace.

## 3. Schematics, Palette & Integrity
- **Schematic-Led Composites**: Allocate ~50% height to the dominant architecture/workflow hero panel and place quantitative validation panels below it; share one palette across schematic and plots. Prefer Matplotlib primitives or TikZ/PGFPlots over Mermaid/Graphviz for camera-ready composites.
- **Colorblind & Grayscale**: Use Okabe-Ito (`#0072B2`, `#E69F00`, `#009E73`, `#D55E00`, `#CC79A7`, `#56B4E9`) + redundant encoding (marker shape, line dash, hatch).
- **Domain Integrity**:
  - AI: show train/val/test split, benchmark version, seeds/variance; no qualitative cherry-picking.
  - Security: define ASR, detection rate, FPR/FNR, overhead, and threat assumptions.
  - Systems/SE/PL: state workload, hardware, sample size, and tail latency/uncertainty.
- **Export**: Always `pdf.fonttype = 42` (prevents Type 3 rejections on PaperPlaza / IEEE PDF eXpress / OpenReview). Verify with `lib/check_fig.py <file> --venue ccf-a`.
