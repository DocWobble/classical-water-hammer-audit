from pathlib import Path

import numpy as np

from src.water_hammer_audit import (
    CAVITATION_BOUNDARY_LPH,
    integrity_audit,
    joukowsky_head,
    reconstruct_dataset,
    summary_metrics,
)


ROOT = Path(__file__).resolve().parents[1]


def test_source_table_has_all_17_tests_and_protocol_split():
    df = reconstruct_dataset(ROOT / "data" / "published_tests.csv")
    assert len(df) == 17
    assert (df["q_lph"] < CAVITATION_BOUNDARY_LPH).sum() == 10
    assert (df["q_lph"] >= CAVITATION_BOUNDARY_LPH).sum() == 7


def test_joukowsky_scales_as_declared():
    base = float(joukowsky_head(400.0, 1250.0))
    assert np.isclose(float(joukowsky_head(800.0, 1250.0)), 2.0 * base)
    assert np.isclose(float(joukowsky_head(400.0, 2500.0)), 2.0 * base)
    assert np.isclose(float(joukowsky_head(400.0, 1250.0, diameter_m=0.010)), 4.0 * base)
    assert np.isclose(float(joukowsky_head(400.0, 1250.0, eta_v=0.8)), 0.8 * base)


def test_duplicate_614_3_row_exposes_the_published_joukowsky_anomaly():
    df = reconstruct_dataset(ROOT / "data" / "published_tests.csv")
    audit = integrity_audit(df)
    suspect = audit[audit["test_id"] == "T14"].iloc[0]
    assert "duplicated_discharge" in suspect["flags"]
    assert "published_joukowsky_not_reproduced" in suspect["flags"]
    assert abs(suspect["delta_h_j_table_difference_m"]) > 40.0


def test_all_other_published_joukowsky_values_reproduce_to_rounding_precision():
    df = reconstruct_dataset(ROOT / "data" / "published_tests.csv")
    ordinary_rows = df[df["test_id"] != "T14"]
    assert ordinary_rows["delta_h_j_table_difference_m"].abs().max() < 0.01


def test_prespecified_metrics_are_finite():
    df = reconstruct_dataset(ROOT / "data" / "published_tests.csv")
    result = summary_metrics(df)
    assert list(result["population"]) == ["noncavitating", "cavitating", "all_tests"]
    assert np.isfinite(result[["mae_m", "mape_pct", "rmse_m"]].to_numpy()).all()
