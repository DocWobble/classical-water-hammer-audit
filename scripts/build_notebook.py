"""Build the reader-facing notebook with nbformat.

Run from the repository root with `.venv/bin/python scripts/build_notebook.py`.
"""

from pathlib import Path

import nbformat as nbf


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "water_hammer_regime_audit.ipynb"

nb = nbf.v4.new_notebook()
nb.metadata["kernelspec"] = {
    "display_name": "Python 3 (water-hammer-audit)",
    "language": "python",
    "name": "python3",
}
nb.metadata["language_info"] = {"name": "python", "version": "3.12"}

cells = []
cells.append(nbf.v4.new_markdown_cell(r"""
# Independent Replication and Regime-Boundary Audit of Classical Water-Hammer Prediction

## tl;dr

Using the 17 tests in Puntorieri, Barbaro, and Fiamma (2017), the independently reconstructed Joukowsky model reproduces the **10 protocol-defined noncavitating tests** with MAE **1.87 m**, MAPE **5.63%**, and RMSE **2.02 m**. Across the **7 cavitating rows**, those errors rise to MAE **46.22 m**, MAPE **39.53%**, and RMSE **47.21 m**. The residual changes from a mean **+1.87 m** before the boundary to **+46.22 m** at/above 523.1 L/h.

This is **Outcome A: clean intended-regime replication followed by systematic regime-dependent departure**. The conclusion is conditional on the published rounded table, the protocol's at-or-above threshold classification, and the absence of raw repetition-level data.

One duplicate row at 614.3 L/h contains a published Joukowsky value of 26.68 m that cannot be reproduced; the equation gives about 69.50 m for both 614.3 L/h rows. The questionable paper value is preserved, flagged, and never silently corrected.
"""))

cells.append(nbf.v4.new_markdown_cell(r"""
## Context & Methods

**Question.** Given only the reported geometry, flow conditions, propagation speed, and classical water-hammer equation, can the copper-pipe transient measurements be reproduced, and where does that prediction stop working?

**Primary source.** P. Puntorieri, G. Barbaro, and V. Fiamma, “Experimental Study of the Transient Flow with Cavitation in a Copper Pipe System,” *International Journal of Civil Engineering and Technology* 8(9), 2017, 1035–1041. The publisher PDF is linked in `docs/source_acquisition.md`, along with its acquisition checksum; Table 1 is on PDF page 3 (journal page 1037).

### Key Assumptions

- The primary replication uses the paper's experimental celerity in each row because its Eq. (2) defines the tabulated Joukowsky calculation with $c_{exp}$.
- The primary numerical reproduction uses $g=9.8$ m/s², the value independently inferred from the paper's displayed Joukowsky results; using 9.81 changes predictions by about 0.10% and does not affect the outcome.
- Measured head rise is always reconstructed as $H_{max}-H_0$; the paper's head-rise column remains visible for auditing.
- Following the supplied protocol, $Q<523.1$ L/h is noncavitating and $Q\geq523.1$ L/h is cavitating. The paper's prose alternates between “higher than” and a visible change at 523.1 L/h, so this boundary convention is explicit rather than inferred from residuals.
- The 17 rows are retained as tests, including the duplicated 614.3 L/h operating point.
- No per-test parameter fitting, cavitation correction, waveform solver, or two-phase model is used.
- Raw 20-repetition measurements and uncertainty intervals are unavailable; metrics are descriptive errors against time-averaged tabulated heads, not sampling-statistical estimates.
"""))

cells.append(nbf.v4.new_markdown_cell(r"""
The compact primary model is

$$A=\frac{\pi D^2}{4},\qquad V_0=\frac{Q}{A},\qquad
\widehat{\Delta H}_J=\frac{c_{exp}V_0}{g}.$$

Residuals are signed as measured minus predicted:

$$r_i=(H_{max,i}-H_{0,i})-\widehat{\Delta H}_{J,i}.$$
"""))

cells.append(nbf.v4.new_code_cell("""from pathlib import Path
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.water_hammer_audit import (
    CAVITATION_BOUNDARY_LPH,
    GRAVITY_M_S2,
    PIPE_DIAMETER_M,
    PIPE_LENGTH_M,
    integrity_audit,
    joukowsky_head,
    reconstruct_dataset,
    summary_metrics,
)

ROOT = Path.cwd()
DATA_DIR = ROOT / "data"
FIGURE_DIR = ROOT / "figures"
RESULTS_DIR = ROOT / "results"
FIGURE_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

df = reconstruct_dataset(DATA_DIR / "published_tests.csv")
assert len(df) == 17
assert (df["regime_computed"] == df["regime_protocol"]).all()
df[["test_id", "q_lph", "h0_m", "hmax_m", "hmin_m", "c_paper_exp_m_s", "regime_computed"]]
"""))

