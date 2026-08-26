"""Core calculations for the Puntorieri et al. (2017) replication.

The primary model is deliberately limited to the classical Joukowsky relation.
No values are fitted to individual tests.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


PIPE_LENGTH_M = 15.22
PIPE_DIAMETER_M = 0.020
PIPE_WALL_THICKNESS_M = 0.001
# 9.8 reproduces the paper's tabulated Joukowsky values to displayed precision.
GRAVITY_M_S2 = 9.8
WATER_DENSITY_KG_M3 = 1000.0
CAVITATION_BOUNDARY_LPH = 523.1


def pipe_area(diameter_m: float = PIPE_DIAMETER_M) -> float:
    """Return circular pipe flow area in square metres."""

    return np.pi * diameter_m**2 / 4.0


def q_lph_to_m3_s(q_lph):
    """Convert litres per hour to cubic metres per second."""

    return np.asarray(q_lph, dtype=float) * 1e-3 / 3600.0


def joukowsky_head(q_lph, celerity_m_s, diameter_m: float = PIPE_DIAMETER_M,
                   eta_v: float = 1.0, gravity_m_s2: float = GRAVITY_M_S2):
    """Classical complete/partial velocity-arrest head rise, in metres."""

    velocity_m_s = q_lph_to_m3_s(q_lph) / pipe_area(diameter_m)
    return eta_v * np.asarray(celerity_m_s, dtype=float) * velocity_m_s / gravity_m_s2


def reconstruct_dataset(source_csv: str | Path) -> pd.DataFrame:
    """Load the literal transcription and append independently calculated fields."""

    df = pd.read_csv(source_csv)
    df["q_m3_s"] = q_lph_to_m3_s(df["q_lph"])
    df["area_m2"] = pipe_area()
    df["v0_m_s"] = df["q_m3_s"] / df["area_m2"]
    df["delta_h_exp_reconstructed_m"] = df["hmax_m"] - df["h0_m"]
    df["delta_h_exp_table_difference_m"] = (
        df["delta_h_exp_reconstructed_m"] - df["delta_h_exp_paper_m"]
    )
    df["delta_h_j_reconstructed_m"] = joukowsky_head(
        df["q_lph"], df["c_paper_exp_m_s"]
    )
    df["delta_h_j_table_difference_m"] = (
        df["delta_h_j_reconstructed_m"] - df["delta_h_j_paper_m"]
    )
    df["delta_h_j_using_theory_c_m"] = joukowsky_head(
        df["q_lph"], df["c_paper_theory_m_s"]
    )
    df["relative_error_reconstructed_pct"] = 100.0 * (
        df["delta_h_exp_reconstructed_m"] - df["delta_h_j_reconstructed_m"]
    ) / df["delta_h_exp_reconstructed_m"]
    df["relative_error_table_difference_pct_point"] = (
        df["relative_error_reconstructed_pct"] - df["relative_error_paper_pct"]
    )
    df["residual_m"] = (
        df["delta_h_exp_reconstructed_m"] - df["delta_h_j_reconstructed_m"]
    )
    df["absolute_residual_m"] = df["residual_m"].abs()
    df["relative_residual_pct"] = 100.0 * df["residual_m"] / df["delta_h_exp_reconstructed_m"]
    df["pressure_rise_predicted_kpa"] = (
        WATER_DENSITY_KG_M3 * GRAVITY_M_S2 * df["delta_h_j_reconstructed_m"] / 1000.0
    )
    df["period_implied_by_paper_c_s"] = 4.0 * PIPE_LENGTH_M / df["c_paper_exp_m_s"]
    df["c_required_to_match_m_s"] = (
        df["c_paper_exp_m_s"]
        * df["delta_h_exp_reconstructed_m"]
        / df["delta_h_j_reconstructed_m"]
    )
    df["diameter_required_to_match_mm"] = (
        PIPE_DIAMETER_M
        * np.sqrt(df["delta_h_j_reconstructed_m"] / df["delta_h_exp_reconstructed_m"])
        * 1000.0
    )
    df["eta_required_to_match"] = (
        df["delta_h_exp_reconstructed_m"] / df["delta_h_j_reconstructed_m"]
    )
    df["regime_computed"] = np.where(
        df["q_lph"] < CAVITATION_BOUNDARY_LPH, "noncavitating", "cavitating"
    )
    return df


def metrics(df: pd.DataFrame, label: str) -> dict[str, float | int | str]:
    """Calculate prespecified error metrics at the row (test) level."""

    residual = df["residual_m"].to_numpy()
    measured = df["delta_h_exp_reconstructed_m"].to_numpy()
    return {
        "population": label,
        "n_tests": int(len(df)),
        "mae_m": float(np.mean(np.abs(residual))),
        "mape_pct": float(100.0 * np.mean(np.abs(residual / measured))),
        "rmse_m": float(np.sqrt(np.mean(residual**2))),
        "mean_residual_m": float(np.mean(residual)),
    }


def integrity_audit(df: pd.DataFrame) -> pd.DataFrame:
    """Return one visible audit row per source row with semicolon-delimited flags."""

    duplicated_q = df["q_lph"].duplicated(keep=False)
    flags = []
    for index, row in df.iterrows():
        row_flags: list[str] = []
        if abs(row["delta_h_exp_table_difference_m"]) > 0.0051:
            row_flags.append("published_delta_h_not_equal_to_rounded_hmax_minus_h0")
        # With the paper-implied g=9.8, rounded inputs reproduce valid rows within 0.01 m.
        if abs(row["delta_h_j_table_difference_m"]) > 0.015:
            row_flags.append("published_joukowsky_not_reproduced")
        if abs(row["relative_error_table_difference_pct_point"]) > 0.20:
            row_flags.append("published_relative_error_not_reproduced_from_rounded_values")
        if duplicated_q.loc[index]:
            row_flags.append("duplicated_discharge")
        if index > 0 and not np.isclose(
            row["c_paper_exp_m_s"], df.loc[index - 1, "c_paper_exp_m_s"]
        ):
            row_flags.append("experimental_celerity_changes_from_previous_row")
        flags.append(";".join(row_flags) if row_flags else "none")

    audit = df[[
        "test_id", "q_lph", "delta_h_exp_paper_m", "delta_h_exp_reconstructed_m",
        "delta_h_exp_table_difference_m", "delta_h_j_paper_m",
        "delta_h_j_reconstructed_m", "delta_h_j_table_difference_m",
        "relative_error_paper_pct", "relative_error_reconstructed_pct",
        "relative_error_table_difference_pct_point",
    ]].copy()
    audit["flags"] = flags
    return audit


def summary_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Return metrics for noncavitating, cavitating, and all tests."""

    rows = [
        metrics(df[df["regime_computed"] == "noncavitating"], "noncavitating"),
        metrics(df[df["regime_computed"] == "cavitating"], "cavitating"),
        metrics(df, "all_tests"),
    ]
    return pd.DataFrame(rows)
