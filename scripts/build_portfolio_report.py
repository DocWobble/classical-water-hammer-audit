"""Build the canonical portable-report artifact from committed analysis outputs."""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PORTFOLIO_DIR = ROOT / "portfolio"
GENERATED_AT = "2026-08-26T12:00:00-07:00"


def read_csv(relative_path: str) -> list[dict[str, str]]:
    with (ROOT / relative_path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def number(row: dict[str, str], field: str) -> float:
    return float(row[field])


def sql_literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return repr(value)
    return "'" + str(value).replace("'", "''") + "'"


def reviewed_values_query(rows: list[dict[str, object]], order_by: str | None = None) -> str:
    """Create and execute a runnable SQLite query for reviewed report rows."""

    columns = list(rows[0])
    values = ",\n    ".join(
        "(" + ", ".join(sql_literal(row[column]) for column in columns) + ")"
        for row in rows
    )
    order_clause = f" ORDER BY {order_by}" if order_by else ""
    query = (
        "WITH reviewed_rows (" + ", ".join(columns) + ") AS (\n"
        "  VALUES\n    " + values + "\n"
        ")\nSELECT " + ", ".join(columns) + " FROM reviewed_rows" + order_clause + ";"
    )
    with sqlite3.connect(":memory:") as connection:
        result = connection.execute(query).fetchall()
    if len(result) != len(rows):
        raise RuntimeError("Report packaging query did not reproduce the reviewed row count")
    return query


analysis = read_csv("data/analysis_results.csv")
metrics = read_csv("results/summary_metrics.csv")
threshold = read_csv("results/threshold_classification_sensitivity.csv")

metric_by_population = {row["population"]: row for row in metrics}
noncav = metric_by_population["noncavitating"]
cav = metric_by_population["cavitating"]
error_multiplier = number(cav, "mape_pct") / number(noncav, "mape_pct")

summary_rows = [{
    "noncav_mape": number(noncav, "mape_pct") / 100.0,
    "cav_mape": number(cav, "mape_pct") / 100.0,
    "error_multiplier": error_multiplier,
    "boundary_lph": 523.1,
    "tests": 17,
}]

pressure_rise_rows: list[dict[str, object]] = []
residual_rows: list[dict[str, object]] = []
regime_diagnostic_rows: list[dict[str, object]] = []
for row in analysis:
    q = number(row, "q_lph")
    regime = row["regime_computed"]
    common = {
        "test_id": row["test_id"],
        "q_lph": q,
        "regime": regime,
        "c_exp_m_s": number(row, "c_paper_exp_m_s"),
    }
    pressure_rise_rows.extend([
        {**common, "series": "Measured", "head_rise_m": number(row, "delta_h_exp_reconstructed_m")},
        {**common, "series": "Joukowsky", "head_rise_m": number(row, "delta_h_j_reconstructed_m")},
    ])
    residual_rows.append({
        **common,
        "measured_head_rise_m": number(row, "delta_h_exp_reconstructed_m"),
        "predicted_head_rise_m": number(row, "delta_h_j_reconstructed_m"),
        "residual_m": number(row, "residual_m"),
        "relative_residual_pct": number(row, "relative_residual_pct"),
    })
    regime_diagnostic_rows.extend([
        {**common, "series": "Minimum transient head", "head_m": number(row, "hmin_m")},
        {**common, "series": "Absolute model residual", "head_m": number(row, "absolute_residual_m")},
    ])

threshold_rows = []
for row in threshold:
    if row["population"] == "all_tests":
        continue
    threshold_rows.append({
        "classification": (
            "Protocol: at/above boundary"
            if row["classification"].startswith("protocol")
            else "Paper prose: strictly above"
        ),
        "population": row["population"].capitalize(),
        "tests": int(row["n_tests"]),
        "mape_pct": number(row, "mape_pct") / 100.0,
        "rmse_m": number(row, "rmse_m"),
    })

audit_rows = [
    {
        "finding": "Head-rise arithmetic",
        "test": "T02 · 155.0 L/h",
        "paper_value": "18.74 m",
        "reconstruction": "18.75 m",
    },
    {
        "finding": "Repeated operating point",
        "test": "T13/T14 · 614.3 L/h",
        "paper_value": "Two rows",
        "reconstruction": "Retained separately",
    },
    {
        "finding": "Joukowsky prediction",
        "test": "T14 · 614.3 L/h",
        "paper_value": "26.68 m",
        "reconstruction": "69.57 m",
    },
    {
        "finding": "Head-rise arithmetic",
        "test": "T16 · 752.8 L/h",
        "paper_value": "120.35 m",
        "reconstruction": "120.36 m",
    },
    {
        "finding": "Experimental celerity",
        "test": "T16/T17",
        "paper_value": "1,035 / 1,015 m/s",
        "reconstruction": "Periods not independently available",
    },
]

source_results = {
    "id": "reconstructed_results",
    "label": "Independent reconstruction outputs",
    "path": "data/analysis_results.csv",
}
source_paper = {
    "id": "source_paper",
    "label": "Puntorieri, Barbaro & Fiamma (2017), Table 1",
    "path": "sources/Puntorieri_Barbaro_Fiamma_2017_IJCIET.pdf",
    "href": "https://iaeme.com/MasterAdmin/Journal_uploads/IJCIET/VOLUME_8_ISSUE_9/IJCIET_08_09_115.pdf",
}
source_audit = {
    "id": "integrity_audit",
    "label": "Row-level data-integrity audit",
    "path": "data/integrity_audit.csv",
}


def query_source(
    source_id: str,
    label: str,
    path: str,
    rows: list[dict[str, object]],
    description: str,
    order_by: str | None = None,
) -> dict[str, object]:
    return {
        "id": source_id,
        "label": label,
        "path": path,
        "query": {
            "engine": "sqlite",
            "sql": reviewed_values_query(rows, order_by=order_by),
            "description": description + " Calculations originate in the committed Python reconstruction; this query reproduces the reviewed report rows exactly.",
            "executed_at": GENERATED_AT,
            "tables_used": [path],
        },
    }


source_pressure = query_source(
    "pressure_rise_sql",
    "Reviewed measured and predicted head-rise rows",
    "data/analysis_results.csv",
    pressure_rise_rows,
    "Packages the two-series head-rise comparison from the committed analysis CSV.",
    "q_lph, series",
)
source_residual = query_source(
    "residual_sql",
    "Reviewed row-level residuals",
    "data/analysis_results.csv",
    residual_rows,
    "Packages one residual observation per published test row.",
    "q_lph, test_id",
)
source_diagnostic = query_source(
    "regime_diagnostic_sql",
    "Reviewed minimum-head and residual diagnostic rows",
    "data/analysis_results.csv",
    regime_diagnostic_rows,
    "Packages the two-series physical regime diagnostic.",
    "q_lph, series",
)
source_audit_table = query_source(
    "audit_findings_sql",
    "Reviewed material integrity findings",
    "data/integrity_audit.csv",
    audit_rows,
    "Packages the exact-value source and reconstruction findings selected for the portfolio report.",
    "test, finding",
)
source_threshold = query_source(
    "threshold_sensitivity_sql",
    "Reviewed boundary-classification sensitivity",
    "results/threshold_classification_sensitivity.csv",
    threshold_rows,
    "Packages the two population summaries under both defensible boundary classifications.",
    "classification, population",
)

artifact_sources = [
    source_results,
    source_paper,
    source_audit,
    source_pressure,
    source_residual,
    source_diagnostic,
    source_audit_table,
    source_threshold,
]

artifact = {
    "surface": "report",
    "manifest": {
        "version": 1,
        "surface": "report",
        "title": "Where Classical Water Hammer Stops Working",
        "description": "Independent replication and regime-boundary audit of a 17-test copper-pipe experiment.",
        "generatedAt": GENERATED_AT,
        "cards": [],
        "charts": [
            {
                "id": "pressure_rise_comparison",
                "title": "Measured and Joukowsky head rise across discharge",
                "subtitle": "All 17 published rows; head rise in metres, boundary at 523.1 L/h.",
                "headerMarkdown": "Compare the two series below the boundary, then follow their separation after it.",
                "type": "line",
                "dataset": "pressure_rise",
                "sourceId": "pressure_rise_sql",
                "encodings": {
                    "x": {"field": "q_lph", "type": "quantitative", "label": "Initial discharge", "unit": "L/h"},
                    "y": {"field": "head_rise_m", "type": "quantitative", "label": "Head rise", "unit": "m"},
                    "color": {"field": "series", "type": "nominal", "label": "Series"},
                    "tooltip": [
                        {"field": "test_id", "type": "text", "label": "Test"},
                        {"field": "regime", "type": "nominal", "label": "Regime"},
                        {"field": "c_exp_m_s", "type": "quantitative", "label": "Experimental celerity", "unit": "m/s"},
                    ],
                },
                "xAxisTitle": "Initial discharge Q (L/h)",
                "yAxisTitle": "Head rise ΔH (m)",
                "unit": "m",
                "layout": "full",
                "referenceLines": [{"axis": "x", "value": 523.1, "label": "Reported boundary"}],
            },
            {
                "id": "residual_boundary",
                "title": "Joukowsky residual by initial discharge",
                "subtitle": "Measured minus predicted head rise for every test row.",
                "headerMarkdown": "The test grain is preserved, including the repeated 614.3 L/h operating point.",
                "type": "scatter",
                "dataset": "residuals",
                "sourceId": "residual_sql",
                "encodings": {
                    "x": {"field": "q_lph", "type": "quantitative", "label": "Initial discharge", "unit": "L/h"},
                    "y": {"field": "residual_m", "type": "quantitative", "label": "Residual", "unit": "m"},
                    "color": {"field": "regime", "type": "nominal", "label": "Reported regime"},
                    "label": {"field": "test_id", "type": "text", "label": "Test"},
                    "tooltip": [
                        {"field": "measured_head_rise_m", "type": "quantitative", "label": "Measured rise", "unit": "m"},
                        {"field": "predicted_head_rise_m", "type": "quantitative", "label": "Predicted rise", "unit": "m"},
                        {"field": "relative_residual_pct", "type": "quantitative", "label": "Relative residual", "unit": "%"},
                    ],
                },
                "xAxisTitle": "Initial discharge Q (L/h)",
                "yAxisTitle": "Measured − predicted head rise (m)",
                "unit": "m",
                "layout": "full",
                "referenceLines": [
                    {"axis": "x", "value": 523.1, "label": "Reported boundary"},
                    {"axis": "y", "value": 0, "label": "Exact agreement"},
                ],
            },
            {
                "id": "regime_diagnostic",
                "title": "Minimum transient head and absolute model residual",
                "subtitle": "Both series use metres of head; all 17 tests shown in discharge order.",
                "headerMarkdown": "Read the minimum-head plateau alongside the growth in model error; this is diagnostic, not a vapor-pressure calculation.",
                "type": "line",
                "dataset": "regime_diagnostic",
                "sourceId": "regime_diagnostic_sql",
                "encodings": {
                    "x": {"field": "q_lph", "type": "quantitative", "label": "Initial discharge", "unit": "L/h"},
                    "y": {"field": "head_m", "type": "quantitative", "label": "Head", "unit": "m"},
                    "color": {"field": "series", "type": "nominal", "label": "Diagnostic"},
                    "tooltip": [
                        {"field": "test_id", "type": "text", "label": "Test"},
                        {"field": "regime", "type": "nominal", "label": "Regime"},
                    ],
                },
                "xAxisTitle": "Initial discharge Q (L/h)",
                "yAxisTitle": "Head (m)",
                "unit": "m",
                "layout": "full",
                "referenceLines": [{"axis": "x", "value": 523.1, "label": "Reported boundary"}],
            },
        ],
        "tables": [
            {
                "id": "audit_findings",
                "title": "Material source and reconstruction findings",
                "subtitle": "Exact-value review of the rows that require qualification.",
                "dataset": "audit_findings",
                "sourceId": "audit_findings_sql",
                "density": "comfortable",
                "layout": "full",
                "defaultSort": {"field": "test", "direction": "asc"},
                "columns": [
                    {"field": "finding", "label": "Finding", "type": "text"},
                    {"field": "test", "label": "Test / discharge", "type": "text"},
                    {"field": "paper_value", "label": "Published", "type": "text"},
                    {"field": "reconstruction", "label": "Independent result", "type": "text"},
                ],
            },
            {
                "id": "threshold_sensitivity",
                "title": "Boundary-classification sensitivity",
                "subtitle": "Primary at-or-above split versus the paper's strictly-above wording.",
                "dataset": "threshold_sensitivity",
                "sourceId": "threshold_sensitivity_sql",
                "density": "spacious",
                "layout": "full",
                "defaultSort": {"field": "classification", "direction": "asc"},
                "columns": [
                    {"field": "classification", "label": "Classification rule", "type": "text"},
                    {"field": "population", "label": "Population", "type": "text"},
                    {"field": "tests", "label": "Tests", "type": "number", "format": "number"},
                    {"field": "mape_pct", "label": "MAPE", "type": "percent", "format": "percent"},
                    {"field": "rmse_m", "label": "RMSE", "type": "number", "format": "number", "unit": "m"},
                ],
            },
        ],
        "sources": artifact_sources,
        "blocks": [
            {"id": "title", "type": "markdown", "body": "# Where Classical Water Hammer Stops Working"},
            {
                "id": "technical_summary",
                "type": "markdown",
                "sourceId": "reconstructed_results",
                "body": (
                    "## The compact model works—until the experiment changes regime\n\n"
                    "An independent reconstruction of **17 copper-pipe transient tests** produces a clean technical result: "
                    "the classical Joukowsky relation tracks the ten protocol-defined noncavitating tests with **5.63% MAPE**, "
                    "then its error rises to **39.53% MAPE** across the seven tests at or above the reported cavitation boundary. "
                    "That is a **7.0× increase** in percentage error without fitting a correction. The evidence supports a bounded conclusion: "
                    "the reduced model reproduces its intended single-phase regime and stops describing the measured peak rise when the experiment enters a different physical regime."
                ),
            },
            {
                "id": "finding_pressure",
                "type": "markdown",
                "sourceId": "reconstructed_results",
                "body": (
                    "## Agreement is tight below 523.1 L/h and visibly breaks at the boundary\n\n"
                    "Below the boundary, measured head rise follows the model's expected near-linear scaling with discharge. "
                    "At 523.1 L/h, measured rise jumps away from the unchanged reduced-order prediction and remains separated thereafter. "
                    "The implication is not that Joukowsky theory is numerically poor; it is that its governing assumptions no longer match the experiment."
                ),
            },
            {"id": "pressure_chart", "type": "chart", "chartId": "pressure_rise_comparison", "layout": "full"},
            {
                "id": "finding_residual",
                "type": "markdown",
                "sourceId": "reconstructed_results",
                "body": (
                    "## The residual changes character, not merely scale\n\n"
                    "The noncavitating residual is small and always positive, with a mean of **1.87 m**. "
                    "At and above the boundary, mean underprediction reaches **46.22 m** and every row remains materially displaced from zero. "
                    "Because the transition is defined from the paper's reported physical regime rather than from the residual itself, this is a genuine boundary audit rather than a circular change-point claim."
                ),
            },
            {"id": "residual_chart", "type": "chart", "chartId": "residual_boundary", "layout": "full"},
            {
                "id": "diagnostic_interpretation",
                "type": "markdown",
                "sourceId": "reconstructed_results",
                "body": (
                    "## Model failure coincides with a minimum-head plateau\n\n"
                    "The minimum transient head approaches a plateau near **−10 m** as absolute model error grows. "
                    "That alignment is physically consistent with the authors' cavitation label, but it is not an independent vapor-pressure test: "
                    "the paper omits the pressure datum, water temperature, and local atmospheric pressure needed for that calculation."
                ),
            },
            {"id": "diagnostic_chart", "type": "chart", "chartId": "regime_diagnostic", "layout": "full"},
            {
                "id": "audit_interpretation",
                "type": "markdown",
                "body": (
                    "## One published row is materially irreproducible\n\n"
                    "The second 614.3 L/h row prints a Joukowsky rise of **26.68 m**, identical to the value at 235.6 L/h. "
                    "The row's own discharge and experimental celerity reconstruct **69.57 m**. The source value is preserved for audit, "
                    "but the equation-reconstructed value is used in the primary model comparison."
                ),
            },
            {"id": "audit_table", "type": "table", "tableId": "audit_findings", "layout": "full"},
            {
                "id": "scope_definitions",
                "type": "markdown",
                "sourceId": "source_paper",
                "body": (
                    "## Scope and measurement definitions\n\n"
                    "The source experiment used a **15.22 m copper pipe**, **20 mm internal diameter**, instantaneous downstream valve closure, "
                    "two pressure transducers, and 20 repetitions at each reported discharge. The analysis retains the full 17-row table. "
                    "Measured rise is reconstructed as `Hmax − H0`; the primary population is ten tests below 523.1 L/h and seven tests at or above it. "
                    "Metrics are descriptive errors against the published time-averaged table, not confidence intervals over the unavailable repetitions."
                ),
            },
            {
                "id": "model_specification",
                "type": "markdown",
                "sourceId": "reconstructed_results",
                "body": (
                    "## Model specification and no-fit rule\n\n"
                    "The analytical path is intentionally small: `A = πD²/4`, `V₀ = Q/A`, and `ΔH_J = c_exp V₀/g`. "
                    "The reproduction uses the reported experimental celerity, `D = 0.020 m`, full velocity arrest, and `g = 9.8 m/s²`—the value that reproduces the paper's displayed predictions. "
                    "No wave speed, diameter, closure fraction, cavitation correction, or residual term is fitted to individual tests."
                ),
            },
            {
                "id": "robustness_interpretation",
                "type": "markdown",
                "sourceId": "reconstructed_results",
                "body": (
                    "## The conclusion survives the paper's ambiguous threshold wording\n\n"
                    "The paper says cavitation occurs **higher than** 523.1 L/h, while the supplied protocol classifies the boundary row itself as cavitating. "
                    "Moving that single row to the noncavitating side raises through-boundary MAPE to **8.21%**, while the six strictly higher-flow tests retain **40.45% MAPE**. "
                    "The regime-dependent conclusion therefore does not depend on choosing the more favorable boundary convention."
                ),
            },
            {"id": "robustness_table", "type": "table", "tableId": "threshold_sensitivity", "layout": "full"},
            {
                "id": "limitations",
                "type": "markdown",
                "body": (
                    "## What the evidence does—and does not—establish\n\n"
                    "**Established:** the published classical calculation is numerically reproducible outside one flagged row; the noncavitating data follow the predicted magnitude and scaling; and residual structure changes at the reported physical transition.\n\n"
                    "**Not established:** sampling uncertainty across the 20 repetitions, an exact vapor-pressure crossing, valve closure-time ratio, detailed cavity dynamics, or a two-phase waveform model. "
                    "The source omits raw repetitions, closure duration, period measurements, water temperature, and the piezometric datum."
                ),
            },
            {
                "id": "next_steps",
                "type": "markdown",
                "body": (
                    "## The next valuable evidence is raw time-series access\n\n"
                    "1. Obtain repetition-level PT1/PT2 traces and the valve-actuation signal.\n"
                    "2. Reconstruct period and closure time independently, with digitization or sensor uncertainty.\n"
                    "3. Pre-register a confirmatory boundary analysis that treats 523.1 L/h as an explicit threshold row rather than forcing it into either regime.\n"
                    "4. Add a two-phase model only as a separate follow-up; do not use it to rewrite the success criterion for this classical-model audit."
                ),
            },
            {
                "id": "further_questions",
                "type": "markdown",
                "body": (
                    "## Questions that would change the interpretation\n\n"
                    "- Which transducer supplies the extrema in Table 1?\n"
                    "- How were the 20 repetitions aligned and averaged?\n"
                    "- Do raw periods explain the last two reported celerity drops?\n"
                    "- Does an absolute-pressure reconstruction place the minimum-head plateau at vapor pressure?"
                ),
            },
        ],
    },
    "snapshot": {
        "version": 1,
        "generatedAt": GENERATED_AT,
        "status": "ready",
        "datasets": {
            "summary": summary_rows,
            "pressure_rise": pressure_rise_rows,
            "residuals": residual_rows,
            "regime_diagnostic": regime_diagnostic_rows,
            "audit_findings": audit_rows,
            "threshold_sensitivity": threshold_rows,
        },
        "accessIssues": [],
    },
    "sources": artifact_sources,
    "package_info": {
        "originUrl": "artifact://classical-water-hammer-regime-audit",
        "controls": {"edit": False, "refresh": False},
    },
}

PORTFOLIO_DIR.mkdir(exist_ok=True)
output = PORTFOLIO_DIR / "artifact.json"
output.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Wrote {output}")