cells.append(nbf.v4.new_markdown_cell(r"""
## Data

### 1. Audit the literal transcription

Flags are deterministic and row-specific. With the paper-implied $g=9.8$ m/s², valid rows reproduce within 0.01 m; differences above 0.015 m are flagged.
"""))

cells.append(nbf.v4.new_code_cell("""audit = integrity_audit(df)
flagged = audit[audit["flags"] != "none"]
flagged
"""))

cells.append(nbf.v4.new_code_cell("""assert set(df.loc[df["q_lph"].duplicated(keep=False), "test_id"]) == {"T13", "T14"}
assert abs(df.loc[df["test_id"] == "T14", "delta_h_j_table_difference_m"].iloc[0]) > 40
assert df["delta_h_exp_table_difference_m"].abs().max() <= 0.011

audit.to_csv(DATA_DIR / "integrity_audit.csv", index=False)
df.to_csv(DATA_DIR / "analysis_results.csv", index=False)

pd.DataFrame({
    "check": [
        "source rows", "duplicated Q rows", "head-rise mismatches > 0.005 m",
        "Joukowsky mismatches > 0.015 m", "experimental celerity distinct values"
    ],
    "result": [
        len(df), int(df["q_lph"].duplicated(keep=False).sum()),
        int((df["delta_h_exp_table_difference_m"].abs() > 0.0051).sum()),
        int((df["delta_h_j_table_difference_m"].abs() > 0.015).sum()),
        int(df["c_paper_exp_m_s"].nunique()),
    ],
})
"""))

cells.append(nbf.v4.new_markdown_cell(r"""
### 2. Reproduce the paper calculations

The reconstructed head uses the displayed discharge and experimental celerity. Small sub-decimetre differences can follow from rounded source inputs. The second 614.3 L/h row is the sole material failure to reproduce.
"""))

cells.append(nbf.v4.new_code_cell("""reproduction = df[[
    "test_id", "q_lph", "delta_h_exp_paper_m", "delta_h_exp_reconstructed_m",
    "delta_h_j_paper_m", "delta_h_j_reconstructed_m",
    "relative_error_paper_pct", "relative_error_reconstructed_pct",
]].copy()
reproduction.round(3)
"""))

cells.append(nbf.v4.new_markdown_cell(r"""
The paper does not publish a numerical period column. The values below are therefore **periods implied by the paper's experimental celerities**, not independently digitized periods and not a third wave-speed measurement.
"""))

cells.append(nbf.v4.new_code_cell("""df[["test_id", "c_paper_theory_m_s", "c_paper_exp_m_s", "period_implied_by_paper_c_s"]].round(5)
"""))

cells.append(nbf.v4.new_markdown_cell("""
## Results

### 3. Measured and predicted pressure rise
"""))

