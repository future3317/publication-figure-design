"""Taxonomy and reference-library coverage audit for scientific figure families."""

from __future__ import annotations

import argparse
import json
from typing import Any


FIGURE_FAMILIES: dict[str, dict[str, Any]] = {
    "comparison_effect": {
        "figure_types": ["grouped_bar", "bar_comparison", "grouped_violin", "boxplot", "raincloud", "forest_interval", "bland_altman"],
        "selection_rule": "Use categorical marks for independent groups; use dots/lines or an interval plot for paired effects and preserve the replicate distribution.",
        "must_observe": ["group spacing and baseline", "raw-point/interval treatment", "comparison direction and zero reference"],
    },
    "distribution_uncertainty": {
        "figure_types": ["distribution_grid", "histogram_overlay", "density", "ridge", "ecdf", "survival"],
        "selection_rule": "Show the observed distribution before summarizing it; choose ECDF or survival curves when rank/time-to-event information is the claim.",
        "must_observe": ["bin or bandwidth logic", "sample points and n", "interval/quantile definition", "shared or independent scales"],
    },
    "trend_trajectory": {
        "figure_types": ["line_trend", "line_grid", "learning_curves", "time_series", "event_timeline", "trajectory"],
        "selection_rule": "Use lines only when x has an ordered or continuous meaning; distinguish repeated measurements, trajectories, and event times.",
        "must_observe": ["x ordering and sampling cadence", "line identity across panels", "ribbon meaning", "missingness and endpoint treatment"],
    },
    "paired_operating_point": {
        "figure_types": ["paired_comparison", "operating_point", "dumbbell", "slopegraph", "small_multiple_comparison"],
        "selection_rule": "Use connected pairs or aligned small multiples for matched observations; do not imply a continuous trend between method-specific operating states.",
        "must_observe": ["pair identity", "connection direction", "reference/target ordering", "uncertainty and overlap"],
    },
    "classification_diagnostics": {
        "figure_types": ["roc", "pr_curve", "calibration", "confusion_matrix", "lift_gain", "decision_curve"],
        "selection_rule": "Separate ranking (ROC/PR) from probability quality (calibration) and threshold decisions; report prevalence and the operating point.",
        "must_observe": ["class prevalence", "threshold markers", "diagonal/baseline meaning", "bin counts or confidence bands"],
    },
    "relationship_embedding": {
        "figure_types": ["scatter_bubble", "scatter_marginal", "scatter_regression", "pca", "umap", "tsne", "manifold_3d", "correlation"],
        "selection_rule": "Use scatter geometry for relationships and embedding maps for geometry in a learned space; do not turn an embedding into a causal or quantitative axis claim.",
        "must_observe": ["axis units or embedding disclaimer", "point/label density", "regression and uncertainty", "occlusion and outlier policy"],
    },
    "matrix_array": {
        "figure_types": ["heatmap", "heatmap_grid", "correlation_matrix", "confusion_matrix", "clustermap", "network_matrix"],
        "selection_rule": "Declare the matrix normalization and color midpoint; use clustering only when the ordering is evidence rather than decoration.",
        "must_observe": ["row/column order", "color scale and midpoint", "cell text contrast", "missing/zero encoding", "dendrogram or separators"],
    },
    "network_flow_set": {
        "figure_types": ["network", "network_matrix", "sankey", "alluvial", "chord", "upset", "venn", "pathway"],
        "selection_rule": "Use nodes/edges for relational structure, flow widths for conserved quantities, and UpSet for many-set membership; never use line crossings as an unencoded channel.",
        "must_observe": ["node/edge roles", "direction and arrowheads", "weight scale", "layout stability", "label collision strategy"],
    },
    "spatial_image": {
        "figure_types": ["spatial_image_plate", "microscopy", "segmentation_overlay", "map", "spatial_field", "single_cell_systems", "in_vivo_efficacy"],
        "selection_rule": "Pair image evidence with quantitative readouts; preserve scale, orientation, acquisition context, and any segmentation/registration uncertainty.",
        "must_observe": ["scale bar and orientation", "crop/field-of-view", "overlay semantics", "intensity normalization", "quantification linkage"],
    },
    "mechanism_architecture": {
        "figure_types": ["mechanism_schematic", "architecture_schematic", "conceptual_multi_panel", "material_mechanism", "workflow", "pipeline", "causal_diagram"],
        "selection_rule": "Use a schematic to explain entities and transformations, then support the mechanism with data panels; distinguish semantic arrows from measured vectors.",
        "must_observe": ["object geometry/material", "arrow path and direction", "stage grouping", "occlusion/layer order", "legend or direct-label scope"],
    },
    "multi_axis_comparison": {
        "figure_types": ["radar_grid", "radar", "radial_bar", "radial_arc_bar"],
        "selection_rule": "Use polar/radial encodings only when the angular categories and radial scale remain readable at final size; preserve the independent meaning of area, radius, fill, and outline.",
        "must_observe": ["angular category order", "radial baseline and ticks", "overlap/transparency", "legend separation", "label clearance"],
    },
    "image_quantitative_composite": {
        "figure_types": ["spatial_image_plate", "microscopy", "segmentation_overlay", "single_cell_systems", "in_vivo_efficacy", "mixed_multi_panel"],
        "selection_rule": "Pair image evidence with a linked quantitative readout; preserve scale, orientation, acquisition context, and the mapping between image regions and measurements.",
        "must_observe": ["scale bar and orientation", "image-to-quantification linkage", "crop/field-of-view", "normalization", "panel balance"],
    },
    "asymmetric_multi_panel": {
        "figure_types": ["comparison_composite", "conceptual_multi_panel", "mixed_multi_panel", "validation_perturbation"],
        "selection_rule": "Use an asymmetric hero panel only when it carries the primary claim; subordinate panels must retain a readable relationship to that hero.",
        "must_observe": ["hero-panel dominance", "reading order", "shared alignment lines", "cross-panel annotation grammar", "gutter rhythm"],
    },
    "statistical_discovery": {
        "figure_types": ["volcano", "ma", "manhattan", "enrichment", "forest", "forest_interval", "funnel", "effect_size"],
        # These references retain their primary semantic family, but provide
        # useful discovery-figure grammar (thresholds, effect comparisons,
        # dense statistical annotation) when a direct subtype is unavailable.
        "related_visual_types": ["scatter_regression", "ridge", "multi_group_comparison", "multi_panel_statistical"],
        "selection_rule": "Make the statistical threshold and multiplicity context visible; highlight discoveries without hiding the full tested population.",
        "must_observe": ["threshold lines", "significance/effect axes", "label selection", "multiple-testing or interval meaning"],
    },
    "optimization_sensitivity": {
        "figure_types": ["ablation", "bar_ablation", "sensitivity", "perturbation", "robustness", "pareto", "scaling_analysis", "benchmark"],
        "selection_rule": "Use one controlled change per ablation and reserve scaling/Pareto views for ordered resource or trade-off variables; show uncertainty across seeds.",
        "must_observe": ["baseline/control", "changed component", "resource axis", "seed/replicate uncertainty", "dominated vs selected points"],
    },
}


