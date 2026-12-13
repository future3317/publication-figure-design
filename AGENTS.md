# Project Instructions

This repository is a lean, extensible **Publication Figure Design** skill.

## Structure

- `SKILL.md`: Thin agent-facing entry point.
- `venues/`: Modular per-journal/conference presets (`spec.yaml`, `guide.md`, optional `recipes/`).
- `lib/style.py`: Lightweight Matplotlib venue-preset helper (`apply_venue`, `venue_figsize`, `list_venues`).
- `lib/check_fig.py`: Output-file verifier for real rendered PDF/PNG/SVG artifacts (dimensions, DPI, fonts, clipping).
- `references/`: Concise domain guides (palettes, encoding/uncertainty, TeX).
- `assets/anti-pattern-atlas/`: Small before/after visual anti-pattern reference set.

## Python Environment

Run repository Python commands with the `piepaper` environment:

```powershell
& "D:\Anaconda\envs\piepaper\python.exe" <script>
```

## Extending With External Skills or New Venues

When integrating external figure skills (e.g., CCF-A skill, Nature skill) or adding a new journal/conference:
1. Put hard numeric specs (widths, max height, font sizes, DPI, formats) in `venues/<name>/spec.yaml`.
2. Put venue-specific visual guidance and reviewer pitfalls in `venues/<name>/guide.md`.
3. Put reusable plotting templates in `venues/<name>/recipes/` rather than bloating `SKILL.md`.
4. Verify with `lib/check_fig.py` and `pytest`.