cells.append(nbf.v4.new_code_cell("""colors = {"noncavitating": "#1769aa", "cavitating": "#c62828"}
fig, ax = plt.subplots(figsize=(7.2, 4.5))
ordered = df.sort_values(["q_lph", "test_id"])
ax.plot(ordered["q_lph"], ordered["delta_h_j_reconstructed_m"], color="#222222", lw=2,
        label="Joukowsky (reconstructed)")
for regime, group in ordered.groupby("regime_computed", sort=False):
    ax.scatter(group["q_lph"], group["delta_h_exp_reconstructed_m"], s=48,
               color=colors[regime], edgecolor="white", linewidth=0.6, zorder=3,
               label=f"Measured: {regime}")
ax.axvline(CAVITATION_BOUNDARY_LPH, color="#6a1b9a", ls="--", lw=1.5,
           label="Protocol boundary: 523.1 L/h")
ax.set(xlabel="Initial discharge Q (L/h)", ylabel="Head rise ΔH (m)",
       title="Measured head rise departs sharply at the reported cavitation boundary")
ax.legend(frameon=False, fontsize=8)
ax.grid(alpha=0.22)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "figure_1_experimental_reconstruction.png")
fig.savefig(FIGURE_DIR / "figure_1_experimental_reconstruction.pdf")
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("""
### 4. Prespecified error endpoints and boundary audit
"""))

cells.append(nbf.v4.new_code_cell("""metrics_table = summary_metrics(df)
metrics_table.to_csv(RESULTS_DIR / "summary_metrics.csv", index=False)
metrics_table.round(3)
"""))

cells.append(nbf.v4.new_markdown_cell("""
The prose says cavitation occurs “higher than 523.1 L/h,” while the supplied protocol classifies the boundary row itself as cavitating. The robustness table below repeats the metrics with 523.1 L/h assigned to the noncavitating side. The boundary conclusion remains: MAPE is 8.21% through the threshold row versus 40.45% above it.
"""))

cells.append(nbf.v4.new_code_cell("""threshold_alternative = df.copy()
threshold_alternative["regime_computed"] = np.where(
    threshold_alternative["q_lph"] <= CAVITATION_BOUNDARY_LPH,
    "noncavitating",
    "cavitating",
)
threshold_sensitivity = pd.concat([
    metrics_table.assign(classification="protocol: Q >= 523.1 cavitating"),
    summary_metrics(threshold_alternative).assign(classification="paper prose: Q > 523.1 cavitating"),
], ignore_index=True)
threshold_sensitivity.to_csv(RESULTS_DIR / "threshold_classification_sensitivity.csv", index=False)
threshold_sensitivity[["classification", "population", "n_tests", "mae_m", "mape_pct", "rmse_m"]].round(3)
"""))

cells.append(nbf.v4.new_code_cell("""fig, ax = plt.subplots(figsize=(7.2, 4.5))
ax.axhline(0, color="#333333", lw=1)
ax.plot(ordered["q_lph"], ordered["residual_m"], color="#777777", lw=1, alpha=0.7)
for regime, group in ordered.groupby("regime_computed", sort=False):
    ax.scatter(group["q_lph"], group["residual_m"], s=50, color=colors[regime],
               edgecolor="white", linewidth=0.6, zorder=3, label=regime)
ax.axvline(CAVITATION_BOUNDARY_LPH, color="#6a1b9a", ls="--", lw=1.5,
           label="Protocol boundary")
ax.set(xlabel="Initial discharge Q (L/h)", ylabel="Measured − predicted head rise (m)",
       title="Residual magnitude changes regime at 523.1 L/h")
ax.legend(frameon=False)
ax.grid(alpha=0.22)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "figure_2_model_residual.png")
fig.savefig(FIGURE_DIR / "figure_2_model_residual.pdf")
plt.show()
"""))

cells.append(nbf.v4.new_code_cell("""fig, ax = plt.subplots(figsize=(5.4, 5.0))
limit = float(np.ceil(max(df["delta_h_exp_reconstructed_m"].max(), df["delta_h_j_reconstructed_m"].max()) / 10) * 10)
ax.plot([0, limit], [0, limit], color="#222222", ls="--", label="Identity")
for regime, group in df.groupby("regime_computed", sort=False):
    ax.scatter(group["delta_h_j_reconstructed_m"], group["delta_h_exp_reconstructed_m"],
               s=52, color=colors[regime], edgecolor="white", linewidth=0.6, label=regime)
ax.set(xlim=(0, limit), ylim=(0, limit), aspect="equal",
       xlabel="Joukowsky predicted head rise (m)", ylabel="Measured head rise (m)",
       title="Predicted versus measured head rise")
ax.legend(frameon=False)
ax.grid(alpha=0.22)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "figure_3_predicted_vs_measured.png")
fig.savefig(FIGURE_DIR / "figure_3_predicted_vs_measured.pdf")
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell(r"""
### 5. Reduced-model sensitivity

Analytical log sensitivities are exact inside the Joukowsky model: $S_Q=1$, $S_c=1$, $S_D=-2$, and $S_{\eta_v}=1$. The matching quantities below are diagnostics, not fitted replacements used in prediction.
"""))

cells.append(nbf.v4.new_code_cell("""elasticities = pd.DataFrame({
    "input": ["discharge Q", "celerity c", "diameter D", "closure fraction η_v"],
    "log_sensitivity": [1.0, 1.0, -2.0, 1.0],
    "interpretation": [
        "+1% Q → +1% ΔH", "+1% c → +1% ΔH",
        "+1% D → approximately −2% ΔH", "+1% η_v → +1% ΔH",
    ],
})
elasticities
"""))

