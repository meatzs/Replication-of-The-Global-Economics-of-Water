# Water availability and comparative advantage

Replication and robustness extension of Debaere (2014), Empirical Methods, University of Zurich, HS 2026, Problem Set 3. This repository accompanies the revised V5 report.

## Original data and replication materials

- Debaere, Peter (2014). *The Global Economics of Water: Is Water a Source of Comparative Advantage?* American Economic Journal: Applied Economics 6(2), 32–48. https://doi.org/10.1257/app.6.2.32
- Debaere, Peter. *Replication data for: The Global Economics of Water: Is Water a Source of Comparative Advantage?* American Economic Association, 2014; ICPSR, 2019-10-12, V1. **Original replication package:** https://doi.org/10.3886/E113890V1

`data/water.dta` is the unmodified Stata dataset supplied with the original replication materials. It contains 33,696 country-industry observations and 155 variables. Credit for the data belongs to the original author and underlying data providers; the original archive's license and terms apply. No original Stata scripts, author-generated output, or full author replication archive are included. If the data file needs to be obtained separately, download the archive from the replication DOI and place its `water.dta` file in `data/`. The expected SHA-256 of the supplied file is `b0cf228b095c0273062a744223e1f35234bc0788deb7199906d947d12d79614c`.

## Run the replication

Tested with Python 3.13.5 and the exact package versions in `requirements.txt`. Python 3.13 is recommended. No Stata installation, network access after dependencies are installed, or manual editing of the input data is needed. The analysis does not use random sampling.

From the repository root, create a virtual environment (optional but recommended) and run:

```bash
python -m venv .venv
```

Activate it on macOS/Linux with `source .venv/bin/activate`, or on Windows PowerShell with `.venv\Scripts\Activate.ps1`. Then run:

```bash
python -m pip install -r requirements.txt
python main.py
```

On Windows, if activation is blocked, use the environment interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

If `statsmodels` or another module is missing, install dependencies with the same Python interpreter that runs `main.py`.

The master script creates `results/` automatically. It runs all three scripts below in order, stopping on errors. Existing outputs are regenerated; `water.dta` is not modified.

## Repository structure and execution order

| File | Purpose |
| --- | --- |
| `main.py` | Master script; executes all analysis stages in order. |
| `data/water.dta` | Original input dataset, unchanged. |
| `code/replication.py` | Prepares variables; estimates the six selected specifications and the domestic-water extension; calculates two-way clustered standard errors; constructs Figure 1; performs numerical checks. |
| `code/scarcity_sensitivity.py` | Calculates country-level model-implied marginal sensitivities using the estimated unstandardized slopes. |
| `code/generate_tables.py` | Converts the regression CSVs to the two LaTeX table bodies used in the report. |
| `requirements.txt` | Exact tested Python dependency versions. |
| `.gitignore` | Excludes generated results, virtual environments and caches from the source repository. |

## Mapping outputs to the report

All files below are generated in `results/` by `python main.py`.

| Report exhibit | Generated files |
| --- | --- |
| Figure 1 (reconstruction) | `figure1.png`, `figure1_data.csv` |
| Table 1: selected original Table 2 and Table 3 specifications | `table1_replication.tex`, `replication_results.csv` |
| Table 2: domestic water requirements (0, 50, 100 liters/day) | `table2_extension.tex`, `extension_results.csv` |
| Country-level scarcity discussion | `scarcity_sensitivity.csv`, `scarcity_group_summary.csv` |
| Replication verification and discrepancies | `published_comparison.csv`, `audit.json` |

The `.tex` outputs are complete `tabular` environments (requiring LaTeX's `booktabs` package), which can replace the corresponding `tabular` blocks in the report. The V5 report uses embedded table bodies and a figure at `results_V1/figure1_V1.png`; to update it, copy the generated figure to that location or change its `\includegraphics` path. This repository reproduces the empirical exhibits, not the full manuscript PDF (submitted separately through OLAT).

## Verification and interpretation

- The six selected water coefficients and clustered standard errors match the published values to three decimal places. Some control-variable entries differ slightly. Published benchmarks used for comparison are encoded in the script; the original authors' output files are not included.
- Each selected regression and extension uses 11,465 observations, 68 countries and 198 observed industry codes. The article reports 196 industries; the discrepancy remains unresolved.
- The Figure 1 reconstruction uses the supplied green-and-blue direct-water-intensity deciles and the published 4,924 m³ cutoff. It reproduces the broad pattern, not the exact published shares.
- The extension subtracts 18.25 or 36.50 m³ per person per year before taking the logarithm. The stored `renewable_p` variable is in thousands of m³, so the deduction is rescaled accordingly. The estimation sample is unchanged.
- The standardized water coefficients are approximately 0.047288, 0.047022 and 0.046746. All are positive and significant at the 5% level under the implemented two-way clustered inference.
- Sensitivity changes are fitted-model derivatives, not independently estimated causal effects or observed export losses.
- The master script checks raw versus standardized OLS slopes and the equivalence of the three-component covariance calculation to the statsmodels two-way covariance implementation.

