# What Determines the Pillar 2 Requirement? Evidence on Supervisory Discretion in the Euro Area

This is the public code companion to my master's thesis,
*What Determines the Pillar 2 Requirement? Evidence on Supervisory Discretion in the Euro Area*,
submitted for the Double Degree Master in Statistical Methods and Applications & Data Science for
Public Decision Making (EMOS) at Sapienza University of Rome and ENSAI. The research was carried
out during a traineeship at the European Central Bank (ECB).

The thesis studies how far the Pillar 2 Requirement (P2R) assigned to significant institutions in
the Single Supervisory Mechanism can be accounted for by observable bank fundamentals,
country-level conditions, business model and correctly lagged stress-test outcomes. It then examines
whether the component left unexplained by those observables is persistent and systematically
structured. That component is not interpreted as a direct measure of supervisory discretion: it can
also contain omitted risk, measurement error and model misspecification.

## Public-release scope

This repository intentionally contains **code only**. Notebook cell outputs, data, generated tables,
figures and fitted model files are excluded. This keeps the public release readable and prevents
bank-level or access-restricted material from being redistributed through notebook output, model
metadata or Git history.

The published notebooks retain the computational cells and section structure, but detailed narrative
result notes have been removed. The public code covers extraction from public sources and the full
statistical analysis. It does not include the restricted-source integration and internal validation
notebooks used in the private thesis repository.

## Empirical scope

The private analytical panel contains 564 bank-year observations for 136 banks over 2020–2026. The
Core model uses 469 observations; the Extended model uses 194 observations and adds correctly lagged
adverse-scenario CET1 depletion.

The most stable conditional relationships are a negative coefficient on bank size, a positive
coefficient on the NPL ratio and, in the Extended sample, a positive coefficient on lagged stress-test
depletion. The unexplained component is persistent, but its source cannot be identified from public
observables alone. Country-varying stress-test slopes are therefore treated as exploratory rather than
as rankings of national supervisors.

## Repository structure

```text
.
├── notebooks/      Sanitized notebooks with cell outputs cleared
├── src/utils/      Reusable helpers required by the public notebooks
├── requirements.txt
├── .gitignore
└── README.md
```

## Published notebooks

### Public-source preparation

- `01_explore_p2r_ecb.ipynb` — ECB P2R disclosure files.
- `02_explore_p2r_stresstest.ipynb` — EBA stress-test P2R and CET1 depletion.
- `03_explore_eba_transparency.ipynb` — EBA Transparency bank-level covariates.
- `04_explore_macro_ccyb.ipynb` — Eurostat macroeconomic variables and the countercyclical buffer.

### Statistical analysis

- `07_descriptive_analysis.ipynb` — descriptive statistics and exploratory figures.
- `08_frequentist_baseline.ipynb` — pooled OLS and fixed-effects benchmarks.
- `09_bayesian_hierarchical.ipynb` — Core and Extended hierarchical Bayesian models.
- `09b_bayesian_hierarchical_appendix.ipynb` — supplementary Bayesian specifications.
- `10_residual_analysis.ipynb` — residual persistence and variance decomposition.
- `11_robustness_checks.ipynb` — posterior predictive, prior, likelihood and out-of-sample checks.
- `12_random_slope_extension.ipynb` — country-varying depletion slopes.
- `14_targeted_identification_robustness.ipynb` — repeated-sample, source leave-out,
  benchmark-stability and leave-one-country-out checks.

Notebook numbering matches the complete private research pipeline. Notebooks 05 and 06 integrate the
full multi-source panel, including an access-restricted input, and notebook 13 performs internal-source
validation; they are deliberately omitted from the public release.

## Data and generated outputs

No data are included. The public ECB and EBA source files can be downloaded from the official
[ECB Banking Supervision](https://www.bankingsupervision.europa.eu/) and
[European Banking Authority](https://www.eba.europa.eu/) websites. The complete analytical panel
cannot be redistributed because one annual cohort relies on supervisory material made available for
the purposes of the thesis.

The `outputs/` directory is ignored. Running the notebooks locally may generate figures, tables and
model files there, but these artifacts must be reviewed separately before any public release.

## Environment

Dependencies are pinned in `requirements.txt`:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The analysis uses `pandas`, `numpy`, `statsmodels`, `bambi`, `pymc`, `arviz`, `matplotlib` and
`seaborn`. Bayesian sampling can be time-consuming. Because neither the analytical panel nor cached
models are included, the analysis notebooks are provided primarily for methodological transparency.

## Author

Sara Pieruz

Sapienza University of Rome and ENSAI, 2026

`pieruz.1940115@studenti.uniroma1.it` · `sara.pieruz@eleve.ensai.fr`