cells.append(nbf.v4.new_code_cell("""matching_diagnostics = df[[
    "test_id", "q_lph", "regime_computed", "c_paper_exp_m_s", "c_required_to_match_m_s",
    "diameter_required_to_match_mm", "eta_required_to_match"
]].copy()
matching_diagnostics.round(3)
"""))

cells.append(nbf.v4.new_code_cell("""cav = df[df["regime_computed"] == "cavitating"]
single_phase_c = df[df["regime_computed"] == "noncavitating"]["c_paper_exp_m_s"]
parameter_boundary_summary = pd.DataFrame({
    "diagnostic": [
        "reported noncavitating experimental c range (m/s)",
        "c required after boundary (m/s)",
        "diameter required after boundary (mm)",
        "closure fraction required after boundary",
    ],
    "minimum": [single_phase_c.min(), cav["c_required_to_match_m_s"].min(),
                cav["diameter_required_to_match_mm"].min(), cav["eta_required_to_match"].min()],
    "maximum": [single_phase_c.max(), cav["c_required_to_match_m_s"].max(),
                cav["diameter_required_to_match_mm"].max(), cav["eta_required_to_match"].max()],
})
parameter_boundary_summary.round(3)
"""))

cells.append(nbf.v4.new_markdown_cell(r"""
Every post-boundary test would require $\eta_v>1$, which is impossible for the defined closure fraction. Matching by celerity would require roughly 1,556–2,315 m/s versus 1,242–1,255 m/s in the noncavitating rows; matching by diameter would require about 14.7–16.3 mm versus the reported 20 mm. These are too large and systematic to interpret as ordinary rounding or a modest local input perturbation.
"""))

cells.append(nbf.v4.new_code_cell("""q_grid = np.linspace(df["q_lph"].min(), df["q_lph"].max(), 180)
c_grid = np.linspace(950, 2400, 180)
Q, C = np.meshgrid(q_grid, c_grid)
H = joukowsky_head(Q, C)

fig, ax = plt.subplots(figsize=(7.2, 4.8))
contours = ax.contourf(Q, C, H, levels=18, cmap="viridis")
fig.colorbar(contours, ax=ax, label="Predicted head rise ΔH_J (m)")
for regime, group in df.groupby("regime_computed", sort=False):
    ax.scatter(group["q_lph"], group["c_paper_exp_m_s"], s=42,
               color=colors[regime], edgecolor="white", linewidth=0.7, label=regime)
ax.axvline(CAVITATION_BOUNDARY_LPH, color="white", ls="--", lw=1.4)
ax.set(xlabel="Initial discharge Q (L/h)", ylabel="Wave celerity c (m/s)",
       title="Joukowsky sensitivity map with reported operating points")
ax.legend(frameon=True, fontsize=8)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "figure_4_sensitivity_map.png")
fig.savefig(FIGURE_DIR / "figure_4_sensitivity_map.pdf")
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell(r"""
### 6. Closure-time boundary

The rapid-closure criterion is $\Pi_t=t_{closure}/(2L/c)\leq1$. Because no numerical closure duration is published, this notebook does not invent one and does not impose an unsupported slow-closure amplitude law. It reports the apparatus transit-time scale against which a future measured closure time must be compared.
"""))

cells.append(nbf.v4.new_code_cell("""closure_time_table = pd.DataFrame({
    "celerity_basis": ["paper theoretical", "minimum paper experimental", "maximum paper experimental"],
    "celerity_m_s": [df["c_paper_theory_m_s"].iloc[0], df["c_paper_exp_m_s"].min(), df["c_paper_exp_m_s"].max()],
})
closure_time_table["two_L_over_c_s"] = 2 * PIPE_LENGTH_M / closure_time_table["celerity_m_s"]
closure_time_table["rapid_closure_condition"] = "t_closure ≤ 2L/c"
closure_time_table.to_csv(RESULTS_DIR / "closure_time_boundary.csv", index=False)
closure_time_table.round(5)
"""))

cells.append(nbf.v4.new_markdown_cell("""
### 7. Negative-head regime diagnostic

$H_{min}$ trends toward a plateau near −10 m as the residual jumps. However, the paper does not provide the pressure datum, transducer elevation adjustment, water temperature, or local vapor-pressure head needed to convert this plotted head into an independent absolute vapor-pressure test. The alignment is physically suggestive and consistent with the authors' regime label, but not a standalone vapor-pressure calculation.
"""))

cells.append(nbf.v4.new_code_cell("""fig, ax = plt.subplots(figsize=(7.2, 4.5))
ax.plot(ordered["q_lph"], ordered["hmin_m"], marker="o", color="#1769aa", lw=1.7,
        label="Minimum transient head H_min")
ax.plot(ordered["q_lph"], ordered["absolute_residual_m"], marker="s", color="#c62828", lw=1.7,
        label="Absolute Joukowsky residual |r|")
ax.axvline(CAVITATION_BOUNDARY_LPH, color="#6a1b9a", ls="--", lw=1.5,
           label="Protocol boundary")
ax.axhline(0, color="#333333", lw=0.8)
ax.set(xlabel="Initial discharge Q (L/h)", ylabel="Head (m)",
       title="Residual growth coincides with the minimum-head plateau")
ax.legend(frameon=False, fontsize=8)
ax.grid(alpha=0.22)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "figure_5_regime_diagnostic.png")
fig.savefig(FIGURE_DIR / "figure_5_regime_diagnostic.pdf")
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("""
### 8. Time-domain secondary check

Figures 3 and 4 in the paper are raster plots with overlapping PT1/PT2 curves. Their resolution is adequate for the qualitative claims (regular oscillation without cavitation; extra peaks with cavitation) but not for defensible point extraction of period or peak timing. No quantities are digitized, and the exclusion is recorded below.
"""))

