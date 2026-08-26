# Validation Report

## Overall Assessment: Ready to share with stated source limitations

**Question validated:** Given the reported geometry, flows, experimental wave celerities, and Joukowsky equation, can the published head rises be independently reproduced, and where does the reduced prediction stop working?

**Artifacts validated:** executed notebook, literal source CSV, reconstructed results CSV, integrity audit, metrics tables, five publication figures, source PDF, source-acquisition note, and automated tests. Validation date: 2026-08-25.

## Methodology review

- The primary population split follows the supplied protocol: `Q < 523.1 L/h` is noncavitating and `Q >= 523.1 L/h` is cavitating.
- An alternate split implements the paper's literal “higher than 523.1 L/h” wording. The conclusion remains regime-dependent under both conventions.
- Experimental rise is recomputed from `Hmax - H0`, not copied from the published rise column.
- Prediction uses the paper's experimental celerity, full valve-induced velocity arrest, the reported 20 mm diameter, and `g = 9.8 m/s²` inferred independently from the displayed table values.
- All 17 rows remain at test-row grain, including the two 614.3 L/h rows. No row is silently corrected or deduplicated.
- No model input is fitted by test, and the sensitivity diagnostics are not fed back into predictions.

## Issues found

1. **High — second 614.3 L/h Joukowsky value.** The paper reports 26.68 m; the same row's inputs reproduce approximately 69.57 m. The reported relative error follows the questionable printed value. Impact: accepting the printed prediction would materially inflate that row's error. Resolution: preserve and flag the source value; use the equation-reconstructed value in the primary analysis.
2. **Medium — exact boundary wording.** The paper says “higher than 523.1 L/h,” but the table changes sharply at 523.1 L/h. Impact: one row changes populations. Resolution: primary protocol split plus alternate classification metrics.
3. **Medium — no repetition-level uncertainty.** The authors report 20 repetitions but publish no individual values or scatter. Impact: MAE, MAPE, and RMSE are descriptive table-level errors; uncertainty intervals and formal change-point inference are not justified.
4. **Medium — vapor-pressure datum unavailable.** `Hmin` plateaus near -10 m, but temperature, atmospheric pressure, transducer datum, and local vapor-pressure head are unavailable. Impact: the negative-head figure is a regime diagnostic, not an independent thermodynamic threshold calculation.
5. **Low — two 0.01 m head-rise inconsistencies.** Rows at 155 and 752.8 L/h do not exactly match subtraction of the displayed rounded heads. Both source and reconstructed values remain visible.
6. **Low — time traces not quantitatively digitized.** Raster resolution and PT1/PT2 overlap do not support precise extraction. Impact: wave-period reconstruction cannot be independent of the tabulated celerities.

## Calculation spot-checks

- **Table completeness:** verified — 17 rows, source order preserved.
- **Population counts:** verified — 10/7 under the protocol split and 11/6 under the paper-prose split.
- **Published Joukowsky reproduction:** verified — all rows except the flagged second 614.3 L/h row reproduce within 0.01 m using the displayed inputs and `g = 9.8 m/s²`.
- **Primary metrics:** independently generated from reconstructed measured rise and reconstructed prediction; noncavitating MAPE 5.63%, cavitating MAPE 39.53%.
- **Sensitivity identities:** automated tests verify linear scaling in `Q`, `c`, and closure fraction, and inverse-square scaling in diameter.
- **No-fit check:** verified by code inspection — no optimizer, regression coefficient, or per-row substituted parameter enters the primary prediction.
- **Notebook execution:** verified top to bottom with no cell errors after a clean rebuild; five automated tests pass.

## Visualization review

All five PNGs were inspected, and their PDF counterparts were rendered. Axes, units, regime colors, identity line, and boundary annotation are present. PNG outputs are 300 dpi; PDFs are single-page vector outputs. Figure 5 uses one shared head unit axis rather than a dual axis. Figure 4 labels the sensitivity surface and overlays the reported experimental celerities.

## Required caveats

- Findings apply to the rounded, time-averaged published table, not the unavailable raw experimental repetitions.
- The result supports failure of the classical peak-rise prediction across an independently reported physical transition; it does not identify cavity dynamics or validate a two-phase model.
- The last two experimental celerities drop substantially, and the paper does not publish the underlying period measurements or explain the change quantitatively.
- The theoretical celerity of 1270 m/s cannot be independently derived from this paper because elastic/material inputs are absent.
