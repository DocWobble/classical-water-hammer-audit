# Classical Water-Hammer Regime Audit

Independent replication and regime-boundary audit of the 17 transient tests reported by Puntorieri, Barbaro, and Fiamma (2017).

**Start here:** [interactive portfolio report](portfolio/report.html) (download and open in a browser) or the [executed analysis notebook](water_hammer_regime_audit.ipynb). The numerical inputs, outputs and tests are included for independent review.

## Result

The result is **Outcome A**: the compact Joukowsky model reproduces the intended noncavitating regime, then departs systematically at the reported cavitation boundary.

| Population | Tests | MAE (m) | MAPE (%) | RMSE (m) |
|---|---:|---:|---:|---:|
| Noncavitating, `Q < 523.1 L/h` | 10 | 1.87 | 5.63 | 2.02 |
| Cavitating, `Q >= 523.1 L/h` | 7 | 46.22 | 39.53 | 47.21 |
| All rows | 17 | 20.13 | 19.59 | 30.33 |

The paper says cavitation occurs “higher than 523.1 L/h,” while the supplied protocol assigns the 523.1 row to the cavitating population. A prespecified robustness output repeats the metrics with that row on the noncavitating side: MAPE is 8.21% through 523.1 L/h and 40.45% above it. The conclusion is unchanged.

The audit also identifies one material source-table defect: the second 614.3 L/h row reports a Joukowsky head of 26.68 m, while the published equation and inputs reconstruct 69.57 m. Both values remain visible.

## Canonical artifacts

- [`portfolio/report.html`](portfolio/report.html) — self-contained, reader-facing portfolio report with interactive charts and source affordances.
- [`portfolio/artifact.json`](portfolio/artifact.json) — canonical report manifest and bounded evidence snapshot used to generate the HTML.
- [`water_hammer_regime_audit.ipynb`](water_hammer_regime_audit.ipynb) — executed, reader-facing analysis and primary deliverable.
- [`data/published_tests.csv`](data/published_tests.csv) — canonical literal machine-readable transcription of Table 1.
- [`data/analysis_results.csv`](data/analysis_results.csv) — reconstructed inputs, predictions, residuals, and matching diagnostics.
- [`data/integrity_audit.csv`](data/integrity_audit.csv) — row-level source and reproducibility flags.
- [`results/summary_metrics.csv`](results/summary_metrics.csv) — primary endpoint table.
- [`results/threshold_classification_sensitivity.csv`](results/threshold_classification_sensitivity.csv) — inclusive/exclusive boundary robustness check.
- [`figures/`](figures/) — five figures in 300-dpi PNG and vector PDF formats.
- [`docs/source_acquisition.md`](docs/source_acquisition.md) — acquisition, checksum, transcription provenance, and source limitations.
- [Publisher PDF](https://iaeme.com/MasterAdmin/Journal_uploads/IJCIET/VOLUME_8_ISSUE_9/IJCIET_08_09_115.pdf) — obtain from the publisher. The acquisition record preserves its checksum. The publisher's PDF is not redistributed in the current release tree; historical Git revisions and the original notebook may reference its former local path.

The CSV is the canonical numerical input. The table reproduced in the acquisition note is human-readable provenance, not a competing data source.

## Reproduce

Python 3.12 is recommended.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/build_notebook.py
.venv/bin/python -m pytest -q
.venv/bin/jupyter nbconvert --execute --to notebook --inplace water_hammer_regime_audit.ipynb --ExecutePreprocessor.timeout=180
```

The executed notebook regenerates the analysis CSV, audit CSV, result tables, JSON finding record, and all figures. `requirements.txt` is the pinned dependency record.

To regenerate the standalone report after running the analysis:

```bash
.venv/bin/python scripts/build_portfolio_report.py
.venv/bin/python scripts/render_portfolio.py
```

The prebuilt HTML report and its renderer are included. The renderer uses the standard library and embeds the evidence manifest; the resulting report opens offline in a browser without dependencies.

## Model boundary

The primary analysis uses only

```text
A = pi D^2 / 4
V0 = Q / A
delta_H_J = c_exp V0 / g
```

with `D = 0.020 m`, complete velocity arrest, and `g = 9.8 m/s²`, the value that reproduces the paper's displayed calculations. There is no CFD, transient waveform solver, cavitation correction, or per-test fitting.

The raw 20 repetitions, closure duration, period measurements, temperature, pressure datum, and complete measurement uncertainty are not published. The time traces are therefore retained as a qualitative secondary check and are not digitized.

## Source

Puntorieri, P., Barbaro, G., & Fiamma, V. (2017). “Experimental Study of the Transient Flow with Cavitation in a Copper Pipe System.” *International Journal of Civil Engineering and Technology*, 8(9), 1035–1041, article ID `IJCIET_08_09_115`. [Publisher article record](https://iaeme.com/Home/article_id/IJCIET_08_09_115).

No DOI is printed by the publisher or found by exact-title Crossref lookup; the repository does not assign the DOI of a related conference paper to this journal article.
