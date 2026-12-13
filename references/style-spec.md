# StyleSpec compilation

`StyleSpec` is the shared visual-language contract for the package's matplotlib, SVG,
and image-generation helpers. In the optional session runner it can be compiled from a
journal profile, style capsule, and inspected reference evidence. Ordinary figure work
does not need a `TaskSpec`, `DesignPacket`, session file, or serialized style report:
use applicable existing profile values in the plotting source, and use these helpers
when the package is available and appropriate for the backend.

The cross-family baseline is summarized in `SKILL.md` and detailed in
`references/global-visual-language.md`. A house preference is not a journal mandate;
select exact values from the requested venue, existing paper style, or concrete visual
reference rather than applying a fixed palette, font, or size to every figure.

## Required groups

- canvas and panel backgrounds;
- semantic palette roles and OKLCH/LAB evidence where available;
- font family, title/body/tick/annotation relative sizes, weights, and line height;
- stroke widths, marker shape/size/edge, opacity, grid/spine/tick rules;
- legend geometry, corner radius, annotation/callout/arrow treatment;
- panel gaps, whitespace rhythm, information density, and axis treatment.

## Renderer boundary

Use the shared implementations:

- `apply_style_spec_matplotlib()` for rcParams and plotting tokens;
- `apply_style_spec_svg()` for CSS/vector tokens;
- `build_image_generation_style_prompt()` for image-rich panels.

When using the package renderers, pass the same `StyleSpec` to rendering and applicable
QA. For direct plotting, keep selected values in the source and verify the actual
render. A fixed palette, Arial choice, or spine/grid convention is not a universal
requirement; a concrete reference, active journal profile, existing paper style, or
explicit user requirement takes precedence.

## Quality versus fidelity

`reference_alignment_score`, `aesthetic_quality_score`, and
`scientific_correctness_score` are recorded separately. A high fidelity score does not
make an unattractive source an aesthetic champion, and a reconstruction preview is never
the canonical style source.