def _champion_families() -> set[str]:
    """Read champion family names from the champion board."""
    try:
        from pathlib import Path
        path = Path(__file__).resolve().parents[1] / "assets" / "reference-benchmarks" / "champion_board.json"
        board = json.loads(path.read_text(encoding="utf-8"))
        return set(board.get("families", {}).keys())
    except Exception:
        return set()


def build_coverage_report(library: Any) -> dict[str, Any]:
    """Measure four-level reference coverage for every taxonomy family."""
    champion_families = _champion_families()
    families: list[dict[str, Any]] = []
    for family_id, spec in FIGURE_FAMILIES.items():
        refs: dict[str, Any] = {}
        lookup_types = list(spec["figure_types"]) + list(spec.get("related_visual_types", []))
        for figure_type in lookup_types:
            for ref in library.query(figure_type=figure_type):
                refs[ref.id] = ref
            # Reviewed family seeds establish taxonomy coverage but are not
            # recommendations for ordinary figure generation.
            for ref in library.list(scope="family-seed", figure_type=figure_type, review_status="reviewed"):
                refs[ref.id] = ref
        ids = sorted(refs)
        reviewed = [rid for rid in ids if getattr(refs[rid].metadata, "review_status", None) == "reviewed" or refs[rid].metadata.get("review_status") == "reviewed"]
        production_ready = [rid for rid in ids if refs[rid].metadata.get("production_ready") is True]
        families.append({
            "id": family_id,
            "figure_types": spec["figure_types"],
            **({"related_visual_types": spec["related_visual_types"]} if spec.get("related_visual_types") else {}),
            "candidate_ids": ids[:8],
            "reference_count": len(ids),
            "reviewed_count": len(reviewed),
            "production_ready_count": len(production_ready),
            "coverage": {
                "presence": bool(ids),
                "reviewed": bool(reviewed),
                "production_ready": bool(production_ready),
                "champion": family_id in champion_families,
            },
            "covered": bool(ids),
        })
    presence = sum(1 for item in families if item["coverage"]["presence"])
    reviewed = sum(1 for item in families if item["coverage"]["reviewed"])
    production_ready = sum(1 for item in families if item["coverage"]["production_ready"])
    champion = sum(1 for item in families if item["coverage"]["champion"])
    return {
        "family_count": len(families),
        "covered_family_count": presence,
        "missing_families": [item["id"] for item in families if not item["coverage"]["presence"]],
        "coverage_levels": {
            "presence": presence,
            "reviewed": reviewed,
            "production_ready": production_ready,
            "champion": champion,
        },
        "families": families,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-root", type=str)
    args = parser.parse_args()
    try:
        from .reference_library import ReferenceLibrary
    except ImportError:  # pragma: no cover - direct CLI execution
        from reference_library import ReferenceLibrary
    library = ReferenceLibrary(root=args.skill_root) if args.skill_root else ReferenceLibrary()
    report = build_coverage_report(library)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
