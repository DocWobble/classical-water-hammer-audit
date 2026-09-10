# Portfolio report build notes

## Reporting job

- **Question:** Can the published copper-pipe measurements be independently reproduced by the classical Joukowsky relation, and where does that prediction stop working?
- **Audience:** Technical hiring managers, engineering peers, and research-oriented portfolio reviewers.
- **Decision-useful answer:** The reduced model reproduces the noncavitating regime and fails systematically at the independently reported cavitation boundary.
- **Success criterion:** A first-time technical reader can understand the result, inspect the evidence, identify the source-table defect, and distinguish verified findings from unavailable uncertainty without opening the notebook first.
- **Delivery mode:** Portable self-contained HTML generated from the canonical Data Analytics report artifact.

## Required-structure mapping

| Technical-report requirement | Reader-facing section |
|---|---|
| Title | Where Classical Water Hammer Stops Working |
| Technical summary | The compact model works—until the experiment changes regime |
| Key findings with visual evidence | Agreement is tight; residual changes character; minimum-head plateau |
| Scope, data, and definitions | Scope and measurement definitions |
| Methodology / model specification | Model specification and no-fit rule |
| Limitations and robustness | Threshold robustness; what the evidence establishes |
| Recommended next steps | The next valuable evidence is raw time-series access |
| Further questions | Questions that would change the interpretation |

No required role is omitted. The source-integrity finding is added because it materially affects one reported error.

## Chart map

| Section | Analytical question | Family / type | Fields | Supported claim | Palette and non-color distinction |
|---|---|---|---|---|---|
| Agreement below boundary | Do measured and predicted rises track across discharge? | Ordered comparison / line | Q, head rise, series | Tight pre-boundary agreement and post-boundary separation | Hard two-root cap; named series and line geometry |
| Residual boundary | Does error structure change at the reported transition? | Relationship / scatter | Q, residual, regime, test id | Residuals move systematically away from zero | Hard two-root cap; point labels/tooltips and reference lines |
| Physical diagnostic | Does model failure align with the minimum-head state change? | Ordered comparison / line | Q, head, diagnostic series | Residual growth coincides with the head plateau | Hard two-root cap; named series and shared physical unit |

All three visuals use the 17 test rows or tidy two-series expansions of those rows. The repeated line family is retained for the two genuinely ordered-discharge questions; the boundary structure uses a scatter plot. Exact source defects and threshold alternatives use tables because row lookup matters more than shape.

## Caveats kept near claims

- The paper's inclusive/exclusive boundary wording is handled with both classifications.
- The minimum-head plot is diagnostic, not an absolute vapor-pressure calculation.
- Metrics describe the published time-averaged rows; raw repetition-level uncertainty is unavailable.
- The second 614.3 L/h source prediction is preserved and flagged, while the equation-reconstructed value is used analytically.