cells.append(nbf.v4.new_code_cell("""digitization_log = pd.read_csv(DATA_DIR / "digitization_log.csv")
digitization_log
"""))

cells.append(nbf.v4.new_markdown_cell("""
## Takeaways

1. **Replication succeeds in its intended regime.** The noncavitating rows follow the linear Joukowsky scaling with a 5.63% MAPE and only positive, small residuals (2.33%–9.72%).
2. **The failure boundary is independently aligned.** At the protocol boundary of 523.1 L/h, residual magnitude jumps and stays high across every cavitating row; cavitating MAPE is 39.53%. Treating 523.1 L/h as the last noncavitating row instead gives 8.21% through-boundary MAPE versus 40.45% above it, so the conclusion is not threshold-convention dependent.
3. **Ordinary reduced-model sensitivity cannot rescue the post-boundary data.** The required celerity, diameter, or closure fraction shifts are large or physically inadmissible under the defined model.
4. **The source table contains a material audit issue.** One of the two 614.3 L/h rows reports 26.68 m for Joukowsky head, apparently copied from the 235.6 L/h row; the independent formula gives about 69.50 m.
5. **Interpretation remains bounded.** This supports a regime-dependent breakdown of classical single-phase peak prediction, not a detailed cavitation mechanism or waveform model.
"""))

cells.append(nbf.v4.new_code_cell("""key_findings = {
    "outcome": "A - clean intended-regime replication followed by systematic departure",
    "boundary_lph": CAVITATION_BOUNDARY_LPH,
    "classification_rule": "noncavitating if Q < 523.1 L/h; cavitating otherwise",
    "metrics": metrics_table.to_dict(orient="records"),
    "threshold_classification_sensitivity": threshold_sensitivity.to_dict(orient="records"),
    "material_source_issue": {
        "test_id": "T14",
        "q_lph": 614.3,
        "paper_joukowsky_m": float(df.loc[df["test_id"] == "T14", "delta_h_j_paper_m"].iloc[0]),
        "reconstructed_joukowsky_m": float(df.loc[df["test_id"] == "T14", "delta_h_j_reconstructed_m"].iloc[0]),
    },
    "time_trace_digitization": "not performed; raster resolution and curve overlap inadequate",
}
(RESULTS_DIR / "key_findings.json").write_text(json.dumps(key_findings, indent=2) + "\\n")

assert metrics_table.loc[metrics_table["population"] == "cavitating", "mape_pct"].iloc[0] > 5 * metrics_table.loc[metrics_table["population"] == "noncavitating", "mape_pct"].iloc[0]
assert (cav["eta_required_to_match"] > 1).all()
key_findings
"""))

nb["cells"] = cells
nbf.validate(nb)
nbf.write(nb, OUTPUT)
print(f"Wrote {OUTPUT}")
